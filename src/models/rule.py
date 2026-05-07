"""
通用规则数据模型

作用：定义拆分规则的通用数据结构。
- 不再硬编码"任务编号"等业务字段
- 所有参数从外部传入，适配任何表格
"""

from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field


class ViewRule(BaseModel):
    """单个视图规则"""
    name: str = Field(..., description="视图名称")
    file_name: str = Field(..., description="输出文件名")
    visible_columns: List[str] = Field(..., description="可见列列表")
    row_filter: Optional[Dict[str, str]] = Field(None, description="行过滤条件，如 {'column': '状态', 'value': '进行中'}")
    watch_columns: List[str] = Field(default_factory=list, description="重点关注列")


class SplitConfig(BaseModel):
    """通用拆分配置，从 SKILL.md 的 YAML 块中加载"""
    key_column: str = Field(..., description="唯一标识列名")
    sheet_name: str = Field("Sheet1", description="工作表名称")
    views: List[ViewRule] = Field(..., description="视图列表")