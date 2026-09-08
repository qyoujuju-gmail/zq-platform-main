-- ============================================================================
-- seed_role_menu.sql  （幂等的「角色-菜单」初始化脚本）
--
-- 【为什么需要它】
--   菜单/角色数据由 db_init.json + restore_database_task 恢复；但 core_role_menu
--   是 SQLAlchemy 的 Table（关联表），不是可独立导入的 ORM 模型类，restore 任务
--   （model_map 只收集 Base.registry.mappers）【无法写入它】。
--   所以「角色-菜单分配」属于运行时状态，db_init.json 里没有。
--
-- 【什么时候跑】
--   新环境【先恢复 db_init.json】（把菜单/角色/用户种进去），再跑本脚本补齐角色-菜单。
--   可直接 psql 执行：  docker exec -i zq-platform-postgres psql -U postgres -d zq_platform < docker/db-init/seed_role_menu.sql
--
-- 【匹配方式】role.code + menu.path —— 两者都是稳定业务标识，不依赖运行时自增 id
-- 【幂等性】  ON CONFLICT DO NOTHING，可重复执行
-- 【安全性】  若某角色/菜单不存在，JOIN 自然跳过；只处理 is_deleted=false
-- 【注意】    '/moniter/redis' 是菜单表历史遗留拼写，需按原样匹配
-- ============================================================================

BEGIN;

INSERT INTO core_role_menu (role_id, menu_id)
SELECT r.id, m.id
FROM (
    VALUES
        ('admin', '/ai-platform/workflow'),
        ('admin', '/application'),
        ('admin', '/chat'),
        ('admin', '/core'),
        ('admin', '/core/ui-config'),
        ('admin', '/data-center'),
        ('admin', '/database'),
        ('admin', '/database/rdbms'),
        ('admin', '/database/redis'),
        ('admin', '/datasource'),
        ('admin', '/form-manager'),
        ('admin', '/log'),
        ('admin', '/log/login-log'),
        ('admin', '/log/operation-log'),
        ('admin', '/logic-engine'),
        ('admin', '/logic-engine/workflow-runs'),
        ('admin', '/message'),
        ('admin', '/message/announcement'),
        ('admin', '/message/announcement-list'),
        ('admin', '/message/list'),
        ('admin', '/moniter/redis'),
        ('admin', '/monitor'),
        ('admin', '/monitor/database'),
        ('admin', '/monitor/server'),
        ('admin', '/online-development'),
        ('admin', '/online-development/db-connection'),
        ('admin', '/online/page'),
        ('admin', '/page-render/erp_dashboard'),
        ('admin', '/page-render/main_home'),
        ('admin', '/system-config'),
        ('admin', '/system/dept'),
        ('admin', '/system/menu'),
        ('admin', '/system/new-permission'),
        ('admin', '/system/post'),
        ('admin', '/system/role'),
        ('admin', '/system/user'),
        ('admin', '/tool'),
        ('admin', '/tool/dict'),
        ('admin', '/tool/file'),
        ('admin', '/tool/region'),
        ('admin', '/tool/schedule'),
        ('admin', '/user-center'),
        ('admin', '/user-center/'),
        ('admin', '/user-center/org-node'),
        ('employee', '/online-development')
) AS mapping(role_code, path)
JOIN core_role r ON r.code = mapping.role_code
JOIN core_menu m ON m.path = mapping.path
WHERE m.is_deleted = false
ON CONFLICT (role_id, menu_id) DO NOTHING;

COMMIT;
