"""绩效域 Schema（考核周期 / 绩效目标 / 绩效评估 / 评级分布）"""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal

from pydantic import Field

from framework.schemas import BasePaginatedQuery, BaseModel


class PerfCycleQuery(BasePaginatedQuery):
    """考核周期分页查询"""

    status: str | None = Field(None, description="周期状态")
    date_from: date | None = Field(None, description="开始日期起")
    date_to: date | None = Field(None, description="结束日期止")


class PerfCycleCreate(BaseModel):
    """考核周期创建"""

    name: str = Field(..., description="周期名称")
    start_date: date = Field(..., description="开始日期")
    end_date: date = Field(..., description="结束日期")


class PerfCycleUpdate(BaseModel):
    """考核周期更新"""

    name: str | None = Field(None, description="周期名称")
    start_date: date | None = Field(None, description="开始日期")
    end_date: date | None = Field(None, description="结束日期")


class PerfCycleResponse(BaseModel):
    """考核周期"""

    id: str
    name: str
    start_date: date
    end_date: date
    status: str  # draft/active/scoring/calibrating/closed
    goal_count: int = 0
    review_count: int = 0
    created_at: datetime | None = None
    updated_at: datetime | None = None


class PerfCyclePaginatedListResponse(BaseModel):
    """考核周期分页列表"""

    total: int
    items: list[PerfCycleResponse]


class PerfGoalCreateItem(BaseModel):
    """绩效目标创建项"""

    code: str = Field(..., description="目标编码")
    name: str = Field(..., description="目标名称")
    weight: Decimal = Field(..., description="权重（百分数）")
    target_value: str | None = Field(None, description="目标值")


class PerfGoalBatchCreate(BaseModel):
    """目标整批提交：同员工同周期一次提交全部目标，权重合计须恰好 100"""

    cycle_id: str = Field(..., description="考核周期 ID")
    employee_id: str = Field(..., description="员工 ID")
    goals: list[PerfGoalCreateItem] = Field(..., description="目标清单")


class PerfGoalUpdate(BaseModel):
    """绩效目标更新"""

    name: str | None = Field(None, description="目标名称")
    weight: Decimal | None = Field(None, description="权重（百分数）")
    target_value: str | None = Field(None, description="目标值")


class PerfGoalProgressUpdate(BaseModel):
    """绩效目标进度更新"""

    progress: int = Field(..., description="进度（百分数）")
    actual_value: str | None = Field(None, description="实际完成值")


class PerfGoalResponse(BaseModel):
    """绩效目标"""

    id: str
    cycle_id: str
    employee_id: str
    employee_no: str | None = None
    employee_name: str | None = None
    code: str
    name: str
    weight: Decimal
    target_value: str | None = None
    actual_value: str | None = None
    progress: int
    status: str  # open/completed
    created_at: datetime | None = None


class PerfGoalPaginatedListResponse(BaseModel):
    """绩效目标分页列表"""

    total: int
    items: list[PerfGoalResponse]


class PerfRatingCount(BaseModel):
    """评级计数项"""

    count: int = Field(..., description="人数")
    percent: float = Field(..., description="占比（百分数）")


class PerfDistributionResponse(BaseModel):
    """评级分布（校准参考；口径 calibrated_rating 优先回退 rating；rules 为强制分布规则线）"""

    cycle_id: str
    total: int
    ratings: dict[str, PerfRatingCount]
    rules: dict[str, float] | None = None


class PerfReviewQuery(BasePaginatedQuery):
    """绩效评估分页查询"""

    cycle_id: str | None = Field(None, description="考核周期 ID")
    status: str | None = Field(
        None, description="评估状态（pending/submitted/calibrated）"
    )
    reviewer_employee_id: str | None = Field(None, description="评估人员工 ID")


class PerfReviewCreateItem(BaseModel):
    """绩效评估发起项"""

    employee_id: str = Field(..., description="被评员工 ID")
    reviewer_employee_id: str = Field(..., description="评估人员工 ID")


class PerfReviewBatchCreate(BaseModel):
    """批量发起评估：scoring 态，周期 × 被评人唯一，已存在的跳过"""

    cycle_id: str = Field(..., description="考核周期 ID")
    items: list[PerfReviewCreateItem] = Field(..., description="评估项清单")


class PerfReviewCreateResponse(BaseModel):
    """批量发起评估结果"""

    cycle_id: str
    created: int
    skipped: int


class PerfReviewScoreUpdate(BaseModel):
    """绩效评分提交"""

    score: Decimal = Field(..., description="评分")
    rating: str = Field(..., description="评级（S/A/B/C/D）")
    self_score: Decimal | None = Field(None, description="自评分")
    comment: str | None = Field(None, description="评语")


class PerfReviewCalibrateUpdate(BaseModel):
    """评级校准"""

    rating: str = Field(..., description="校准后评级（S/A/B/C/D）")
    comment: str = Field(..., description="校准说明")


class PerfReviewResponse(BaseModel):
    """绩效评估"""

    id: str
    cycle_id: str
    cycle_status: str | None = None
    employee_id: str
    employee_no: str | None = None
    employee_name: str | None = None
    reviewer_employee_id: str
    reviewer_name: str | None = None
    goal_count: int = 0
    weighted_progress: float = 0.0
    self_score: Decimal | None = None
    score: Decimal | None = None
    rating: str | None = None
    calibrated_rating: str | None = None
    calibration_comment: str | None = None
    calibrated_at: datetime | None = None
    coefficient: Decimal | None = None
    status: str  # pending/submitted/calibrated
    created_at: datetime | None = None


class PerfReviewPaginatedListResponse(BaseModel):
    """绩效评估分页列表"""

    total: int
    items: list[PerfReviewResponse]
