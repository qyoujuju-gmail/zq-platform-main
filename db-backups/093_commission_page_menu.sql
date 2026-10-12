-- =============================================================================
-- §093  修 404：给 commission_page 补菜单行（页面本身没缺东西）
--
-- 现象：看板/未委托明细点「预生成委托」→ 后端提示「已预生成 7 张委托单」
--       → 跳转 /page-render/commission_page?filter_method_group=RT&... 报 404
--
-- 定位（逐层查过，缺的就是菜单这一层）：
--   ① public.page_meta(code=commission_page)  ✅ 存在、status=published、
--      is_deleted=false、application_id 与兄弟页一致
--   ② 页面部件            ✅ 4 个：flt-method / flt-weld-type / btn-ops / tbl-comm
--   ③ 谁在引它            ✅ uncommissioned_items_page 与 weld_inspection_dashboard
--      的按钮 thenNavigate 都指向 /page-render/commission_page
--   ④ public.core_menu    ❌ 【没有 path=/page-render/commission_page 的菜单行】
--
-- 为什么菜单缺了就 404：
--   /page-render/<code> 这条路由【不是前端写死的】，而是由 core_menu 生成的
--   （component = online-dev/page-render/index，path = /page-render/<code>）。
--   对比：兄弟页「未委托抽口明细」有菜单行 e84c5c5d8ff846bf96567 → 能正常打开。
--   page-render/index.vue 只是从路径里取 code，路由不存在就轮不到它执行。
--
-- 已核：core_role_menu 存在，但库里【没有任何菜单做过角色绑定】（兄弟菜单也是 0 行），
--       所以本步只需补 core_menu，不需要补授权。
-- 已核：Redis 无菜单缓存键（--scan 为空），补完重新登录/刷新即可见，无需清缓存。
--
-- 取值说明：
--   name = '检测委托单抽检' —— 【必须与已有菜单唯一】：'检测委托单' 已被
--     /form-render/inspection_commission 那条表单菜单占用（同名会撞路由名）；
--     库里查过没有重名。显示文案随 name（兄弟菜单也没写 title）。
--   parent_id / application_id 照抄兄弟行「未委托抽口明细」，挂在「工艺焊接管理」下。
--   没有用 hideInMenu=true：隐藏菜单是否仍会注册路由在本库【无先例、未验证】，
--     不拿它冒险；先让它可见、保证能进，要收起可以在「菜单管理」里自己关。
--
-- 备份：weld_manager.bak_core_menu_093（改前所有 /page-render/* 菜单行）
-- 回滚：DELETE FROM public.core_menu WHERE id = 'mn_commission_pg_093';
-- =============================================================================
\set ON_ERROR_STOP on

BEGIN;

-- ---------- 1. 备份 ----------
CREATE TABLE IF NOT EXISTS weld_manager.bak_core_menu_093 AS
SELECT * FROM public.core_menu WHERE path LIKE '/page-render/%';

-- ---------- 2. 前置断言 ----------
DO $chk$
DECLARE n int;
BEGIN
  SELECT count(*) INTO n FROM public.core_menu
  WHERE path = '/page-render/commission_page' AND is_deleted = false;
  IF n > 0 THEN RAISE EXCEPTION '§093 /page-render/commission_page 已有菜单行，先看库'; END IF;

  SELECT count(*) INTO n FROM public.core_menu
  WHERE name = '检测委托单抽检' AND is_deleted = false;
  IF n > 0 THEN RAISE EXCEPTION '§093 路由名「检测委托单抽检」已被占用，换一个'; END IF;

  SELECT count(*) INTO n FROM public.page_meta
  WHERE code = 'commission_page' AND status = 'published' AND is_deleted = false;
  IF n <> 1 THEN RAISE EXCEPTION '§093 commission_page 页面本身不是 published，先处理页面再补菜单'; END IF;

  RAISE NOTICE '§093 前置检查通过：无既有菜单、路由名可用、页面已发布';
END
$chk$;

-- ---------- 3. 补菜单行 ----------
INSERT INTO public.core_menu (
  "id", "name", "path", "type", "component", "parent_id", "application_id",
  "order", "sort", "is_deleted", "hideInMenu", "hideChildrenInMenu", "hideInBreadcrumb",
  "hideInTab", "affixTab", "keepAlive", "fullPathKey", "openInNewWindow", "noBasicLayout",
  "is_system", "query", "sys_create_datetime", "sys_update_datetime"
) VALUES (
  'mn_commission_pg_093', '检测委托单抽检', '/page-render/commission_page',
  'online_page', 'online-dev/page-render/index', 'puIrhRJa6oeWfcBKwxMYe', 'EBajY5BkFSbO4bmNMgEIm',
  3, 0, false, false, false, false,
  false, false, false, true, false, false,
  false, '{"pageCode":"commission_page"}',
  now(), now()
);

COMMIT;

-- ---------- 4. 核验 ----------
\echo '===== 新菜单行（与兄弟页同目录同应用）====='
SELECT id, name, path, type, component, parent_id, application_id, "order", "hideInMenu", is_deleted
FROM public.core_menu WHERE id = 'mn_commission_pg_093';

\echo '===== /page-render/* 菜单全清单（commission_page 应在内，且 name 无重复）====='
SELECT id, name, path, "order" FROM public.core_menu
WHERE path LIKE '/page-render/%' AND is_deleted = false ORDER BY path;

\echo '===== 校验：菜单指向的页面都存在且已发布（应 0 行问题）====='
SELECT m.path, m.name AS 菜单, p.code AS 页面, COALESCE(p.status,'【页面不存在】') AS 状态
FROM public.core_menu m
LEFT JOIN public.page_meta p
  ON p.code = split_part(m.path, '/', 3) AND p.is_deleted = false
WHERE m.path LIKE '/page-render/%' AND m.is_deleted = false
  AND (p.code IS NULL OR p.status <> 'published');

\echo '===== 校验：菜单 name 是否产生新重名（应 0 行）====='
SELECT name, count(*) FROM public.core_menu WHERE is_deleted = false
GROUP BY 1 HAVING count(*) > 1;
