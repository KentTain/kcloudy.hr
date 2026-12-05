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

    id: str
    code: str
    name: str
    unit: str
    paid: bool
    quota_rule: str
    default_quota: float | None = None
    status: str


class LeaveTypePaginatedListResponse(BaseModel):
    """假期类型分页列表"""

    total: int
    items: list[LeaveTypeResponse]


# --------------------------------------------------------------------- 假期余额


class LeaveBalanceResponse(BaseModel):
    """假期余额"""

    id: str
    employee_id: str
    employee_no: str | None = None
    employee_name: str | None = None
    org_id: str | None = None
    leave_type_id: str
    leave_type_code: str | None = None
    leave_type_name: str | None = None
    unit: str | None = None
    year: int
    total_quota: float  # 单位随类型 unit
    used: float
    frozen: float
    balance: float  # total_quota − used − frozen


class LeaveBalancePaginatedListResponse(BaseModel):
    """假期余额分页列表"""

    total: int
    items: list[LeaveBalanceResponse]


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

    id: str
    employee_id: str
    employee_no: str | None = None
    employee_name: str | None = None
    org_id: str | None = None
    owner_id: str | None = None
    leave_type_id: str
    leave_type_code: str | None = None
    leave_type_name: str | None = None
    unit: str | None = None
    start_time: datetime
    end_time: datetime
    duration: float  # 单位随类型（day=闭区间天数 / hour=时间差）
    reason: str
    attachment_file: str | None = None
    status: str  # pending/approved/rejected/cancelled
    workflow_instance_id: str | None = None
    approver_id: str | None = None
    approve_comment: str | None = None
    approved_at: datetime | None = None
    created_at: datetime | None = None


class LeaveRequestPaginatedListResponse(BaseModel):
    """请假单分页列表"""

    total: int
    items: list[LeaveRequestResponse]
