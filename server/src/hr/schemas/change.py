"""异动域 DTO（流水检索 / 发起异动）"""

from datetime import date
from typing import Any

from pydantic import Field

from framework.schemas import BaseModel, BasePaginatedQuery


class ChangePaginatedQuery(BasePaginatedQuery):
    """异动流水分页查询"""

    employee_id: str | None = Field(None, description="员工 ID")
    change_type: str | None = Field(None, description="异动类型")
    org_id: str | None = Field(None, description="部门 ID")
    start_date: date | None = Field(None, description="生效日期起")
    end_date: date | None = Field(None, description="生效日期止")


class ChangeCreate(BaseModel):
    """发起异动（转正/调岗/调薪/离职）"""

    employee_id: str = Field(..., description="员工 ID")
    change_type: str = Field(
        ...,
        description="异动类型（hire/probate/transfer/level_change/salary_change/offboard）",
    )
    effective_date: date = Field(..., description="生效日期")
    # 调岗
    org_id: str | None = Field(None, description="调入部门 ID")
    position_id: str | None = Field(None, description="调入岗位 ID")
    job_level: str | None = Field(None, description="职级")
    # 调薪（薪酬项 × 新金额快照，随流水落 after_data；定薪区间闭合随薪酬域接入）
    salary_items: list[dict[str, Any]] | None = Field(
        None, description="调薪明细（薪酬项 × 新金额）"
    )
    # 离职
    reason: str | None = Field(None, description="离职原因")
    remark: str | None = Field(None, description="备注")


class ChangeTransferRequest(BaseModel):
    """移交业务归属"""

    owner_id: str = Field(..., description="归属人 ID")


class ChangeResponse(BaseModel):
    """异动流水"""

    id: str = Field(..., description="异动流水 ID")
    employee_id: str = Field(..., description="员工 ID")
    owner_id: str | None = Field(None, description="归属人 ID")
    change_type: str = Field(..., description="异动类型")
    before_data: dict[str, Any] | None = Field(None, description="变更前数据")
    after_data: dict[str, Any] | None = Field(None, description="变更后数据")
    effective_date: date = Field(..., description="生效日期")
    operator_id: str | None = Field(None, description="操作人 ID")
