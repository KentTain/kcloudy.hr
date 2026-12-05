"""员工扩展属性 DTO（属性组 / 定义 / 实例值）"""

from typing import Any

from pydantic import Field

from framework.schemas import BaseModel


class FieldGroupCreate(BaseModel):
    """属性组创建"""

    code: str = Field(..., description="属性组编码")
    name: str = Field(..., description="属性组名称")
    sort: int = Field(0, description="排序号")


class FieldGroupUpdate(BaseModel):
    """属性组更新"""

    name: str | None = Field(None, description="属性组名称")
    sort: int | None = Field(None, description="排序号")


class FieldGroupResponse(BaseModel):
    """属性组"""

    id: str = Field(..., description="属性组 ID")
    code: str = Field(..., description="属性组编码")
    name: str = Field(..., description="属性组名称")
    sort: int = Field(..., description="排序号")


class FieldDefinitionCreate(BaseModel):
    """属性定义创建"""

    group_id: str = Field(..., description="所属属性组 ID")
    name: str = Field(..., description="属性名称")
    data_type: str = Field(..., description="数据类型")
    ext_data: dict[str, Any] | None = Field(None, description="扩展配置（控件/选项等）")
    is_require: bool = Field(False, description="是否必填")
    can_edit: bool = Field(True, description="是否可编辑")
    sort: int = Field(0, description="排序号")


class FieldDefinitionUpdate(BaseModel):
    """属性定义更新"""

    name: str | None = Field(None, description="属性名称")
    data_type: str | None = Field(None, description="数据类型")
    ext_data: dict[str, Any] | None = Field(None, description="扩展配置（控件/选项等）")
    is_require: bool | None = Field(None, description="是否必填")
    can_edit: bool | None = Field(None, description="是否可编辑")
    sort: int | None = Field(None, description="排序号")


class FieldDefinitionResponse(BaseModel):
    """属性定义"""

    id: str = Field(..., description="属性定义 ID")
    group_id: str = Field(..., description="所属属性组 ID")
    name: str = Field(..., description="属性名称")
    data_type: str = Field(..., description="数据类型")
    ext_data: dict[str, Any] | None = Field(None, description="扩展配置（控件/选项等）")
    is_require: bool = Field(..., description="是否必填")
    can_edit: bool = Field(..., description="是否可编辑")
    sort: int = Field(..., description="排序号")


class AttributeValueItem(BaseModel):
    """定义 + 员工值合并结构（未配置值回 None）"""

    definition_id: str = Field(..., description="属性定义 ID")
    group_id: str = Field(..., description="所属属性组 ID")
    name: str = Field(..., description="属性名称")
    data_type: str = Field(..., description="数据类型")
    ext_data: dict[str, Any] | None = Field(None, description="扩展配置（控件/选项等）")
    is_require: bool = Field(..., description="是否必填")
    can_edit: bool = Field(..., description="是否可编辑")
    sort: int = Field(..., description="排序号")
    value: Any = Field(None, description="员工属性值（未配置为空）")
    raw_value: str | None = Field(None, description="原始值文本")


class EmployeeAttributesSave(BaseModel):
    """员工属性整体保存（只处理出现的键）"""

    values: dict[str, Any] = Field(..., description="属性值表（键=属性定义 ID）")
