"""薪酬域 Schema（薪酬项/类别字典/职级薪带/定薪调薪/发薪批次）

金额口径：全部为元（DECIMAL(12,2)），响应明示单位，无浮点裸算。
"""

from __future__ import annotations

from datetime import date

from pydantic import Field

from framework.schemas import BaseModel


# --------------------------------------------------------------------- 薪酬项


class SalaryItemCreate(BaseModel):
    """薪酬项创建"""

    code: str = Field(..., description="薪酬项编码")
    name: str = Field(..., description="薪酬项名称")
    category: str = Field(..., description="所属类别")
    ext_data: dict | None = Field(
        None,
        description="规则元数据（taxable/social_security_base/monthly_fixed/unit）",
    )
    sort: int = Field(0, description="排序号")


class SalaryItemUpdate(BaseModel):
    """薪酬项更新"""

    name: str | None = Field(None, description="薪酬项名称")
    category: str | None = Field(None, description="所属类别")
    ext_data: dict | None = Field(
        None,
        description="规则元数据（taxable/social_security_base/monthly_fixed/unit）",
    )
    can_edit: bool | None = Field(None, description="是否可编辑（false=停用）")
    sort: int | None = Field(None, description="排序号")


class SalaryItemResponse(BaseModel):
    """薪酬项"""

    id: str = Field(..., description="薪酬项 ID")
    code: str = Field(..., description="薪酬项编码")
    name: str = Field(..., description="薪酬项名称")
    category: str = Field(..., description="所属类别")
    ext_data: dict | None = Field(
        None,
        description="规则元数据（taxable/social_security_base/monthly_fixed/unit）",
    )
    can_edit: bool = Field(..., description="是否可编辑（false=停用）")
    sort: int = Field(..., description="排序号")


class SalaryItemPaginatedListResponse(BaseModel):
    """薪酬项分页列表"""

    total: int = Field(..., description="总数")
    items: list[SalaryItemResponse] = Field(..., description="列表数据")


class SalaryCategoriesResponse(BaseModel):
    """类别字典"""

    categories: list[str] = Field(..., description="类别清单")


class SalaryCategoriesUpdate(BaseModel):
    """类别字典整体更新"""

    categories: list[str] = Field(..., description="类别清单（全量覆盖）")


# --------------------------------------------------------------------- 职级薪带


class SalaryBandCreate(BaseModel):
    """职级薪带创建"""

    job_level: str = Field(..., description="职级")
    min_salary: float = Field(..., description="薪带下限（元/月）")
    mid_salary: float = Field(..., description="薪带中位（元/月）")
    max_salary: float = Field(..., description="薪带上限（元/月）")
    effective_from: date = Field(..., description="生效日期起")
    effective_to: date | None = Field(None, description="生效日期止")


class SalaryBandUpdate(BaseModel):
    """职级薪带更新"""

    min_salary: float | None = Field(None, description="薪带下限（元/月）")
    mid_salary: float | None = Field(None, description="薪带中位（元/月）")
    max_salary: float | None = Field(None, description="薪带上限（元/月）")
    effective_from: date | None = Field(None, description="生效日期起")
    effective_to: date | None = Field(None, description="生效日期止")


class SalaryBandResponse(BaseModel):
    """职级薪带"""

    id: str = Field(..., description="职级薪带 ID")
    job_level: str = Field(..., description="职级")
    min_salary: float = Field(..., description="薪带下限（元/月）")
    mid_salary: float = Field(..., description="薪带中位（元/月）")
    max_salary: float = Field(..., description="薪带上限（元/月）")
    effective_from: date = Field(..., description="生效日期起")
    effective_to: date | None = Field(None, description="生效日期止")


class SalaryBandPaginatedListResponse(BaseModel):
    """职级薪带分页列表"""

    total: int = Field(..., description="总数")
    items: list[SalaryBandResponse] = Field(..., description="列表数据")


# --------------------------------------------------------------------- 定薪调薪


class SalaryPackageCreate(BaseModel):
    """调薪（一事一流水：按薪酬项逐行闭合旧区间 + 生成新区间）"""

    items: list[SalaryPackageItemCreate] = Field(..., description="定薪明细行")
    reason: str = Field("adjust", description="定薪原因（hire/adjust/promotion/perf）")
    effective_from: date = Field(..., description="生效日期")


class SalaryPackageItemCreate(BaseModel):
    """定薪明细行"""

    item_id: str = Field(..., description="薪酬项 ID")
    amount: float = Field(..., description="金额（元/月）")


class SalaryPackageResponse(BaseModel):
    """定薪流水"""

    id: str = Field(..., description="定薪流水 ID")
    employee_id: str = Field(..., description="员工 ID")
    item_id: str = Field(..., description="薪酬项 ID")
    item_code: str | None = Field(None, description="薪酬项编码")
    item_name: str | None = Field(None, description="薪酬项名称")
    category: str | None = Field(None, description="所属类别")
    amount: float = Field(..., description="金额（元/月）")
    reason: str = Field(..., description="定薪原因（hire/adjust/promotion/perf）")
    effective_from: date = Field(..., description="生效日期")
    effective_to: date | None = Field(None, description="区间截止日期")


class SalaryPackagePaginatedListResponse(BaseModel):
    """定薪流水分页列表"""

    total: int = Field(..., description="总数")
    items: list[SalaryPackageResponse] = Field(..., description="列表数据")


class BandComparison(BaseModel):
    """薪带对标（方案总额相对职级带宽位置）"""

    job_level: str = Field(..., description="职级")
    total: float = Field(..., description="方案总额（元/月）")
    band_min: float | None = Field(None, description="薪带下限（元/月）")
    band_max: float | None = Field(None, description="薪带上限（元/月）")
    position: str = Field(..., description="带宽位置（below/within/above/none）")


class ComparisonResponse(BaseModel):
    """定薪与薪带对标统计（部门/职级切片）"""

    slices: list[ComparisonSlice] = Field(..., description="对标切片列表")


class ComparisonSlice(BaseModel):
    """定薪对标切片（部门/职级）"""

    job_level: str = Field(..., description="职级")
    org_id: str | None = Field(None, description="部门 ID")
    employee_count: int = Field(..., description="员工数")
    avg_total: float = Field(..., description="平均薪酬总额（元/月）")
    band_min: float | None = Field(None, description="薪带下限（元/月）")
    band_max: float | None = Field(None, description="薪带上限（元/月）")


# --------------------------------------------------------------------- 发薪批次


class PayrollRunCreate(BaseModel):
    """发薪批次创建"""

    period: str = Field(..., description="发薪周期（YYYY-MM）")


class PayrollRunResponse(BaseModel):
    """发薪批次"""

    id: str = Field(..., description="发薪批次 ID")
    period: str = Field(..., description="发薪周期（YYYY-MM）")
    status: str = Field(..., description="批次状态")
    total_amount: float | None = Field(None, description="发薪总额（元）")
    employee_count: int | None = Field(None, description="发薪人数")
    pay_date: date | None = Field(None, description="发薪日期")


class PayrollRunPaginatedListResponse(BaseModel):
    """发薪批次分页列表"""

    total: int = Field(..., description="总数")
    items: list[PayrollRunResponse] = Field(..., description="列表数据")


class PayrollEntryUpdate(BaseModel):
    """发薪明细行更新"""

    amount: float = Field(..., description="发放金额（元）")
    note: str | None = Field(None, description="备注")


class PayrollEntryResponse(BaseModel):
    """发薪明细行"""

    id: str = Field(..., description="发薪明细行 ID")
    run_id: str = Field(..., description="发薪批次 ID")
    employee_id: str = Field(..., description="员工 ID")
    employee_no: str | None = Field(None, description="员工工号")
    employee_name: str | None = Field(None, description="员工姓名")
    item_id: str = Field(..., description="薪酬项 ID")
    item_code: str = Field(..., description="薪酬项编码")
    amount: float = Field(..., description="发放金额（元）")
    note: str | None = Field(None, description="备注")


class PayrollEntryPaginatedListResponse(BaseModel):
    """发薪明细分页列表"""

    total: int = Field(..., description="总数")
    items: list[PayrollEntryResponse] = Field(..., description="列表数据")
