"""员工域 DTO（花名册查询 / 建档编辑 / 统计 / 开通账号 / 详情聚合）"""

from datetime import date

from pydantic import Field

from framework.schemas import BaseModel, BasePaginatedQuery


class EmployeePaginatedQuery(BasePaginatedQuery):
    """员工分页查询"""

    org_id: str | None = Field(None, description="部门 ID")
    status: str | None = Field(None, description="员工状态")
    position_id: str | None = Field(None, description="岗位 ID")
    job_level: str | None = Field(None, description="职级")


class EmployeeStatsResponse(BaseModel):
    """员工统计卡（在编/试用/本月新入职/离职率）"""

    active_count: int = Field(0, description="在编人数")
    probation_count: int = Field(0, description="试用人数")
    month_hired_count: int = Field(0, description="本月新入职人数")
    turnover_rate: float = Field(0.0, description="离职率（百分数）")


class EmployeeCreate(BaseModel):
    """入职建档"""

    name: str = Field(..., description="员工姓名")
    gender: str | None = Field(None, description="性别")
    birth_date: date | None = Field(None, description="出生日期")
    id_card: str | None = Field(None, description="身份证号（敏感字段）")
    bank_card: str | None = Field(None, description="银行卡号（敏感字段）")
    bank_name: str | None = Field(None, description="开户行")
    phone: str | None = Field(None, description="手机号")
    work_email: str | None = Field(None, description="工作邮箱")
    org_id: str | None = Field(None, description="部门 ID")
    position_id: str | None = Field(None, description="岗位 ID")
    job_level: str | None = Field(None, description="职级")
    status: str = Field("pending", description="员工状态")
    hire_date: date = Field(..., description="入职日期")
    attribute_values: dict[str, object] | None = Field(None, description="扩展属性值表")


class EmployeeUpdate(BaseModel):
    """员工编辑（敏感字段提交掩码/空表示保留原值）"""

    name: str | None = Field(None, description="员工姓名")
    gender: str | None = Field(None, description="性别")
    birth_date: date | None = Field(None, description="出生日期")
    id_card: str | None = Field(
        None, description="身份证号（敏感字段，掩码/空保留原值）"
    )
    bank_card: str | None = Field(
        None, description="银行卡号（敏感字段，掩码/空保留原值）"
    )
    bank_name: str | None = Field(None, description="开户行")
    phone: str | None = Field(None, description="手机号")
    work_email: str | None = Field(None, description="工作邮箱")
    org_id: str | None = Field(None, description="部门 ID")
    position_id: str | None = Field(None, description="岗位 ID")
    job_level: str | None = Field(None, description="职级")
    status: str | None = Field(None, description="员工状态")


class EmployeeResponse(BaseModel):
    """员工列表项"""

    id: str = Field(..., description="员工 ID")
    employee_no: str = Field(..., description="员工工号")
    name: str = Field(..., description="员工姓名")
    gender: str | None = Field(None, description="性别")
    phone: str | None = Field(None, description="手机号")
    work_email: str | None = Field(None, description="工作邮箱")
    org_id: str | None = Field(None, description="部门 ID")
    position_id: str | None = Field(None, description="岗位 ID")
    job_level: str | None = Field(None, description="职级")
    status: str = Field(..., description="员工状态")
    hire_date: date = Field(..., description="入职日期")
    regular_date: date | None = Field(None, description="转正日期")
    offboard_date: date | None = Field(None, description="离职日期")
    user_id: str | None = Field(None, description="关联用户 ID")
    has_account: bool = Field(False, description="是否已开通账号")


class SensitiveView(BaseModel):
    """敏感字段明文视图（有 hr:employee:sensitive 权限时返回，明文查看写审计）"""

    id_card: str | None = Field(None, description="身份证号明文")
    bank_card: str | None = Field(None, description="银行卡号明文")


class EmployeeDetailResponse(EmployeeResponse):
    """员工详情（敏感字段掩码，明文经 sensitive 视图接口）"""

    birth_date: date | None = Field(None, description="出生日期")
    id_card_masked: str | None = Field(None, description="身份证号（掩码）")
    bank_card_masked: str | None = Field(None, description="银行卡号（掩码）")
    bank_name: str | None = Field(None, description="开户行")


class AccountOpenResponse(BaseModel):
    """开通系统账号结果（初始密码一次性回显）"""

    employee_id: str = Field(..., description="员工 ID")
    user_id: str = Field(..., description="用户 ID")
    username: str = Field(..., description="用户名")
    initial_password: str = Field(..., description="初始密码")


class EmployeeImportRow(BaseModel):
    """批量导入行"""

    name: str = Field(..., description="员工姓名")
    gender: str | None = Field(None, description="性别")
    birth_date: date | None = Field(None, description="出生日期")
    id_card: str | None = Field(None, description="身份证号（敏感字段）")
    phone: str | None = Field(None, description="手机号")
    work_email: str | None = Field(None, description="工作邮箱")
    org_id: str | None = Field(None, description="部门 ID")
    position_id: str | None = Field(None, description="岗位 ID")
    job_level: str | None = Field(None, description="职级")
    hire_date: date = Field(..., description="入职日期")
    status: str = Field("pending", description="员工状态")


class EmployeeImportRequest(BaseModel):
    """批量导入请求（dryRun 预检不落库）"""

    dry_run: bool = Field(False, description="是否预检（dryRun 不落库）")
    rows: list[EmployeeImportRow] = Field(..., description="导入数据行")


class EmployeeImportRowResult(BaseModel):
    """导入行结果"""

    row_index: int = Field(..., description="行序号")
    success: bool = Field(..., description="是否成功")
    employee_no: str | None = Field(None, description="生成的员工工号")
    error: str | None = Field(None, description="失败原因")


class EmployeeImportResponse(BaseModel):
    """导入结果"""

    dry_run: bool = Field(..., description="是否预检（dryRun 不落库）")
    total: int = Field(..., description="总行数")
    success_count: int = Field(..., description="成功行数")
    failure_count: int = Field(..., description="失败行数")
    rows: list[EmployeeImportRowResult] = Field(..., description="行级结果列表")
