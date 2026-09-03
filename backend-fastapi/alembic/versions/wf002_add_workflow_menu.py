"""add approval workflow menu

Revision ID: wf002
Revises: wf001
Create Date: 2026-09-02 10:00:00.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers
revision = "wf002"
down_revision = "wf001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """添加审批工作流菜单到数据库"""

    # 获取菜单表的最大排序值
    conn = op.get_bind()
    result = conn.execute(sa.text("SELECT COALESCE(MAX(\"order\"), 0) FROM sys_menu"))
    max_order = result.scalar()

    # 插入审批工作流菜单（主应用）
    op.execute(f"""
        INSERT INTO sys_menu (
            id, application_id, is_system, parent_id, name, title, auth_code,
            path, type, component, redirect, active_path, query, no_basic_layout,
            icon, active_icon, "order", hide_in_menu, hide_children_in_menu,
            hide_in_breadcrumb, hide_in_tab, affix_tab, affix_tab_order,
            keep_alive, max_num_of_open_tab, full_path_key, link, iframe_src,
            open_in_new_window, badge, badge_type, badge_variants, sort,
            is_deleted, sys_create_datetime, sys_update_datetime,
            sys_creator_id, sys_modifier_id, sys_dept_id
        ) VALUES (
            'wf_menu_main', NULL, true, NULL, 'ApprovalWorkflow', '审批工作流', NULL,
            '/workflow/todo', 'menu', '/workflow/todo/index', NULL, NULL, NULL, false,
            'lucide:clipboard-list', NULL, {max_order + 1}, false, false,
            false, false, false, NULL,
            false, NULL, true, NULL, NULL,
            false, NULL, NULL, NULL, 0, false, NOW(), NOW(),
            NULL, NULL, NULL
        )
    """)

    # 插入流程设计器菜单（隐藏）
    op.execute(f"""
        INSERT INTO sys_menu (
            id, application_id, is_system, parent_id, name, title, auth_code,
            path, type, component, redirect, active_path, query, no_basic_layout,
            icon, active_icon, "order", hide_in_menu, hide_children_in_menu,
            hide_in_breadcrumb, hide_in_tab, affix_tab, affix_tab_order,
            keep_alive, max_num_of_open_tab, full_path_key, link, iframe_src,
            open_in_new_window, badge, badge_type, badge_variants, sort,
            is_deleted, sys_create_datetime, sys_update_datetime,
            sys_creator_id, sys_modifier_id, sys_dept_id
        ) VALUES (
            'wf_menu_designer', NULL, true, NULL, 'WorkflowDesigner', '流程设计器', NULL,
            '/workflow/designer/:id', 'menu', '/workflow/designer/index', NULL, NULL, NULL, true,
            'lucide:settings', NULL, {max_order + 2}, true, false,
            false, false, false, NULL,
            false, NULL, true, NULL, NULL,
            false, NULL, NULL, NULL, 0, false, NOW(), NOW(),
            NULL, NULL, NULL
        )
    """)


def downgrade() -> None:
    """删除审批工作流菜单"""
    op.execute("DELETE FROM sys_menu WHERE id IN ('wf_menu_main', 'wf_menu_designer')")
