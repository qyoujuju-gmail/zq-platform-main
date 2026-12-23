"""add ai mcp tables and api permissions

Revision ID: e2f3a4b5c6d7
Revises: d1e2f3a4b5c6
Create Date: 2026-08-14 09:50:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from nanoid import generate

from app.db_dialect import server_default_bool, server_default_now, sql_bool_literal, sql_now_expr

revision: str = "e2f3a4b5c6d7"
down_revision: Union[str, None] = "d1e2f3a4b5c6"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

SYSTEM_CONFIG_MENU_ID = "iGGhzrgeACiioTy0PF-CU"

_BASE_COLS = [
    sa.Column("id", sa.String(length=21), nullable=False, comment="主键ID(NanoId)"),
    sa.Column("sort", sa.Integer(), nullable=True, comment="排序"),
    sa.Column(
        "is_deleted",
        sa.Boolean(),
        server_default=server_default_bool(False),
        nullable=True,
        comment="是否删除",
    ),
    sa.Column(
        "sys_create_datetime",
        sa.DateTime(),
        server_default=server_default_now(),
        nullable=True,
        comment="创建时间",
    ),
    sa.Column(
        "sys_update_datetime",
        sa.DateTime(),
        server_default=server_default_now(),
        nullable=True,
        comment="更新时间",
    ),
    sa.Column("sys_creator_id", sa.String(length=21), nullable=True, comment="创建人ID"),
    sa.Column("sys_modifier_id", sa.String(length=21), nullable=True, comment="修改人ID"),
    sa.Column("sys_dept_id", sa.String(length=21), nullable=True, comment="部门ID"),
]


def _create_indexes(table: str, extra: list[str] | None = None) -> None:
    op.create_index(f"ix_{table}_is_deleted", table, ["is_deleted"])
    op.create_index(f"ix_{table}_sys_create_datetime", table, ["sys_create_datetime"])
    op.create_index(f"ix_{table}_sys_creator_id", table, ["sys_creator_id"])
    op.create_index(f"ix_{table}_sys_dept_id", table, ["sys_dept_id"])
    for col in extra or []:
        op.create_index(f"ix_{table}_{col}", table, [col])


def _drop_indexes(table: str, extra: list[str] | None = None) -> None:
    for col in extra or []:
        op.drop_index(f"ix_{table}_{col}", table_name=table)
    op.drop_index(f"ix_{table}_sys_dept_id", table_name=table)
    op.drop_index(f"ix_{table}_sys_creator_id", table_name=table)
    op.drop_index(f"ix_{table}_sys_create_datetime", table_name=table)
    op.drop_index(f"ix_{table}_is_deleted", table_name=table)


def _resolve_menu_id(bind) -> str | None:
    false_lit = sql_bool_literal(False)
    row = bind.execute(
        sa.text(
            f"SELECT id FROM core_menu WHERE id = :id AND is_deleted = {false_lit}"
        ),
        {"id": SYSTEM_CONFIG_MENU_ID},
    ).fetchone()
    if row:
        return row[0]
    row = bind.execute(
        sa.text(
            f"""
            SELECT id FROM core_menu
            WHERE is_deleted = {false_lit}
              AND (
                path LIKE :p1
                OR component LIKE :p2
                OR name = :name
              )
            ORDER BY is_system DESC
            """
        ),
        {
            "p1": "%system-config%",
            "p2": "%system-config%",
            "name": "SystemConfigManager",
        },
    ).fetchone()
    return row[0] if row else None


def _seed_permissions() -> None:
    bind = op.get_bind()
    menu_id = _resolve_menu_id(bind)
    if not menu_id:
        return
    false_lit = sql_bool_literal(False)
    true_lit = sql_bool_literal(True)
    now_expr = sql_now_expr()
    permissions = [
        ("MCP管理-配置", "api:ai:mcp-admin:settings", "/api/ai/mcp-admin/settings", 5),
        ("MCP管理-工具目录", "api:ai:mcp-admin:tools", "/api/ai/mcp-admin/tools", 0),
        ("MCP管理-调用日志", "api:ai:mcp-admin:logs", "/api/ai/mcp-admin/logs", 0),
        ("MCP管理-外部服务", "api:ai:mcp-admin:servers", "/api/ai/mcp-admin/servers", 5),
        (
            "MCP管理-外部服务详情",
            "api:ai:mcp-admin:servers:id",
            "/api/ai/mcp-admin/servers/{server_id}",
            5,
        ),
    ]
    for name, code, path, method in permissions:
        exists = bind.execute(
            sa.text(
                f"""
                SELECT id FROM core_permission
                WHERE is_deleted = {false_lit}
                  AND (
                    (menu_id = :menu_id AND code = :code)
                    OR (api_path = :path AND http_method = :method AND permission_type = 1)
                  )
                """
            ),
            {"menu_id": menu_id, "code": code, "path": path, "method": method},
        ).fetchone()
        if exists:
            continue
        bind.execute(
            sa.text(
                f"""
                INSERT INTO core_permission
                (id, sort, is_deleted, sys_create_datetime, sys_update_datetime,
                 menu_id, name, code, permission_type, api_path, http_method,
                 description, is_active)
                VALUES
                (:id, 0, {false_lit}, {now_expr}, {now_expr},
                 :menu_id, :name, :code, 1, :path, :method,
                 :description, {true_lit})
                """
            ),
            {
                "id": generate(size=21),
                "menu_id": menu_id,
                "name": name,
                "code": code,
                "path": path,
                "method": method,
                "description": name,
            },
        )


def upgrade() -> None:
    op.create_table(
        "ai_mcp_endpoint",
        sa.Column("enabled", sa.Boolean(), server_default=server_default_bool(False), comment="是否对外提供 MCP Server"),
        sa.Column("allow_write", sa.Boolean(), server_default=server_default_bool(False), comment="是否允许写工具"),
        sa.Column("enabled_tool_names", sa.JSON(), nullable=True, comment="启用的工具名列表，空表示全部一期工具"),
        sa.Column("rate_limit_per_minute", sa.Integer(), server_default="60", comment="每用户每分钟调用上限"),
        *_BASE_COLS,
        sa.PrimaryKeyConstraint("id"),
    )
    _create_indexes("ai_mcp_endpoint")

    op.create_table(
        "ai_mcp_call_log",
        sa.Column("user_id", sa.String(length=21), nullable=True, comment="调用用户ID"),
        sa.Column("tool_name", sa.String(length=100), nullable=False, comment="工具名"),
        sa.Column("risk", sa.String(length=20), server_default="read", comment="read/write"),
        sa.Column("ok", sa.Boolean(), server_default=server_default_bool(True), comment="是否成功"),
        sa.Column("latency_ms", sa.Integer(), server_default="0", comment="耗时毫秒"),
        sa.Column("error_code", sa.String(length=100), server_default="", comment="错误码"),
        sa.Column("argument_summary", sa.JSON(), nullable=True, comment="脱敏参数摘要"),
        *_BASE_COLS,
        sa.PrimaryKeyConstraint("id"),
    )
    _create_indexes("ai_mcp_call_log", extra=["user_id", "tool_name"])

    op.create_table(
        "ai_mcp_server",
        sa.Column("name", sa.String(length=100), nullable=False, comment="显示名称"),
        sa.Column("code", sa.String(length=100), nullable=False, comment="唯一编码"),
        sa.Column("transport", sa.String(length=20), server_default="http", comment="传输: http"),
        sa.Column("endpoint_url", sa.String(length=500), server_default="", comment="MCP Server URL"),
        sa.Column("auth_type", sa.String(length=20), server_default="bearer", comment="none/bearer"),
        sa.Column("auth_config", sa.JSON(), nullable=True, comment="鉴权配置（密钥不回显）"),
        sa.Column("status", sa.String(length=20), server_default="disabled", comment="disabled/enabled"),
        sa.Column("description", sa.Text(), server_default="", comment="描述"),
        *_BASE_COLS,
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("code"),
    )
    _create_indexes("ai_mcp_server")

    _seed_permissions()


def downgrade() -> None:
    _drop_indexes("ai_mcp_server")
    op.drop_table("ai_mcp_server")
    _drop_indexes("ai_mcp_call_log", extra=["user_id", "tool_name"])
    op.drop_table("ai_mcp_call_log")
    _drop_indexes("ai_mcp_endpoint")
    op.drop_table("ai_mcp_endpoint")
