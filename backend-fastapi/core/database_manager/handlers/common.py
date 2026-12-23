#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Handler 共享工具"""
import logging
from typing import Any, Dict

logger = logging.getLogger(__name__)


def oracle_dictionary_table_params(schema: str, table_name: str) -> dict:
    """Oracle/达梦数据字典查询绑定参数（表名大小写不敏感匹配）。"""
    return {
        "owner": (schema or "").strip().upper(),
        "table_name": (table_name or "").strip(),
    }


def normalize_oracle_column_row(row: dict) -> dict:
    """将 Oracle/达梦 元数据中的 0/1 转为 bool，便于 Pydantic 校验。"""
    normalized = dict(row)
    for key in ("is_nullable", "is_primary_key", "is_unique"):
        if key in normalized and normalized[key] is not None:
            normalized[key] = bool(normalized[key])
    return normalized


def normalize_oracle_constraint_type(constraint_type: str) -> str:
    """Oracle/达梦 ALL_CONSTRAINTS.CONSTRAINT_TYPE 单字母码 → 标准类型名。"""
    mapping = {
        "P": "PRIMARY KEY",
        "R": "FOREIGN KEY",
        "U": "UNIQUE",
        "C": "CHECK",
    }
    key = (constraint_type or "").strip().upper()
    if key in mapping:
        return mapping[key]
    normalized = key.replace("_", " ")
    if normalized in mapping.values():
        return normalized
    return (constraint_type or "CHECK").strip()


def build_oracle_foreign_key_definition(
    columns: str,
    referenced_table: str,
    referenced_columns: str,
    delete_rule: str = "",
) -> str:
    """拼装外键 definition，供前端解析 ON DELETE 规则。"""
    cols = (columns or "").strip()
    ref_table = (referenced_table or "").strip()
    ref_cols = (referenced_columns or "").strip()
    if not cols or not ref_table or not ref_cols:
        return ""
    definition = f"FOREIGN KEY ({cols}) REFERENCES {ref_table} ({ref_cols})"
    rule = (delete_rule or "").strip().upper()
    if rule and rule not in ("NO ACTION", "NONE"):
        definition += f" ON DELETE {rule}"
    return definition


def is_user_visible_table(table_name: str) -> bool:
    """过滤 Oracle/达梦 内部表、临时统计表与回收站表，避免出现在管理器列表中。"""
    name = (table_name or "").strip().upper()
    if not name:
        return False
    if name.startswith("##"):
        return False
    if name.startswith("BIN$"):
        return False
    return True


def format_size(size_bytes: int) -> str:
    """格式化字节大小"""
    if not size_bytes:
        return "0 bytes"
    if size_bytes >= 1073741824:
        return f"{size_bytes / 1073741824:.2f} GB"
    if size_bytes >= 1048576:
        return f"{size_bytes / 1048576:.2f} MB"
    if size_bytes >= 1024:
        return f"{size_bytes / 1024:.2f} KB"
    return f"{size_bytes} bytes"


def serialize_row(row: Dict[str, Any]) -> Dict[str, Any]:
    """序列化行数据"""
    for key, value in row.items():
        if hasattr(value, "isoformat"):
            row[key] = value.isoformat()
        elif isinstance(value, bytes):
            row[key] = value.decode("utf-8", errors="replace")
        elif isinstance(value, (set, frozenset)):
            row[key] = list(value)
    return row


def format_connection_error(exc: Exception) -> str:
    """将驱动异常转为可读的错误详情"""
    if exc is None:
        return "未知错误"

    if isinstance(exc, ModuleNotFoundError):
        missing = getattr(exc, "name", "") or str(exc)
        if any(token in missing for token in ("dmPython", "dmAsync", "dmsqlalchemy")):
            return (
                "达梦 Python 驱动未安装（缺少 dmPython/dmAsync）。"
                "请先 pip install -r requirements-dameng.txt，"
                "再从 $DM_HOME/drivers/python 编译安装 dmPython 与 dmAsync，"
                "并配置 LD_LIBRARY_PATH（Linux）或 PATH（Windows）。"
                "详见 backend-fastapi/docs/dameng-setup.md"
            )

    msg = str(exc).strip()
    if msg and any(token in msg for token in ("No module named 'dmPython'", "No module named 'dmAsync'")):
        return (
            "达梦 Python 驱动未安装（缺少 dmPython/dmAsync）。"
            "请先 pip install -r requirements-dameng.txt，"
            "再从 $DM_HOME/drivers/python 编译安装 dmPython 与 dmAsync。"
            "详见 backend-fastapi/docs/dameng-setup.md"
        )

    lower = msg.lower() if msg else ""
    # 仅在明确像 Azure SQL 的错误上附加产品提示，避免误伤普通 SQL Server / 其他库
    azure_like = any(
        token in lower
        for token in (
            "database.windows.net",
            "database.secure.windows.net",
            "azure sql",
            "client with ip address",
            "activedirectorypassword",
            "microsoft entra",
            "azure active directory",
            "aadsts",
        )
    )
    if azure_like:
        azure_hints = []
        if any(
            token in lower
            for token in (
                "cannot open server",
                "not currently available",
                "firewall",
                "client with ip address",
            )
        ):
            azure_hints.append("请检查 Azure SQL 防火墙是否已放行应用出口 IP")
        if any(
            token in lower
            for token in (
                "certificate",
                "ssl provider",
                "encrypt",
                "trustservercertificate",
            )
        ):
            azure_hints.append(
                "请确认已启用加密，且本机信任 Azure SQL 证书（TrustServerCertificate=no）"
            )
        if any(
            token in lower
            for token in (
                "login failed",
                "authentication failed",
                "login failed for user",
                "aadsts",
                "invalid_grant",
                "unauthorized",
            )
        ):
            azure_hints.append(
                "请确认认证方式与账号正确：SQL 认证用数据库用户；"
                "Azure Active Directory password 需填 Entra ID 用户邮箱与密码"
            )
        if any(
            token in lower
            for token in (
                "cannot open database",
                "cannot open user default database",
                "invalid database",
            )
        ):
            azure_hints.append("请确认默认数据库名与 Azure SQL 上的 database name 一致")
        if azure_hints and msg:
            return f"{msg}（提示：{'；'.join(azure_hints)}）"
        if azure_hints:
            return "；".join(azure_hints)

    if msg:
        return msg
    return exc.__class__.__name__


def log_database_connect_failure(
    *,
    db_type: str,
    host: str,
    port: int,
    user: str = "",
    database: str = "",
    db_name: str = "",
    detail: str,
    action: str = "connect",
) -> None:
    """记录数据库连接失败详情到后台日志"""
    logger.error(
        "Database connection failed [%s]: db_name=%s db_type=%s target=%s:%s "
        "database=%s user=%s error=%s",
        action,
        db_name or "-",
        db_type,
        host,
        port,
        database or "-",
        user or "-",
        detail,
    )
