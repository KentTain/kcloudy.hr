"""请假单 × workflow 终态事件回写集成测试

handler 直调（handler 内部走独立 listener 会话，请假单行须真 commit，
断言后清理）。completed→扣假（冻结转已用 + 逐日考勤回写）/ rejected→
释放冻结 / terminated→兜底意见驳回；biz_type 不匹配忽略；重复事件幂等。
"""

import json
from datetime import date, timedelta
from typing import AsyncIterator
from uuid import uuid4

import pytest
import pytest_asyncio
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from framework.tenant.context import TenantContext
from hr.models import AttendanceRecord, Employee, LeaveBalance, LeaveRequest, LeaveType

pytestmark = pytest.mark.integration

TENANT = f"itest-hr-leave-wb-{uuid4().hex[:6]}"
LEAVER_ID = "itest-wb-leaver"
LEADER_ID = "itest-wb-leader"
APPROVER_ID = "itest-wb-approver"

_REQUEST_IDS = [
    "wb-evt-approved",
    "wb-evt-rejected",
    "wb-evt-terminated",
    "wb-evt-mismatch",
    "wb-evt-attrib",
]
_INSTANCE_IDS = [
    "wb-inst-approved",
    "wb-inst-rejected",
    "wb-inst-terminated",
    "wb-inst-mismatch",
    "wb-inst-attrib",
]


@pytest_asyncio.fixture()
async def session(postgres_engine, integration_settings) -> AsyncIterator[AsyncSession]:
    from framework.database.core.engine_pool import get_engine_pool, init_default_engine
    from framework.database.events.tenant import register_tenant_events
    from framework.database.interceptors.query import register_tenant_auto_filter

    await get_engine_pool().close()
    init_default_engine(database_url=integration_settings.sqlalchemy.url, echo=False)
    register_tenant_auto_filter()
    register_tenant_events()
    TenantContext.set_tenant_id(TENANT)
    maker = async_sessionmaker(postgres_engine, expire_on_commit=False)
    async with maker() as sess:
        yield sess
        await sess.rollback()
    TenantContext.clear()


def _message(**data) -> dict:
    return {"data": json.dumps({"biz_type": "hr_leave_request", **data})}


async def _reload(session: AsyncSession, request_id: str) -> LeaveRequest:
    session.expire_all()
    result = await session.execute(select(LeaveRequest).where(LeaveRequest.id == request_id))
    return result.scalar_one()


async def _seed_committed_rows(session: AsyncSession) -> str:
    """真 commit 基础行（员工/类型/余额）+ 三张待回写请假单，返回员工 ID"""
    employee = Employee(
        tenant_id=TENANT,
        employee_no="ITEST-WB-001",
        name="回写探针员工",
        status="regular",
        hire_date=date.today() - timedelta(days=100),
        user_id=LEAVER_ID,
    )
    session.add(employee)
    await session.flush()
    leave_type = LeaveType(
        tenant_id=TENANT, code="wb_annual", name="年假（回写探针）",
        unit="day", paid=True, quota_rule="annual_fixed", default_quota=5, status="enabled",
    )
    session.add(leave_type)
    await session.flush()
    start = date.today() + timedelta(days=1)
    session.add(
        LeaveBalance(
            tenant_id=TENANT, employee_id=str(employee.id), leave_type_id=str(leave_type.id),
            year=start.year, total_quota=5, used=2, frozen=8,  # 四张待审批单各冻结 2；attrib 单已扣 2（apiCall 先行）
        )
    )
    for req_id, inst_id in zip(_REQUEST_IDS, _INSTANCE_IDS):
        session.add(
            LeaveRequest(
                id=req_id, tenant_id=TENANT, employee_id=str(employee.id),
                leave_type_id=str(leave_type.id),
                start_time=start, end_time=start + timedelta(days=1),
                duration=2, reason="回写探针", status="pending",
                owner_id=LEAVER_ID, workflow_instance_id=inst_id,
            )
        )
    # attrib 探针单：流程含扣假 apiCall 节点时扣假已先行（单据已 approved，
    # 归因留空待事件补写）；余额 used 已含其 2 天
    attrib = (
        await session.execute(select(LeaveRequest).where(LeaveRequest.id == _REQUEST_IDS[4]))
    ).scalar_one()
    attrib.status = "approved"
    attrib.approver_id = ""
    attrib.approve_comment = "审批通过（流程接口节点自动扣假）"
    # 注：_REQUEST_IDS[3]/_INSTANCE_IDS[3] 为 biz_type 不匹配探针单
    # （事件 biz_type=iam_permission_request，应被忽略保持 pending）
    await session.commit()
    return str(employee.id)


@pytest.mark.asyncio
async def test_event_writeback_and_idempotency(postgres_engine, session: AsyncSession):
    """completed→扣假（冻结转已用+考勤回写）；rejected→释放冻结；terminated→
    兜底意见驳回；biz_type 不匹配忽略；重复事件幂等跳过"""
    from hr.listeners.handlers.workflow_leave_request_handler import (
        BIZ_TYPE,
        LeaveRequestWorkflowHandler,
    )

    employee_id = await _seed_committed_rows(session)
    start = date.today() + timedelta(days=1)

    try:
        # completed → 扣假
        await LeaveRequestWorkflowHandler(target_status="approved").handle(
            _message(
                tenant_id=TENANT,
                instance_id=_INSTANCE_IDS[0],
                biz_id=_REQUEST_IDS[0],
                operator_id=APPROVER_ID,
                comment="同意",
            )
        )
        # 重复事件幂等（单据已 approved，跳过且不重复扣假）
        await LeaveRequestWorkflowHandler(target_status="approved").handle(
            _message(
                tenant_id=TENANT,
                instance_id=_INSTANCE_IDS[0],
                biz_id=_REQUEST_IDS[0],
                operator_id=APPROVER_ID,
                comment="同意",
            )
        )

        # rejected → 释放冻结（意见回写）
        await LeaveRequestWorkflowHandler(target_status="rejected", fallback_comment="流程驳回").handle(
            _message(
                tenant_id=TENANT,
                instance_id=_INSTANCE_IDS[1],
                biz_id=_REQUEST_IDS[1],
                operator_id=LEADER_ID,
                comment="事由不足",
            )
        )

        # terminated → 意见为空走兜底文案
        await LeaveRequestWorkflowHandler(
            target_status="rejected", fallback_comment="管理员终止流程"
        ).handle(
            _message(
                tenant_id=TENANT,
                instance_id=_INSTANCE_IDS[2],
                biz_id=_REQUEST_IDS[2],
                operator_id="itest-wb-admin",
                comment="",
            )
        )

        # biz_type 不匹配 → 忽略
        await LeaveRequestWorkflowHandler(target_status="approved").handle(
            {
                "data": json.dumps(
                    {
                        "biz_type": "iam_permission_request",
                        "tenant_id": TENANT,
                        "instance_id": _INSTANCE_IDS[3],
                        "biz_id": _REQUEST_IDS[3],
                        "operator_id": APPROVER_ID,
                    }
                )
            }
        )

        # apiCall 已扣假（单据已 approved）→ completed 事件仅补审批归因，不重复扣假
        await LeaveRequestWorkflowHandler(target_status="approved").handle(
            _message(
                tenant_id=TENANT,
                instance_id=_INSTANCE_IDS[4],
                biz_id=_REQUEST_IDS[4],
                operator_id=APPROVER_ID,
                comment="HR 确认",
            )
        )

        approved = await _reload(session, _REQUEST_IDS[0])
        assert approved.status == "approved"
        assert approved.approver_id == APPROVER_ID
        assert approved.approve_comment == "同意"

        balance = (
            await session.execute(select(LeaveBalance).where(LeaveBalance.employee_id == employee_id))
        ).scalar_one()
        # attrib 单已扣 2（apiCall 先行，事件不重复扣）+ approved 冻结转已用 2；
        # rejected/terminated 各释放 2；mismatch/attrib 冻结未动
        assert float(balance.used) == 4.0
        assert float(balance.frozen) == 2.0

        records = (
            await session.execute(
                select(AttendanceRecord).where(AttendanceRecord.employee_id == employee_id)
            )
        ).scalars().all()
        assert [r.work_date for r in records] == [start, start + timedelta(days=1)]
        assert all(r.status == "leave" and r.source == "leave" for r in records)

        # attrib 探针单：归因被补写（审批人 + HR 意见覆盖接口节点默认文案），余额不变
        attrib = await _reload(session, _REQUEST_IDS[4])
        assert attrib.status == "approved"
        assert attrib.approver_id == APPROVER_ID
        assert attrib.approve_comment == "HR 确认"

        rejected = await _reload(session, _REQUEST_IDS[1])
        assert rejected.status == "rejected"
        assert rejected.approver_id == LEADER_ID
        assert rejected.approve_comment == "事由不足"

        terminated = await _reload(session, _REQUEST_IDS[2])
        assert terminated.status == "rejected"
        assert terminated.approve_comment == "管理员终止流程"

        mismatch = await _reload(session, _REQUEST_IDS[3])
        assert mismatch.status == "pending"

        assert BIZ_TYPE == "hr_leave_request"
    finally:
        maker = async_sessionmaker(postgres_engine, expire_on_commit=False)
        async with maker() as cleanup_sess:
            await cleanup_sess.execute(
                delete(LeaveRequest).where(LeaveRequest.tenant_id == TENANT)
            )
            await cleanup_sess.execute(
                delete(AttendanceRecord).where(AttendanceRecord.tenant_id == TENANT)
            )
            await cleanup_sess.execute(
                delete(LeaveBalance).where(LeaveBalance.tenant_id == TENANT)
            )
            await cleanup_sess.execute(delete(LeaveType).where(LeaveType.tenant_id == TENANT))
            await cleanup_sess.execute(delete(Employee).where(Employee.tenant_id == TENANT))
            await cleanup_sess.commit()
