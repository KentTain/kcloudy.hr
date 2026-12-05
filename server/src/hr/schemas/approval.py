"""审批域 Schema（审批请求 / 审批流水）"""

from __future__ import annotations

from datetime import datetime

from pydantic import Field

from framework.schemas import BaseModel, BasePaginatedQuery


class ApprovalRequestQuery(BasePaginatedQuery):
    """审批请求分页查询"""

    biz_type: str | None = Field(None, description="业务类型")
    status: str | None = Field(None, description="审批状态")
    applicant_employee_id: str | None = Field(None, description="申请人员工 ID")


class ApprovalRejectRequest(BaseModel):
    """审批驳回请求"""

    approve_comment: str = Field(..., description="审批意见")


class ApprovalTransferRequest(BaseModel):
    """移交审批单归属"""

    owner_id: str = Field(..., description="归属人 ID")


class ApprovalActionResponse(BaseModel):
    """审批流水动作"""

    id: str = Field(..., description="审批流水 ID")
    action: str = Field(..., description="动作类型（submit/approve/reject/cancel）")
    actor_id: str | None = Field(None, description="操作人 ID")
    comment: str | None = Field(None, description="审批意见")
    created_at: datetime | None = Field(None, description="创建时间")


class ApprovalRequestResponse(BaseModel):
    """审批请求"""

    id: str = Field(..., description="审批请求 ID")
    biz_type: str = Field(..., description="业务类型")
    biz_ref_id: str | None = Field(None, description="业务单据 ID")
    applicant_employee_id: str = Field(..., description="申请人员工 ID")
    employee_no: str | None = Field(None, description="员工工号")
    employee_name: str | None = Field(None, description="员工姓名")
    org_id: str | None = Field(None, description="部门 ID")
    applicant_user_id: str | None = Field(None, description="申请人用户 ID")
    owner_id: str | None = Field(None, description="归属人 ID")
    title: str = Field(..., description="标题")
    payload: dict | None = Field(None, description="业务数据")
    status: str = Field(
        ..., description="审批状态（pending/approved/rejected/cancelled）"
    )
    approver_id: str | None = Field(None, description="审批人 ID")
    approve_comment: str | None = Field(None, description="审批意见")
    approved_at: datetime | None = Field(None, description="审批时间")
    created_at: datetime | None = Field(None, description="创建时间")


class ApprovalRequestDetailResponse(ApprovalRequestResponse):
    """审批请求详情"""

    actions: list[ApprovalActionResponse] = Field(
        default_factory=list, description="审批流水列表"
    )


class ApprovalRequestPaginatedListResponse(BaseModel):
    """审批请求分页列表"""

    total: int = Field(..., description="总数")
    items: list[ApprovalRequestResponse] = Field(..., description="列表数据")
