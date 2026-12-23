"""
Excel 解析模板模型
"""
from sqlalchemy import Column, String, Text, JSON

from app.base_model import BaseModel


class ExcelParseTemplate(BaseModel):
    """Excel 解析模板，用于复用 parse_config 配置"""

    __tablename__ = "ai_excel_parse_template"

    name = Column(String(100), nullable=False, comment="模板名称")
    code = Column(String(100), unique=True, nullable=False, comment="模板编码")
    description = Column(Text, default="", comment="描述")
    config = Column(JSON, default=dict, comment="解析配置 JSON")
    sample_file_id = Column(String(36), nullable=True, comment="样例文件 ID")
