"""员工自助/团队工作台 Schema（console 层：变更申请 / 目标进度 / 团队评分）"""

from __future__ import annotations

from decimal import Decimal
from typing import Any

from pydantic import Field

from framework.schemas import BaseModel


class ChangeRequestItem(BaseModel):
    """变更申请项（单属性字段变更）"""

    definition_id: str = Field(..., description="属性定义 ID")
    new_value: Any = Field(None, description="变更后属性值")


class ChangeRequestCreate(BaseModel):
    """自助变更申请创建"""

    title: str = Field(..., description="申请标题")
    changes: list[ChangeRequestItem] = Field(..., description="变更项清单")


class TeamReviewScoreUpdate(BaseModel):
    """团队评分提交"""

    score: Decimal = Field(..., description="评分")
    rating: str = Field(..., description="评级（S/A/B/C/D）")
    self_score: Decimal | None = Field(None, description="自评分")
