"""合同与材料附件域 DTO"""

from datetime import date

from pydantic import Field

from framework.schemas import BaseModel


class ContractCreate(BaseModel):
    """新签合同"""

    employee_id: str = Field(..., description="员工 ID")
    contract_no: str = Field(..., description="合同编号")
    contract_type: str = Field(..., description="合同类型")
    start_date: date = Field(..., description="合同开始日期")
    end_date: date | None = Field(None, description="合同结束日期")
    company: str | None = Field(None, description="签约公司")
    signed_date: date | None = Field(None, description="签订日期")
    expiry_remind: bool = Field(False, description="到期提醒开关")
    attachment: str | None = Field(None, description="附件文件 ID")
    remark: str | None = Field(None, description="备注")


class ContractRenew(BaseModel):
    """续签（旧合同区间闭合 + 新合同生效）"""

    contract_no: str = Field(..., description="合同编号")
    contract_type: str = Field(..., description="合同类型")
    start_date: date = Field(..., description="合同开始日期")
    end_date: date | None = Field(None, description="合同结束日期")
    company: str | None = Field(None, description="签约公司")
    signed_date: date | None = Field(None, description="签订日期")
    expiry_remind: bool = Field(False, description="到期提醒开关")
    attachment: str | None = Field(None, description="附件文件 ID")
    remark: str | None = Field(None, description="备注")


class ContractUpdate(BaseModel):
    """合同编辑（备注/提醒开关/附件）"""

    expiry_remind: bool | None = Field(None, description="到期提醒开关")
    attachment: str | None = Field(None, description="附件文件 ID")
    remark: str | None = Field(None, description="备注")


class ContractResponse(BaseModel):
    """合同记录卡"""

    id: str
    employee_id: str
    contract_no: str
    contract_type: str
    start_date: date
    end_date: date | None = None
    company: str | None = None
    signed_date: date | None = None
    status: str
    expiry_remind: bool
    attachment: str | None = None
    remark: str | None = None


class AttachmentResponse(BaseModel):
    """材料附件"""

    id: str
    employee_id: str
    doc_type: str
    file_id: str
    file_name: str
    file_url: str | None = None


class AttachmentUploadResponse(BaseModel):
    """材料附件上传结果"""

    id: str
    employee_id: str
    doc_type: str
    file_name: str
