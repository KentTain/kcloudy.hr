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

    id: str
    action: str  # submit/approve/reject/cancel
    actor_id: str | None = None
    comment: str | None = None
    created_at: datetime | None = None


class ApprovalRequestResponse(BaseModel):
    """审批请求"""

    id: str
    biz_type: str
    biz_ref_id: str | None = None
    applicant_employee_id: str
    employee_no: str | None = None
    employee_name: str | None = None
    org_id: str | None = None
    applicant_user_id: str | None = None
    owner_id: str | None = None
    title: str
    payload: dict | None = None
    status: str  # pending/approved/rejected/cancelled
    approver_id: str | None = None
    approve_comment: str | None = None
    approved_at: datetime | None = None
    created_at: datetime | None = None


class ApprovalRequestDetailResponse(ApprovalRequestResponse):
    """审批请求详情"""

    actions: list[ApprovalActionResponse] = []


class ApprovalRequestPaginatedListResponse(BaseModel):
    """审批请求分页列表"""

    total: int
    items: list[ApprovalRequestResponse]
