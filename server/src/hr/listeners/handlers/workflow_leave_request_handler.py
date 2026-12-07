"""workflow 终态事件处理器：请假单审批结论回写

消费 workflow_instance_completed/rejected/terminated_events（Redis Stream），
按 biz_type 过滤后以 workflow_instance_id 定位请假单回写终态（仅 pending
可迁移，重复事件幂等）；completed 路径扣假（冻结转已用 + 逐日考勤回写），
流程已由 apiCall 节点扣假的（单据已 approved）仅补审批归因，
rejected/terminated 释放冻结（意见为空时按事件类型兜底文案）。
回写失败不 ack 待重试（重放时幂等守卫跳过已迁移单）。
"""

import json
import logging
from typing import Any

from sqlalchemy import select

from framework.database.dependencies import get_listener_session
from framework.tenant.context import TenantContext

from hr.listeners.handlers.event_handler import BaseEventHandler
from hr.models import LeaveRequest

_logger = logging.getLogger(__name__)

BIZ_TYPE = "hr_leave_request"


class LeaveRequestWorkflowHandler(BaseEventHandler):
    """workflow 终态事件处理器（实例化时绑定请假单目标状态与兜底意见）"""

    def __init__(self, target_status: str, fallback_comment: str = "流程驳回"):
        # completed→approved / rejected→rejected / terminated→rejected
        self.target_status = target_status
        self.fallback_comment = fallback_comment

    async def handle(self, message: dict[str, Any]) -> None:
        try:
            data = json.loads(message.get("data", "{}"))
        except json.JSONDecodeError:
            _logger.warning(f"workflow 事件消息体不可解析: {message}")
            return

        if (data.get("biz_type") or "") != BIZ_TYPE:
            return
        tenant_id = data.get("tenant_id")
        instance_id = data.get("instance_id")
        if not tenant_id or not instance_id:
            _logger.warning(f"workflow 事件缺少定位字段: {data}")
            return

        from hr.services.leave_request_service import leave_request_service

        TenantContext.set_tenant_id(tenant_id)
        async with get_listener_session() as session:
            result = await session.execute(
                select(LeaveRequest).where(
                    LeaveRequest.workflow_instance_id == instance_id
                )
            )
            request = result.scalar_one_or_none()
            if request is None:
                _logger.warning(f"workflow 事件未命中请假单: instance_id={instance_id}")
                return
            operator_id = data.get("operator_id") or ""
            comment = (data.get("comment") or "").strip()
            if request.status == "approved" and self.target_status == "approved":
                # 流程含扣假 apiCall 节点时扣假已先行完成（冻结转已用+考勤
                # 回写），此处仅补审批归因（接口节点无法定位实际审批人）；
                # 旧版流程由下方 approve 正常扣假，幂等守卫防双扣
                if operator_id:
                    request.approver_id = operator_id
                if comment:
                    request.approve_comment = comment
                await session.commit()
                _logger.info(
                    f"请假单已由流程接口节点扣假，补写审批归因: request_id={request.id}, "
                    f"instance_id={instance_id}"
                )
                return
            if request.status != "pending":
                _logger.info(
                    f"请假单非待审批，跳过事件回写: request_id={request.id} "
                    f"status={request.status} instance_id={instance_id}"
                )
                return

            if self.target_status == "approved":
                await leave_request_service.approve(
                    session, str(request.id), approver_id=operator_id, comment=comment or None
                )
            else:
                await leave_request_service.reject(
                    session,
                    str(request.id),
                    approver_id=operator_id,
                    comment=comment or self.fallback_comment,
                )
            await session.commit()
            _logger.info(
                f"请假单审批结论已回写: request_id={request.id}, "
                f"status={self.target_status}, instance_id={instance_id}"
            )
