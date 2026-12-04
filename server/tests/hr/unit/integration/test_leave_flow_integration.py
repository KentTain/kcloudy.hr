"""假勤审批流集成测试（§8.4）：建类型 → 提交（冻结 + 发起流程实例）→ 拦截
（余额不足/重叠/驳回空意见）→ 驳回释放 → 重提 → 审批内核（冻结转已用 +
逐日考勤回写）→ 撤销（联动终止实例）→ 双节点审批全链（部门负责人 → HR 确认
→ 办结事件缓冲）。

真库直跑（hr + workflow schema），事务内断言不 commit（回滚零清理）。
workflow 起流会发站内信（模板缺失 fail-loud，须预置）且实例锁走 Redis。
"""

from datetime import date, datetime, timedelta
from typing import AsyncIterator

import pytest
import pytest_asyncio
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from framework.common.exceptions import BadRequestError, ConflictError
from framework.events.domain_events import WorkflowInstanceCompleted
from framework.events.publisher import _PENDING_EVENTS_KEY
from framework.tenant.context import TenantContext
from hr.models import AttendanceRecord, Employee, LeaveBalance, LeaveType
from hr.schemas.leave import LeaveRequestCreate, LeaveTypeCreate
from hr.services.leave_request_service import (
    calculate_duration,
    leave_request_service,
)
from hr.services.leave_service import leave_service

pytestmark = pytest.mark.integration

TENANT = "itest-hr-leave"
LEAVER_ID = "itest-leaver"
LEADER_ID = "itest-leader"
HR_ID = "itest-hr"


@pytest_asyncio.fixture()
async def session(postgres_engine, redis_client) -> AsyncIterator[AsyncSession]:
    from framework.database.events.tenant import register_tenant_events
    from framework.database.interceptors.query import register_tenant_auto_filter
    from framework.notification.registry import register_notification_channel_provider
    from iam.services.notification_channel_inapp import in_app_channel_provider
    from iam.services.notification_template_catalog import provision_notification_templates

    register_tenant_auto_filter()
    register_tenant_events()
    # workflow 起流/办结发站内信（notify 模板模式），模板缺失 fail-loud 须预置
    register_notification_channel_provider(in_app_channel_provider)
    TenantContext.set_tenant_id(TENANT)
    maker = async_sessionmaker(postgres_engine, expire_on_commit=False)
    async with maker() as sess:
        await provision_notification_templates(sess, TENANT)
        await _seed_approval_chain(sess)
        sess.add(
            Employee(
                tenant_id=TENANT,
                employee_no="ITEST-L-001",
                name="假勤探针员工",
                status="regular",
                hire_date=date.today() - timedelta(days=300),
                user_id=LEAVER_ID,
            )
        )
        await sess.flush()
        yield sess
        await sess.rollback()
    TenantContext.clear()


async def _seed_approval_chain(sess: AsyncSession) -> None:
    """审批链 iam 侧行：发起人/负责人/HR 用户 + 部门（负责人）+ 成员关系 +
    HR 角色（hrAdmin）与成员——leader/role 审批人规则的数据前提"""
    from iam.models import Organization, Role, User, UserOrganization, UserRole

    for user_id, username in (
        (LEAVER_ID, f"{TENANT}-leaver"),
        (LEADER_ID, f"{TENANT}-leader"),
        (HR_ID, f"{TENANT}-hr"),
    ):
        sess.add(
            User(id=user_id, tenant_id=TENANT, username=username, status="active")
        )
    await sess.flush()
    org = Organization(
        tenant_id=TENANT,
        name="假勤探针部门",
        parent_id="root",
        leader_id=LEADER_ID,
    )
    sess.add(org)
    await sess.flush()
    sess.add(
        UserOrganization(tenant_id=TENANT, user_id=LEAVER_ID, organization_id=org.id)
    )
    role = Role(tenant_id=TENANT, code="hrAdmin", name="人力资源管理员", is_system=False)
    sess.add(role)
    await sess.flush()
    sess.add(UserRole(tenant_id=TENANT, user_id=HR_ID, role_id=role.id))
    await sess.flush()


async def _balance(session: AsyncSession, employee_id: str, leave_type: LeaveType, year: int) -> LeaveBalance:
    return await leave_service.get_or_create_balance(session, employee_id, leave_type, year)


async def _provision_flow(session: AsyncSession) -> None:
    from workflow.services.leave_workflow_template import provision_leave_request_flow

    assert await provision_leave_request_flow(session, TENANT) is True


def _leave_create(leave_type: LeaveType, start: datetime, end: datetime, reason: str = "家事") -> LeaveRequestCreate:
    return LeaveRequestCreate(leave_type_id=str(leave_type.id), start_time=start, end_time=end, reason=reason)


@pytest.mark.asyncio
async def test_leave_submit_reject_approve_flow(session: AsyncSession):
    """提交冻结 + 发起实例 → 拦截（余额不足/重叠/驳回空意见）→ 驳回释放 →
    重提 → 审批内核联动（冻结转已用 + 逐日考勤回写）"""
    await _provision_flow(session)
    employee = (
        await session.execute(select(Employee).where(Employee.employee_no == "ITEST-L-001"))
    ).scalars().one()
    employee_id = str(employee.id)

    leave_type = await leave_service.create_type(
        session,
        LeaveTypeCreate(
            code="itest_annual",
            name="年假（探针）",
            unit="day",
            paid=True,
            quota_rule="annual_fixed",
            default_quota=5,
        ),
    )
    year = date.today().year

    # 提交 2 天：余额惰性建行 + 冻结 2 + 流程实例发起回写
    start = datetime.combine(date.today() + timedelta(days=1), datetime.min.time()).replace(hour=9)
    end = datetime.combine(date.today() + timedelta(days=2), datetime.min.time()).replace(hour=18)
    request = await leave_request_service.submit_request(
        session, employee_id, _leave_create(leave_type, start, end)
    )
    assert request.status == "pending"
    assert request.duration == 2.0
    assert request.workflow_instance_id

    from workflow.models import ProcessInstance

    instance = await session.get(ProcessInstance, request.workflow_instance_id)
    assert instance is not None and instance.status == "running"
    assert instance.biz_type == "hr_leave_request" and instance.biz_id == str(request.id)
    assert instance.started_by == LEAVER_ID
    assert instance.variables["leave_type"] == "年假（探针）"

    balance = await _balance(session, employee_id, leave_type, year)
    assert float(balance.total_quota) == 5.0
    assert float(balance.frozen) == 2.0
    assert float(balance.used) == 0.0

    # 余额不足：再提 4 天（错开区间不触发重叠）→ 可用仅 3
    with pytest.raises(BadRequestError, match="假期余额不足"):
        await leave_request_service.submit_request(
            session,
            employee_id,
            _leave_create(leave_type, start + timedelta(days=10), end + timedelta(days=13), "长途"),
        )

    # 区间重叠：与待审批单相交
    with pytest.raises(ConflictError, match="重叠"):
        await leave_request_service.submit_request(
            session,
            employee_id,
            _leave_create(leave_type, start, end + timedelta(days=2), "重叠探针"),
        )

    # 驳回意见必填；驳回后冻结释放
    with pytest.raises(BadRequestError, match="驳回须填写审批意见"):
        await leave_request_service.reject(session, str(request.id), approver_id=LEADER_ID, comment="  ")
    rejected = await leave_request_service.reject(
        session, str(request.id), approver_id=LEADER_ID, comment="事由不足"
    )
    assert rejected.status == "rejected"
    await session.flush()
    await session.refresh(balance)
    assert float(balance.frozen) == 0.0

    # 重提（原单已驳回不再重叠）→ 审批通过：冻结转已用 + 逐日考勤回写
    resubmitted = await leave_request_service.submit_request(
        session, employee_id, _leave_create(leave_type, start, end, "家事（补充）")
    )
    approved = await leave_request_service.approve(
        session, str(resubmitted.id), approver_id=HR_ID, comment="同意"
    )
    assert approved.status == "approved"
    assert approved.approver_id == HR_ID

    await session.refresh(balance)
    assert float(balance.frozen) == 0.0
    assert float(balance.used) == 2.0

    records = (
        await session.execute(
            select(AttendanceRecord).order_by(AttendanceRecord.work_date)
        )
    ).scalars().all()
    assert [r.work_date for r in records] == [start.date(), end.date()]
    assert all(r.status == "leave" and r.source == "leave" for r in records)
    assert all("年假" in (r.remark or "") for r in records)


@pytest.mark.asyncio
async def test_cancel_pending_request_releases_frozen_and_terminates_flow(session: AsyncSession):
    """本人撤销待审批单：状态 cancelled + 冻结释放 + 联动终止流程实例；非本人撤销被拒"""
    await _provision_flow(session)
    employee = (
        await session.execute(select(Employee).where(Employee.employee_no == "ITEST-L-001"))
    ).scalars().one()
    employee_id = str(employee.id)

    leave_type = await leave_service.create_type(
        session,
        LeaveTypeCreate(
            code="itest_personal",
            name="事假（探针）",
            unit="day",
            paid=False,
            quota_rule="annual_fixed",
            default_quota=3,
        ),
    )
    start = datetime.combine(date.today() + timedelta(days=5), datetime.min.time()).replace(hour=9)
    end = datetime.combine(date.today() + timedelta(days=5), datetime.min.time()).replace(hour=18)
    request = await leave_request_service.submit_request(
        session, employee_id, _leave_create(leave_type, start, end, "办事")
    )
    balance = await _balance(session, employee_id, leave_type, date.today().year)
    assert float(balance.frozen) == 1.0

    from workflow.models import ProcessInstance

    with pytest.raises(ConflictError, match="仅可撤销本人"):
        await leave_request_service.cancel_request(session, str(request.id), "someone-else")

    cancelled = await leave_request_service.cancel_request(session, str(request.id), employee_id)
    assert cancelled.status == "cancelled"
    await session.flush()
    await session.refresh(balance)
    assert float(balance.frozen) == 0.0

    instance = await session.get(ProcessInstance, request.workflow_instance_id)
    assert instance is not None and instance.status == "terminated"


@pytest.mark.asyncio
async def test_leave_workflow_two_node_approval_chain(session: AsyncSession):
    """双节点审批全链：负责人审批 → HR 确认 → 实例办结 + 业务回调事件缓冲"""
    from workflow.models import ProcessTask
    from workflow.services.task_service import task_service

    await _provision_flow(session)
    employee = (
        await session.execute(select(Employee).where(Employee.employee_no == "ITEST-L-001"))
    ).scalars().one()
    employee_id = str(employee.id)

    leave_type = await leave_service.create_type(
        session,
        LeaveTypeCreate(
            code="itest_chain",
            name="病假（探针）",
            unit="day",
            paid=True,
            quota_rule="annual_fixed",
            default_quota=3,
        ),
    )
    start = datetime.combine(date.today() + timedelta(days=20), datetime.min.time()).replace(hour=9)
    end = datetime.combine(date.today() + timedelta(days=20), datetime.min.time()).replace(hour=18)
    request = await leave_request_service.submit_request(
        session, employee_id, _leave_create(leave_type, start, end, "就医")
    )
    assert request.status == "pending"

    # 第一节点：部门负责人（leader 规则命中组织负责人）
    task = (
        await session.execute(
            select(ProcessTask).where(
                ProcessTask.instance_id == request.workflow_instance_id,
                ProcessTask.status == "pending",
            )
        )
    ).scalar_one()
    assert task.node_name == "部门负责人审批"
    assert task.assignee_id == LEADER_ID
    await task_service.complete_task(session, str(task.id), action="approve", operator_id=LEADER_ID)

    # 第二节点：HR 确认（role 规则命中 hrAdmin 角色成员）
    task2 = (
        await session.execute(
            select(ProcessTask).where(
                ProcessTask.instance_id == request.workflow_instance_id,
                ProcessTask.status == "pending",
            )
        )
    ).scalar_one()
    assert task2.node_name == "HR 确认"
    assert task2.assignee_id == HR_ID
    await task_service.complete_task(
        session, str(task2.id), action="approve", operator_id=HR_ID, comment="确认"
    )

    from workflow.models import ProcessInstance

    instance = await session.get(ProcessInstance, request.workflow_instance_id)
    assert instance is not None and instance.status == "completed"

    completed = [
        e
        for e in session.info.get(_PENDING_EVENTS_KEY, [])
        if isinstance(e, WorkflowInstanceCompleted)
    ]
    assert len(completed) == 1
    assert completed[0].biz_type == "hr_leave_request"
    assert completed[0].biz_id == str(request.id)
    # 单据回写经 listener 事件消费（见回写集成测试），事务内单据保持 pending
    await session.refresh(request)
    assert request.status == "pending"


def test_calculate_duration_hours():
    assert (
        calculate_duration(
            "hour",
            datetime(2026, 10, 20, 9, 0),
            datetime(2026, 10, 20, 13, 30),
        )
        == 4.5
    )
