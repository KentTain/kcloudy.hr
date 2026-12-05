"""招聘域 Schema（需求/发布/候选人/投递/面试/Offer/聚合单）"""

from __future__ import annotations

from datetime import date, datetime

from pydantic import Field

from framework.schemas import BaseModel, BasePaginatedQuery


# --------------------------------------------------------------------- 招聘需求


class RequisitionCreate(BaseModel):
    """招聘需求创建"""

    title: str = Field(..., description="需求标题")
    org_id: str = Field(..., description="用人部门 ID")
    position_id: str | None = Field(None, description="岗位 ID")
    headcount: int = Field(..., description="招聘人数")
    job_level: str | None = Field(None, description="职级")
    salary_min: float | None = Field(None, description="薪资下限（元/月）")
    salary_max: float | None = Field(None, description="薪资上限（元/月）")
    priority: str = Field("medium", description="优先级（low/medium/high/urgent）")
    jd: str | None = Field(None, description="职位描述")
    channels: list[str] | None = Field(
        None, description="发布渠道（非空时创建后立即发布）"
    )


class RequisitionUpdate(BaseModel):
    """招聘需求更新"""

    title: str | None = Field(None, description="需求标题")
    org_id: str | None = Field(None, description="用人部门 ID")
    position_id: str | None = Field(None, description="岗位 ID")
    headcount: int | None = Field(None, description="招聘人数")
    job_level: str | None = Field(None, description="职级")
    salary_min: float | None = Field(None, description="薪资下限（元/月）")
    salary_max: float | None = Field(None, description="薪资上限（元/月）")
    priority: str | None = Field(None, description="优先级（low/medium/high/urgent）")
    jd: str | None = Field(None, description="职位描述")


class RequisitionQuery(BasePaginatedQuery):
    """招聘需求分页查询"""

    status: str | None = Field(None, description="需求状态")
    priority: str | None = Field(None, description="优先级")
    org_id: str | None = Field(None, description="用人部门 ID")


class PostingResponse(BaseModel):
    """渠道发布记录"""

    id: str = Field(..., description="发布记录 ID")
    channel: str = Field(..., description="发布渠道")
    status: str = Field(..., description="发布状态")
    external_post_id: str | None = Field(None, description="渠道侧帖子 ID")
    published_at: datetime | None = Field(None, description="发布时间")


class RequisitionResponse(BaseModel):
    """招聘需求"""

    id: str = Field(..., description="需求 ID")
    req_no: str = Field(..., description="需求编号")
    title: str = Field(..., description="需求标题")
    org_id: str = Field(..., description="用人部门 ID")
    position_id: str | None = Field(None, description="岗位 ID")
    headcount: int = Field(..., description="招聘人数")
    job_level: str | None = Field(None, description="职级")
    salary_min: float | None = Field(None, description="薪资下限（元/月）")
    salary_max: float | None = Field(None, description="薪资上限（元/月）")
    priority: str = Field(..., description="优先级（low/medium/high/urgent）")
    status: str = Field(..., description="需求状态")
    jd: str | None = Field(None, description="职位描述")
    filled_count: int = Field(..., description="已入职人数")
    postings: list[PostingResponse] = Field(
        default_factory=list, description="渠道发布记录列表"
    )


class RequisitionPaginatedListResponse(BaseModel):
    """招聘需求分页列表"""

    total: int = Field(..., description="总数")
    items: list[RequisitionResponse] = Field(..., description="列表数据")


class FunnelStat(BaseModel):
    """漏斗阶段统计项"""

    stage: str = Field(..., description="投递阶段")
    count: int = Field(..., description="数量")


class FunnelResponse(BaseModel):
    """招聘漏斗统计"""

    requisition_id: str | None = Field(None, description="需求 ID（空=全量）")
    stats: list[FunnelStat] = Field(..., description="阶段统计列表")


# --------------------------------------------------------------------- 候选人


class CandidateCreate(BaseModel):
    """候选人创建"""

    name: str = Field(..., description="候选人姓名")
    phone: str | None = Field(None, description="手机号")
    email: str | None = Field(None, description="邮箱")
    source_channel: str = Field("manual", description="来源渠道")
    requisition_id: str | None = Field(
        None, description="关联需求 ID（关联时同步产生投递）"
    )


class CandidateUpdate(BaseModel):
    """候选人更新"""

    name: str | None = Field(None, description="候选人姓名")
    phone: str | None = Field(None, description="手机号")
    email: str | None = Field(None, description="邮箱")
    is_blacklist: bool | None = Field(None, description="是否拉黑")


class CandidateQuery(BasePaginatedQuery):
    """候选人分页查询"""

    stage: str | None = Field(None, description="投递阶段")
    channel: str | None = Field(None, description="来源渠道")
    requisition_id: str | None = Field(None, description="关联需求 ID")
    include_blacklist: bool = Field(False, description="是否包含黑名单候选人")


class CandidateResponse(BaseModel):
    """候选人"""

    id: str = Field(..., description="候选人 ID")
    name: str = Field(..., description="候选人姓名")
    phone: str | None = Field(None, description="手机号")
    email: str | None = Field(None, description="邮箱")
    source_channel: str | None = Field(None, description="来源渠道")
    is_blacklist: bool = Field(..., description="是否拉黑")
    profile: dict | None = Field(None, description="简历画像")
    resume_file: str | None = Field(None, description="简历文件 ID")


class CandidatePaginatedListResponse(BaseModel):
    """候选人分页列表"""

    total: int = Field(..., description="总数")
    items: list[CandidateResponse] = Field(..., description="列表数据")


class MergeSuggestion(BaseModel):
    """候选人合并建议"""

    candidate_id: str = Field(..., description="待合并候选人 ID")
    target_id: str = Field(..., description="合并目标候选人 ID")
    matched_by: str = Field(..., description="命中依据（phone/email）")


class StageUpdate(BaseModel):
    """投递阶段流转"""

    stage: str = Field(..., description="目标阶段")
    remark: str | None = Field(None, description="备注")


class StageHistoryEntry(BaseModel):
    """阶段流转历史项"""

    stage: str = Field(..., description="阶段")
    operator_id: str | None = Field(None, description="操作人 ID")
    operated_at: datetime = Field(..., description="操作时间")
    remark: str | None = Field(None, description="备注")


class ApplicationResponse(BaseModel):
    """投递申请"""

    id: str = Field(..., description="投递申请 ID")
    candidate_id: str = Field(..., description="候选人 ID")
    candidate_name: str | None = Field(None, description="候选人姓名")
    requisition_id: str = Field(..., description="招聘需求 ID")
    requisition_title: str | None = Field(None, description="需求标题")
    stage: str = Field(..., description="投递阶段")
    stage_history: list[StageHistoryEntry] = Field(
        default_factory=list, description="阶段流转历史"
    )
    match_score: float | None = Field(None, description="人岗匹配分")
    apply_time: datetime = Field(..., description="投递时间")
    employee_id: str | None = Field(None, description="转化后的员工 ID")


class ApplicationPaginatedListResponse(BaseModel):
    """投递申请分页列表"""

    total: int = Field(..., description="总数")
    items: list[ApplicationResponse] = Field(..., description="列表数据")


# --------------------------------------------------------------------- 面试


class InterviewCreate(BaseModel):
    """面试安排创建"""

    application_id: str = Field(..., description="投递申请 ID")
    interviewer_id: str = Field(..., description="面试官 ID")
    scheduled_at: datetime = Field(..., description="面试时间")
    interview_form: str = Field("onsite", description="面试形式（onsite/video/phone）")


class InterviewUpdate(BaseModel):
    """面试安排更新"""

    scheduled_at: datetime | None = Field(
        None, description="面试时间（改期通知面试官）"
    )
    result: str | None = Field(None, description="面试结论（pass/fail）")
    feedback: str | None = Field(None, description="面试反馈")


class InterviewResponse(BaseModel):
    """面试安排"""

    id: str = Field(..., description="面试安排 ID")
    application_id: str = Field(..., description="投递申请 ID")
    round: int = Field(..., description="面试轮次")
    interviewer_id: str = Field(..., description="面试官 ID")
    scheduled_at: datetime = Field(..., description="面试时间")
    interview_form: str = Field(..., description="面试形式（onsite/video/phone）")
    result: str = Field(..., description="面试结论（pass/fail）")
    feedback: str | None = Field(None, description="面试反馈")
    ai_summary: str | None = Field(None, description="AI 面试纪要")


class InterviewPaginatedListResponse(BaseModel):
    """面试安排分页列表"""

    total: int = Field(..., description="总数")
    items: list[InterviewResponse] = Field(..., description="列表数据")


# --------------------------------------------------------------------- Offer


class OfferCreate(BaseModel):
    """Offer 创建"""

    application_id: str = Field(..., description="投递申请 ID")
    salary_snapshot: dict = Field(..., description="定薪快照（item_code → 金额，元）")
    valid_until: datetime | None = Field(None, description="有效期截止时间")


class OfferResponse(BaseModel):
    """Offer 记录"""

    id: str = Field(..., description="Offer 记录 ID")
    application_id: str = Field(..., description="投递申请 ID")
    salary_snapshot: dict = Field(..., description="定薪快照（item_code → 金额，元）")
    status: str = Field(..., description="Offer 状态")
    valid_until: datetime | None = Field(None, description="有效期截止时间")
    sent_at: datetime | None = Field(None, description="发送时间")


class OfferOnboardCreate(BaseModel):
    """入职转化建档（hire_date 缺省今日；岗位缺省沿用需求配置）"""

    hire_date: date | None = Field(None, description="入职日期（缺省今日）")
    position_id: str | None = Field(None, description="岗位 ID（缺省沿用需求配置）")


# --------------------------------------------------------------------- 招聘聚合单（流程测试载体）


class BundleOfferInput(BaseModel):
    """聚合行内 Offer 孙对象（类型化定薪快照，落库进 salary_snapshot）"""

    monthly_salary: float = Field(..., description="月薪（元）")
    sign_on_bonus: float | None = Field(None, description="签约奖金（元）")
    year_end_bonus: float | None = Field(None, description="年终奖（元）")
    valid_until: datetime | None = Field(None, description="有效期截止时间")


class BundleApplicationInput(BaseModel):
    """聚合明细行（内嵌候选人字段；application_id 仅编辑行匹配用，创建时忽略）"""

    application_id: str | None = Field(
        None, description="投递申请 ID（编辑行匹配用，创建时忽略）"
    )
    candidate_name: str = Field(..., description="候选人姓名")
    candidate_phone: str | None = Field(None, description="候选人手机号")
    candidate_email: str | None = Field(None, description="候选人邮箱")
    candidate_source_channel: str = Field("manual", description="候选人来源渠道")
    match_score: float | None = Field(None, description="人岗匹配分")
    offer: BundleOfferInput | None = Field(None, description="行内 Offer（1:1，可选）")


class RequisitionBundleCreate(BaseModel):
    """聚合单创建：父=需求字段，applications=子明细，行内 offer=孙对象（1:1）"""

    title: str = Field(..., description="需求标题")
    org_id: str = Field(..., description="用人部门 ID")
    position_id: str | None = Field(None, description="岗位 ID")
    headcount: int = Field(..., description="招聘人数")
    job_level: str | None = Field(None, description="职级")
    salary_min: float | None = Field(None, description="薪资下限（元/月）")
    salary_max: float | None = Field(None, description="薪资上限（元/月）")
    priority: str = Field("medium", description="优先级（low/medium/high/urgent）")
    jd: str | None = Field(None, description="职位描述")
    applications: list[BundleApplicationInput] = Field(
        [], description="投递明细行（内嵌候选人字段）"
    )


class RequisitionBundleUpdate(BaseModel):
    """聚合单编辑：父字段全可选；明细按行 upsert（带 id 更新/不带新建/缺失删除）"""

    title: str | None = Field(None, description="需求标题")
    org_id: str | None = Field(None, description="用人部门 ID")
    position_id: str | None = Field(None, description="岗位 ID")
    headcount: int | None = Field(None, description="招聘人数")
    job_level: str | None = Field(None, description="职级")
    salary_min: float | None = Field(None, description="薪资下限（元/月）")
    salary_max: float | None = Field(None, description="薪资上限（元/月）")
    priority: str | None = Field(None, description="优先级（low/medium/high/urgent）")
    jd: str | None = Field(None, description="职位描述")
    applications: list[BundleApplicationInput] = Field(
        [], description="投递明细行（按行 upsert：带 id 更新/不带新建/缺失删除）"
    )


class BundleOfferResponse(BaseModel):
    """聚合行内 Offer 响应"""

    offer_id: str = Field(..., description="行内 Offer ID")
    monthly_salary: float = Field(..., description="月薪（元）")
    sign_on_bonus: float | None = Field(None, description="签约奖金（元）")
    year_end_bonus: float | None = Field(None, description="年终奖（元）")
    valid_until: datetime | None = Field(None, description="有效期截止时间")
    status: str = Field(..., description="Offer 状态")


class BundleApplicationResponse(BaseModel):
    """聚合明细行响应"""

    application_id: str = Field(..., description="投递申请 ID")
    candidate_id: str = Field(..., description="候选人 ID")
    candidate_name: str = Field(..., description="候选人姓名")
    candidate_phone: str | None = Field(None, description="候选人手机号")
    candidate_email: str | None = Field(None, description="候选人邮箱")
    candidate_source_channel: str | None = Field(None, description="候选人来源渠道")
    stage: str = Field(..., description="投递阶段")
    match_score: float | None = Field(None, description="人岗匹配分")
    apply_time: datetime = Field(..., description="投递时间")
    offer: BundleOfferResponse | None = Field(None, description="行内 Offer")


class RequisitionBundleDetailResponse(BaseModel):
    """聚合单详情"""

    id: str = Field(..., description="需求 ID")
    req_no: str = Field(..., description="需求编号")
    title: str = Field(..., description="需求标题")
    org_id: str = Field(..., description="用人部门 ID")
    position_id: str | None = Field(None, description="岗位 ID")
    headcount: int = Field(..., description="招聘人数")
    job_level: str | None = Field(None, description="职级")
    salary_min: float | None = Field(None, description="薪资下限（元/月）")
    salary_max: float | None = Field(None, description="薪资上限（元/月）")
    priority: str = Field(..., description="优先级（low/medium/high/urgent）")
    status: str = Field(..., description="需求状态")
    jd: str | None = Field(None, description="职位描述")
    applications: list[BundleApplicationResponse] = Field(
        default_factory=list, description="投递明细行列表"
    )


class RequisitionBundleListItem(BaseModel):
    """聚合单列表项"""

    id: str = Field(..., description="需求 ID")
    req_no: str = Field(..., description="需求编号")
    title: str = Field(..., description="需求标题")
    org_id: str = Field(..., description="用人部门 ID")
    headcount: int = Field(..., description="招聘人数")
    priority: str = Field(..., description="优先级")
    status: str = Field(..., description="需求状态")
    application_count: int = Field(..., description="投递明细行数")
    offer_count: int = Field(..., description="已发 Offer 行数")
