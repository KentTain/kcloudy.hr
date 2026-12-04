"""hr 请假审批流模板预置

租户初始化与默认租户种子共用同一预置入口；key 固定 ``hr_leave_request``，
幂等语义：已存在同 key 启用定义即跳过（并自愈失效审批角色引用）。
审批链路：提交 → 部门负责人审批（leader 规则=发起人所在组织负责人）→
HR 确认（hrAdmin/hrSpecialist 角色规则并集，或签）→ 结束；任一节点驳回
即实例 rejected 终态，经领域事件回写请假单。HR 角色行缺失（hr 模块未
分配该租户）时跳过预置并告警。

表单为表单编辑器同构 spec（{root, elements}）：摘要展示形态（请假类型/
期间/时长/事由），字段键与 leave_request_service._launch_workflow 组装的
form_data 对齐。
"""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from loguru import logger

from workflow.converter.dsl import AssigneeRule, DslEdge, DslNode, FlowDSL, NodeProps

LEAVE_REQUEST_DEFINITION_KEY = "hr_leave_request"
LEAVE_REQUEST_DEFINITION_NAME = "请假审批流"
LEAVE_REQUEST_FORM_KEY = "hr_leave_request_form"
LEAVE_REQUEST_FORM_NAME = "请假申请单"
LEAVE_REQUEST_BIZ_TYPE = LEAVE_REQUEST_DEFINITION_KEY

# HR 确认节点审批角色（模块预置角色，均含 hr:leave:approve 权限）
HR_APPROVER_ROLE_CODES = ("hrAdmin", "hrSpecialist")

_logger = logger.bind(name=__name__)

# (控件类型, 字段键, 标签)——摘要展示形态，发起时由 hr 侧组装 form_data
_FORM_FIELDS = [
    ("wf-input", "leave_type", "请假类型"),
    ("wf-input", "leave_range", "请假期间"),
    ("wf-input", "leave_duration", "请假时长"),
    ("wf-textarea", "reason", "请假事由"),
]


def _build_form_spec() -> dict:
    field_keys = [key for _, key, _ in _FORM_FIELDS]
    elements: dict = {
        "form": {"type": "Form", "props": {}, "children": ["group_info"]},
        "group_info": {
            "type": "wf-group",
            "props": {"label": "请假信息"},
            "children": field_keys,
        },
    }
    for field_type, key, label in _FORM_FIELDS:
        elements[key] = {
            "type": field_type,
            "props": {
                "label": label,
                "required": True,
                "value": {"$bindState": f"/form/{key}"},
                "error": {"$state": f"/errors/{key}"},
            },
        }
    return {"root": "form", "elements": elements}


def _build_dsl(start_form_id: str, approver_role_ids: list[str]) -> dict:
    return FlowDSL(
        nodes=[
            DslNode(
                id="start_1",
                type="start",
                name="提交申请",
                props=NodeProps(form_id=start_form_id, rejectable=False),
            ),
            DslNode(
                id="approve_1",
                type="approve",
                name="部门负责人审批",
                props=NodeProps(assignee_rules=[AssigneeRule(type="leader")]),
            ),
            DslNode(
                id="approve_2",
                type="approve",
                name="HR 确认",
                props=NodeProps(
                    assignee_rules=[
                        AssigneeRule(type="role", value=role_id)
                        for role_id in approver_role_ids
                    ]
                ),
            ),
            DslNode(id="end_1", type="end", name="结束"),
        ],
        edges=[
            DslEdge(id="e1", source="start_1", target="approve_1"),
            DslEdge(id="e2", source="approve_1", target="approve_2"),
            DslEdge(id="e3", source="approve_2", target="end_1"),
        ],
    ).model_dump()


async def provision_leave_request_flow(session: AsyncSession, tenant_id: str) -> bool:
    """为租户预置请假审批流；已存在启用定义时跳过（幂等）并自愈失效审批
    角色引用，返回是否新预置。HR 审批角色行缺失时跳过（hr 模块未分配）。"""
    from workflow.models import FormDefinition, ProcessDefinition
    from workflow.services.definition_service import definition_service

    enabled = await session.execute(
        select(ProcessDefinition).where(
            ProcessDefinition.tenant_id == tenant_id,
            ProcessDefinition.key == LEAVE_REQUEST_DEFINITION_KEY,
            ProcessDefinition.status == "enabled",
        )
    )
    existing = enabled.scalar_one_or_none()
    if existing is not None:
        await _heal_stale_assignee_roles(session, tenant_id, existing)
        return False

    from iam.models import Role

    role_rows = await session.execute(
        select(Role).where(Role.tenant_id == tenant_id, Role.code.in_(HR_APPROVER_ROLE_CODES))
    )
    roles = list(role_rows.scalars().all())
    if not roles:
        _logger.warning(f"HR 审批角色不存在，跳过预置请假审批流: tenant={tenant_id}")
        return False

    form_row = await session.execute(
        select(FormDefinition).where(
            FormDefinition.tenant_id == tenant_id,
            FormDefinition.key == LEAVE_REQUEST_FORM_KEY,
            FormDefinition.status == "enabled",
        )
    )
    form = form_row.scalar_one_or_none()
    if form is None:
        form = FormDefinition(
            tenant_id=tenant_id,
            key=LEAVE_REQUEST_FORM_KEY,
            name=LEAVE_REQUEST_FORM_NAME,
            spec_json=_build_form_spec(),
            version=1,
            status="enabled",
        )
        session.add(form)
        await session.flush()

    draft = ProcessDefinition(
        tenant_id=tenant_id,
        key=LEAVE_REQUEST_DEFINITION_KEY,
        name=LEAVE_REQUEST_DEFINITION_NAME,
        version=0,
        status="draft",
        dsl_json=_build_dsl(str(form.id), [str(role.id) for role in roles]),
    )
    session.add(draft)
    await session.flush()
    deployed = await definition_service.deploy_definition(session, str(draft.id))
    _logger.info(f"预置请假审批流: tenant={tenant_id} definition={deployed.id}")
    return True


async def _heal_stale_assignee_roles(session: AsyncSession, tenant_id: str, definition) -> None:
    """HR 角色重建后 DSL 中旧角色 id 失效，审批人解析为空致节点挂起；
    预置时发现失效引用则指回现行 HR 审批角色"""
    from iam.models import Role

    dsl = FlowDSL(**definition.dsl_json)
    rule_values = {
        rule.value
        for node in dsl.nodes
        for rule in node.props.assignee_rules
        if rule.type == "role" and rule.value
    }
    if not rule_values:
        return
    alive_rows = await session.execute(
        select(Role.id).where(Role.tenant_id == tenant_id, Role.id.in_(rule_values))
    )
    stale = rule_values - {str(r) for r in alive_rows.scalars().all()}
    if not stale:
        return
    healed_rows = await session.execute(
        select(Role.id).where(Role.tenant_id == tenant_id, Role.code.in_(HR_APPROVER_ROLE_CODES))
    )
    healed = [str(r) for r in healed_rows.scalars().all()]
    if not healed:
        _logger.warning(
            f"检测到失效审批角色引用但现行 HR 审批角色不存在，跳过自愈: tenant={tenant_id} stale={sorted(stale)}"
        )
        return
    for node in dsl.nodes:
        for rule in node.props.assignee_rules:
            if rule.type == "role" and rule.value in stale:
                rule.value = healed[0]
    definition.dsl_json = dsl.model_dump()
    _logger.info(
        f"自愈请假审批流失效审批角色引用: tenant={tenant_id} definition={definition.id} -> role={healed[0]}"
    )
