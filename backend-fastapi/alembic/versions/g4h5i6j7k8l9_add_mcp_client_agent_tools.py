"""add mcp client fields and agent mcp tools

Revision ID: g4h5i6j7k8l9
Revises: f3a4b5c6d7e8
Create Date: 2026-08-14 15:50:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from nanoid import generate

from app.db_dialect import server_default_bool, sql_bool_literal, sql_now_expr

revision: str = "g4h5i6j7k8l9"
down_revision: Union[str, None] = "f3a4b5c6d7e8"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

SYSTEM_CONFIG_MENU_ID = "iGGhzrgeACiioTy0PF-CU"


def _resolve_menu_id(bind):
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
        (
            "MCP管理-外部服务测试",
            "api:ai:mcp-admin:servers:test",
            "/api/ai/mcp-admin/servers/{server_id}/test",
            1,
        ),
        (
            "MCP管理-外部服务工具",
            "api:ai:mcp-admin:servers:tools",
            "/api/ai/mcp-admin/servers/{server_id}/tools",
            0,
        ),
        (
            "智能体-工具预览",
            "api:ai:agent:tools:preview",
            "/api/ai/agent/{agent_id}/tools/preview",
            0,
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
    op.add_column(
        "ai_mcp_server",
        sa.Column(
            "enabled_tool_names",
            sa.JSON(),
            nullable=True,
            comment="NULL=全部, []=无, [...]=白名单",
        ),
    )
    op.add_column(
        "ai_mcp_server",
        sa.Column(
            "allow_write",
            sa.Boolean(),
            server_default=server_default_bool(False),
            nullable=True,
            comment="是否允许远端 write 类工具",
        ),
    )
    op.add_column(
        "ai_mcp_server",
        sa.Column("last_test_at", sa.DateTime(), nullable=True, comment="最近测试时间"),
    )
    op.add_column(
        "ai_mcp_server",
        sa.Column("last_test_ok", sa.Boolean(), nullable=True, comment="最近测试是否成功"),
    )
    op.add_column(
        "ai_mcp_server",
        sa.Column(
            "last_test_message",
            sa.String(length=500),
            server_default="",
            nullable=True,
            comment="最近测试消息",
        ),
    )
    op.add_column(
        "ai_mcp_server",
        sa.Column(
            "tool_count",
            sa.Integer(),
            server_default="0",
            nullable=True,
            comment="最近一次 test 拉到的工具数",
        ),
    )

    op.add_column(
        "ai_mcp_call_log",
        sa.Column(
            "source",
            sa.String(length=20),
            server_default="platform",
            nullable=True,
            comment="platform/remote/agent",
        ),
    )
    op.add_column(
        "ai_mcp_call_log",
        sa.Column(
            "server_code",
            sa.String(length=100),
            server_default="",
            nullable=True,
            comment="远端 MCP 编码",
        ),
    )
    op.add_column(
        "ai_mcp_call_log",
        sa.Column("agent_id", sa.String(length=21), nullable=True, comment="智能体ID"),
    )
    op.create_index("ix_ai_mcp_call_log_agent_id", "ai_mcp_call_log", ["agent_id"])

    op.add_column(
        "ai_agent",
        sa.Column(
            "mcp_server_ids",
            sa.JSON(),
            nullable=True,
            comment="绑定的外部 MCP 服务 ID 列表",
        ),
    )
    op.add_column(
        "ai_agent",
        sa.Column(
            "tool_config",
            sa.JSON(),
            nullable=True,
            comment="工具配置 enable_platform_tools/platform_tool_names/platform_allow_write",
        ),
    )

    _seed_permissions()


def downgrade() -> None:
    op.drop_column("ai_agent", "tool_config")
    op.drop_column("ai_agent", "mcp_server_ids")
    op.drop_index("ix_ai_mcp_call_log_agent_id", table_name="ai_mcp_call_log")
    op.drop_column("ai_mcp_call_log", "agent_id")
    op.drop_column("ai_mcp_call_log", "server_code")
    op.drop_column("ai_mcp_call_log", "source")
    op.drop_column("ai_mcp_server", "tool_count")
    op.drop_column("ai_mcp_server", "last_test_message")
    op.drop_column("ai_mcp_server", "last_test_ok")
    op.drop_column("ai_mcp_server", "last_test_at")
    op.drop_column("ai_mcp_server", "allow_write")
    op.drop_column("ai_mcp_server", "enabled_tool_names")
