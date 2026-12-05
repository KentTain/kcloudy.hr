"""岗位域 DTO"""

from pydantic import Field

from framework.schemas import BaseModel, BasePaginatedQuery


class PositionPaginatedQuery(BasePaginatedQuery):
    """岗位分页查询"""

    org_id: str | None = Field(None, description="部门 ID")
    job_level: str | None = Field(None, description="职级")
    status: str | None = Field(None, description="岗位状态")


class PositionCreate(BaseModel):
    """岗位创建"""

    code: str = Field(..., description="岗位编码")
    name: str = Field(..., description="岗位名称")
    org_id: str | None = Field(None, description="所属部门 ID")
    job_level: str | None = Field(None, description="职级")
    headcount: int | None = Field(None, description="编制人数")
    status: str = Field("active", description="岗位状态")


class PositionUpdate(BaseModel):
    """岗位更新"""

    code: str | None = Field(None, description="岗位编码")
    name: str | None = Field(None, description="岗位名称")
    org_id: str | None = Field(None, description="所属部门 ID")
    job_level: str | None = Field(None, description="职级")
    headcount: int | None = Field(None, description="编制人数")
    status: str | None = Field(None, description="岗位状态")


class PositionResponse(BaseModel):
    """岗位列表项（在岗人数实时统计非落库字段）"""

    id: str = Field(..., description="岗位 ID")
    code: str = Field(..., description="岗位编码")
    name: str = Field(..., description="岗位名称")
    org_id: str | None = Field(None, description="所属部门 ID")
    job_level: str | None = Field(None, description="职级")
    headcount: int | None = Field(None, description="编制人数")
    active_employee_count: int = Field(0, description="在岗人数")
    status: str = Field(..., description="岗位状态")
