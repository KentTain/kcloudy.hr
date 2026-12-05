"""假勤域 Schema（假期类型 / 假期余额 / 请假单）"""

from __future__ import annotations

from datetime import datetime

from pydantic import Field

from framework.schemas import BaseModel


# --------------------------------------------------------------------- 假期类型


class LeaveTypeCreate(BaseModel):
    """假期类型创建"""

    code: str = Field(..., description="假期类型编码")
    name: str = Field(..., description="假期类型名称")
    unit: str = Field(..., description="额度单位（day/hour）")
    paid: bool = Field(True, description="是否带薪")
    quota_rule: str = Field(..., description="额度规则（annual_fixed/manual）")
    default_quota: float | None = Field(None, description="默认额度（单位随 unit）")


class LeaveTypeUpdate(BaseModel):
    """假期类型更新"""

    name: str | None = Field(None, description="假期类型名称")
    unit: str | None = Field(None, description="额度单位（day/hour）")
    paid: bool | None = Field(None, description="是否带薪")
    quota_rule: str | None = Field(None, description="额度规则（annual_fixed/manual）")
    default_quota: float | None = Field(None, description="默认额度（单位随 unit）")
    status: str | None = Field(None, description="状态（enabled/disabled）")


class LeaveTypeResponse(BaseModel):
    """假期类型"""

    id: str = Field(..., description="假期类型 ID")
    code: str = Field(..., description="假期类型编码")
    name: str = Field(..., description="假期类型名称")
    unit: str = Field(..., description="额度单位（day/hour）")
    paid: bool = Field(..., description="是否带薪")
    quota_rule: str = Field(..., description="额度规则（annual_fixed/manual）")
    default_quota: float | None = Field(None, description="默认额度（单位随 unit）")
    status: str = Field(..., description="状态（enabled/disabled）")


class LeaveTypePaginatedListResponse(BaseModel):
    """假期类型分页列表"""

    total: int = Field(..., description="总数")
    items: list[LeaveTypeResponse] = Field(..., description="列表数据")


# --------------------------------------------------------------------- 假期余额


class LeaveBalanceResponse(BaseModel):
    """假期余额"""

    id: str = Field(..., description="假期余额 ID")
    employee_id: str = Field(..., description="员工 ID")
    employee_no: str | None = Field(None, description="员工工号")
    employee_name: str | None = Field(None, description="员工姓名")
    org_id: str | None = Field(None, description="部门 ID")
    leave_type_id: str = Field(..., description="假期类型 ID")
    leave_type_code: str | None = Field(None, description="假期类型编码")
    leave_type_name: str | None = Field(None, description="假期类型名称")
    unit: str | None = Field(None, description="额度单位")
    year: int = Field(..., description="年份")
    total_quota: float = Field(..., description="总额度（单位随类型 unit）")
    used: float = Field(..., description="已用额度")
    frozen: float = Field(..., description="冻结额度")
    balance: float = Field(..., description="可用余额（总额度 − 已用 − 冻结）")


class LeaveBalancePaginatedListResponse(BaseModel):
    """假期余额分页列表"""

    total: int = Field(..., description="总数")
    items: list[LeaveBalanceResponse] = Field(..., description="列表数据")


class LeaveBalanceAdjust(BaseModel):
    """假期余额调整"""

    total_quota: float = Field(..., description="调整后总额度（单位随类型 unit）")


# --------------------------------------------------------------------- 请假单


class LeaveRequestCreate(BaseModel):
    """请假申请提交"""

    leave_type_id: str = Field(..., description="假期类型 ID")
    start_time: datetime = Field(..., description="开始时间")
    end_time: datetime = Field(..., description="结束时间")
    reason: str = Field(..., description="请假事由")
    attachment_file: str | None = Field(
        None, description="附件文件 ID（common/upload 通道，可选）"
    )


class LeaveRejectRequest(BaseModel):
    """请假驳回请求"""

    approve_comment: str = Field(..., description="审批意见")


class LeaveTransferRequest(BaseModel):
    """移交请假单归属"""

    owner_id: str = Field(..., description="归属人 ID")


class LeaveRequestResponse(BaseModel):
    """请假单"""

    id: str = Field(..., description="请假单 ID")
    employee_id: str = Field(..., description="员工 ID")
    employee_no: str | None = Field(None, description="员工工号")
    employee_name: str | None = Field(None, description="员工姓名")
    org_id: str | None = Field(None, description="部门 ID")
    owner_id: str | None = Field(None, description="归属人 ID")
    leave_type_id: str = Field(..., description="假期类型 ID")
    leave_type_code: str | None = Field(None, description="假期类型编码")
    leave_type_name: str | None = Field(None, description="假期类型名称")
    unit: str | None = Field(None, description="额度单位")
    start_time: datetime = Field(..., description="开始时间")
    end_time: datetime = Field(..., description="结束时间")
    duration: float = Field(..., description="请假时长（单位随类型 day/hour）")
    reason: str = Field(..., description="请假事由")
    attachment_file: str | None = Field(None, description="附件文件 ID")
    status: str = Field(
        ..., description="审批状态（pending/approved/rejected/cancelled）"
    )
    workflow_instance_id: str | None = Field(None, description="工作流实例 ID")
    approver_id: str | None = Field(None, description="审批人 ID")
    approve_comment: str | None = Field(None, description="审批意见")
    approved_at: datetime | None = Field(None, description="审批时间")
    created_at: datetime | None = Field(None, description="创建时间")


class LeaveRequestPaginatedListResponse(BaseModel):
    """请假单分页列表"""

    total: int = Field(..., description="总数")
    items: list[LeaveRequestResponse] = Field(..., description="列表数据")
