"""hr inner 假勤接口（workflow 接口调用节点消费，无认证）

deduct 端点供流程 apiCall 节点执行「审批通过扣假」：复用 approve 内核
（冻结转已用 + 逐日考勤回写 + 单据置 approved，状态机守卫非 pending 409）。
办结终态事件回写 handler 对已 approved 单据仅补审批归因，两通道幂等互斥
无双扣。租户上下文经 X-Tenant-Id 头建立（framework 租户解析器原生支持，
先例 agent_tools_controller fail-closed 口径）。
"""

from fastapi import APIRouter, Depends
from pydantic import BaseModel as PydanticBaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from framework.common.exceptions import NotFoundError
from framework.common.response import ApiResponse
from framework.database.dependencies import get_db_session
from framework.tenant.context import get_tenant_id

from hr.schemas.leave import LeaveRequestResponse
from hr.services.leave_request_service import leave_request_service

router = APIRouter(prefix="/inner/v1")


class LeaveDeductRequest(PydanticBaseModel):
    """扣假请求体（意见可选）"""

    comment: str | None = None


@router.post("/leave-requests/{request_id}/deduct")
async def deduct_leave_request(
    request_id: str,
    data: LeaveDeductRequest | None = None,
    session: AsyncSession = Depends(get_db_session),
) -> ApiResponse:
    """审批通过扣假（apiCall 节点专用）：状态机守卫，非 pending 单据 409；
    审批人归因由办结终态事件回写补充（接口节点无法定位实际审批人）"""
    if not get_tenant_id():
        raise NotFoundError("缺少 X-Tenant-Id 头（inner 扣假面 fail-closed）")
    request = await leave_request_service.approve(
        session,
        request_id,
        approver_id="",
        comment=(data.comment if data and data.comment else None)
        or "审批通过（流程接口节点自动扣假）",
    )
    return ApiResponse.success(data=LeaveRequestResponse.model_validate(request))
