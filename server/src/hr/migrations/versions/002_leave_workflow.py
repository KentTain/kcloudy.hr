"""请假单接入统一流程审批：leave_requests 增加流程实例关联列

Revision ID: 002_leave_workflow
Revises: 001_initial_schema
Create Date: 2026-12-04

请假申请提交后经 workflow 统一流程审批（部门负责人审批 → HR 确认），
业务单据以 workflow_instance_id 关联流程实例（终态领域事件回写审批结论，
语义同 iam.permission_requests.workflow_instance_id）。
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "002_leave_workflow"
down_revision: str | None = "001_initial_schema"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# 模块 schema
MODULE_SCHEMA = "hr"


def upgrade() -> None:
    op.add_column(
        "leave_requests",
        sa.Column(
            "workflow_instance_id",
            sa.String(length=36),
            nullable=True,
            comment="关联流程实例ID（接入统一流程审批后回写）",
        ),
        schema=MODULE_SCHEMA,
    )
    op.create_index(
        op.f("ix_hr_leave_requests_workflow_instance_id"),
        "leave_requests",
        ["workflow_instance_id"],
        unique=False,
        schema=MODULE_SCHEMA,
    )


def downgrade() -> None:
    op.drop_index(
        op.f("ix_hr_leave_requests_workflow_instance_id"),
        table_name="leave_requests",
        schema=MODULE_SCHEMA,
    )
    op.drop_column("leave_requests", "workflow_instance_id", schema=MODULE_SCHEMA)
