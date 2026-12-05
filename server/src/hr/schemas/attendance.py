"""考勤域 Schema（考勤记录 / 总览统计 / 导入批次）"""

from __future__ import annotations

from datetime import date, datetime

from pydantic import Field

from framework.schemas import BaseModel


# --------------------------------------------------------------------- 考勤记录


class AttendanceRecordResponse(BaseModel):
    """考勤记录"""

    id: str = Field(..., description="考勤记录 ID")
    employee_id: str = Field(..., description="员工 ID")
    employee_no: str | None = Field(None, description="员工工号")
    employee_name: str | None = Field(None, description="员工姓名")
    org_id: str | None = Field(None, description="部门 ID")
    work_date: date = Field(..., description="工作日期")
    check_in_time: datetime | None = Field(None, description="签到时间")
    check_out_time: datetime | None = Field(None, description="签退时间")
    work_hours: float | None = Field(None, description="工作时长（小时）")
    overtime_hours: float | None = Field(None, description="加班时长（小时）")
    status: str = Field(
        ...,
        description="考勤状态（normal/late/early_leave/late_early/absent/missing_card/leave/trip）",
    )
    source: str = Field(..., description="记录来源（excel/ai/leave）")
    remark: str | None = Field(None, description="备注")


class AttendanceRecordPaginatedListResponse(BaseModel):
    """考勤记录分页列表"""

    total: int = Field(..., description="总数")
    items: list[AttendanceRecordResponse] = Field(..., description="列表数据")


# --------------------------------------------------------------------- 总览统计


class AttendanceStatsCards(BaseModel):
    """统计卡（随筛选联动）"""

    total_records: int = Field(..., description="考勤记录总数")
    attendance_count: int = Field(
        ..., description="出勤人次（normal/late/early_leave/late_early/missing_card）"
    )
    late_count: int = Field(..., description="迟到人次（late/late_early）")
    early_leave_count: int = Field(
        ..., description="早退人次（early_leave/late_early）"
    )
    absent_count: int = Field(..., description="缺勤人次（absent）")
    attendance_rate: float | None = Field(
        None, description="出勤率（百分数，无记录为空）"
    )


class AttendanceOrgStat(BaseModel):
    """部门统计行（部门名称经 iam 组织信息渲染）"""

    org_id: str = Field(..., description="部门 ID")
    total_records: int = Field(..., description="考勤记录总数")
    attendance_count: int = Field(..., description="出勤人次")
    late_count: int = Field(..., description="迟到人次")
    early_leave_count: int = Field(..., description="早退人次")
    missing_card_count: int = Field(..., description="缺卡人次")
    absent_count: int = Field(..., description="缺勤人次")
    attendance_rate: float | None = Field(None, description="出勤率（百分数）")


class AttendanceStatsResponse(BaseModel):
    """考勤总览统计"""

    cards: AttendanceStatsCards = Field(..., description="统计卡")
    org_slices: list[AttendanceOrgStat] = Field(..., description="部门统计列表")


# --------------------------------------------------------------------- 导入批次


class AttendanceRowResult(BaseModel):
    """导入行级校验明细（data 承载解析出的标准字段值，供确认导入落库）"""

    row_index: int = Field(..., description="行序号")
    employee_no: str | None = Field(None, description="员工工号")
    employee_name: str | None = Field(None, description="员工姓名")
    work_date: str | None = Field(None, description="工作日期")
    parseable: bool = Field(True, description="是否可解析（可导入）")
    error: str | None = Field(
        None, description="失败原因（未匹配员工/字段缺失/格式错误）"
    )
    selected: bool = Field(True, description="AI 通道勾选状态（默认勾选可解析行）")
    data: dict | None = Field(
        None, description="标准字段值（employee_no/work_date/check_in/...）"
    )


class AttendanceBatchResponse(BaseModel):
    """考勤导入批次"""

    id: str = Field(..., description="批次 ID")
    channel: str = Field(..., description="导入通道（excel/ai）")
    status: str = Field(
        ..., description="批次状态（pending/parsing/parsed/completed/failed）"
    )
    file_id: str | None = Field(None, description="文件 ID")
    filename: str | None = Field(None, description="文件名")
    field_mapping: dict | None = Field(None, description="字段映射")
    row_results: list[AttendanceRowResult] | None = Field(
        None, description="行级校验明细"
    )
    new_count: int = Field(0, description="新增记录数")
    overwrite_count: int = Field(0, description="覆盖记录数")
    discard_count: int = Field(0, description="丢弃记录数")
    fail_count: int = Field(0, description="失败记录数")
    created_at: datetime | None = Field(None, description="创建时间")


class AttendanceImportResult(BaseModel):
    """Excel 导入（dryRun 预检 / 正式导入）结果"""

    batch_id: str = Field(..., description="批次 ID")
    dry_run: bool = Field(..., description="是否预检（dryRun 不落库）")
    row_results: list[AttendanceRowResult] = Field(..., description="行级校验明细")
    new_count: int = Field(0, description="新增记录数")
    overwrite_count: int = Field(0, description="覆盖记录数")
    fail_count: int = Field(0, description="失败行数")
