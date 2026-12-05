"""报表域 Schema（人事仪表盘 / 离职率序列 / 招聘漏斗 / 薪酬分布 / 绩效分布）"""

from datetime import date

from pydantic import Field

from framework.schemas import BaseModel

from hr.schemas.employee import EmployeeStatsResponse


class MetricRef(BaseModel):
    """指标口径引用（与 ontology 治理目录同源，ontology 缺席回退内置说明）"""

    metric: str = Field(
        ...,
        description="指标键（attrition_rate/headcount_gap/perf_rating_distribution）",
    )
    display_name: str = Field(..., description="指标显示名")
    description: str = Field(..., description="指标口径说明")
    source: str = Field(..., description="口径来源（ontology/builtin）")


class TrendPoint(BaseModel):
    """在编趋势点（按月，月末口径）"""

    month: str = Field(..., description="月份（YYYY-MM）")
    count: int = Field(..., description="在编人数")


class OrgDistributionItem(BaseModel):
    """组织分布（按在编人数）"""

    org_id: str | None = Field(None, description="部门 ID")
    count: int = Field(..., description="在编人数")


class OverviewResponse(BaseModel):
    """人事仪表盘（当期指标实时 + 趋势快照/实时）"""

    cards: EmployeeStatsResponse = Field(..., description="员工统计卡")
    headcount_trend: list[TrendPoint] = Field(..., description="在编趋势序列")
    org_distribution: list[OrgDistributionItem] = Field(..., description="组织分布列表")
    metric_ref: MetricRef | None = Field(None, description="指标口径引用")


class TurnoverPoint(BaseModel):
    """离职率序列点：离职率 = 当月离职人数 / 当月平均在编（百分数）"""

    month: str = Field(..., description="月份（YYYY-MM）")
    offboarded: int = Field(..., description="当月离职人数")
    avg_headcount: int = Field(..., description="当月平均在编人数")
    rate: float | None = Field(None, description="离职率（百分数）")


class TurnoverResponse(BaseModel):
    """离职率序列"""

    points: list[TurnoverPoint] = Field(..., description="序列点列表")
    metric_ref: MetricRef | None = Field(None, description="指标口径引用")


class FunnelStageCount(BaseModel):
    """漏斗阶段计数（按投递申请计，与候选人页口径一致）"""

    stage: str = Field(..., description="投递阶段")
    count: int = Field(..., description="投递申请数")


class ChannelStageCount(BaseModel):
    """分渠道各阶段计数（渠道=候选人来源渠道；转化率前端逐段计算）"""

    channel: str | None = Field(None, description="来源渠道")
    stages: dict[str, int] = Field(..., description="各阶段计数（键=投递阶段）")


class RecruitingReportResponse(BaseModel):
    """招聘报表（漏斗 + 分渠道阶段计数）"""

    funnel: list[FunnelStageCount] = Field(..., description="漏斗阶段计数列表")
    channels: list[ChannelStageCount] = Field(..., description="分渠道阶段计数列表")


class CompDistItem(BaseModel):
    """薪酬分布聚合项（脱敏：仅 min/mid/max，无个人粒度）"""

    key: str | None = Field(None, description="分组键（job_level 或 org_id）")
    count: int = Field(..., description="人数")
    min_amount: float = Field(..., description="最低薪酬总额（元/月）")
    mid_amount: float = Field(..., description="中位薪酬总额（元/月）")
    max_amount: float = Field(..., description="最高薪酬总额（元/月）")


class CompDistResponse(BaseModel):
    """薪酬分布（当期生效定薪按员工总额聚合；权限 hr:salary_package:read）"""

    by_level: list[CompDistItem] = Field(..., description="按职级分布")
    by_org: list[CompDistItem] = Field(..., description="按部门分布")


class CyclePerformanceItem(BaseModel):
    """closed 周期绩效汇总（评级分布按 calibrated_rating 优先回退 rating）"""

    cycle_id: str = Field(..., description="考核周期 ID")
    cycle_name: str = Field(..., description="周期名称")
    end_date: date | None = Field(None, description="周期结束日期")
    total: int = Field(..., description="参评人数")
    avg_score: float | None = Field(None, description="平均分")
    ratings: dict[str, int] = Field(..., description="评级人数分布（键=评级）")


class PerformanceReportResponse(BaseModel):
    """绩效报表（closed 周期评级分布 + 周期均分趋势，按周期截止日升序）"""

    cycles: list[CyclePerformanceItem] = Field(..., description="周期绩效汇总列表")
    metric_ref: MetricRef | None = Field(None, description="指标口径引用")


class AttritionRiskItem(BaseModel):
    """离职风险名单项（规则加权评分，实时计算）"""

    employee_id: str = Field(..., description="员工 ID")
    employee_no: str | None = Field(None, description="员工工号")
    name: str = Field(..., description="员工姓名")
    org_id: str | None = Field(None, description="部门 ID")
    score: int = Field(..., description="风险分")
    level: str = Field(..., description="风险等级（high/mid/low）")
    factors: list[str] = Field(..., description="风险因子清单")


class AttritionRiskResponse(BaseModel):
    """离职风险名单（按风险分倒序，仅含得分 > 0 的在编员工）"""

    total: int = Field(..., description="参评在编人数")
    items: list[AttritionRiskItem] = Field(..., description="风险名单列表")


class ReportAskRequest(BaseModel):
    """NL 问数请求"""

    question: str = Field(..., description="自然语言问题")


class ReportAskResponse(BaseModel):
    """NL 问数响应（仅聚合口径，不返回明细行）"""

    metric: str = Field(..., description="指标键")
    domain: str = Field(..., description="指标域")
    metric_ref: str = Field(..., description="指标口径引用")
    source: str = Field(..., description="数据来源")
    data: dict | None = Field(None, description="聚合数据")
    answer: str = Field(..., description="回答文本")
