import { toRaw } from 'vue';
import { v4 as uuidv4 } from 'uuid';

import type {
  FormViewFormConfig,
  FormViewItem,
  FormViewTabsConfig,
  FormViewsConfig,
} from './types';
import {
  createDefaultFormViewConfig,
  normalizeViewTabsConfig,
} from './types';

/** 深拷贝视图配置（兼容 Vue Proxy，避免 structuredClone 失败） */
export function cloneJsonData<T>(data: T): T {
  const raw = toRaw(data);
  try {
    return JSON.parse(JSON.stringify(raw)) as T;
  } catch {
    if (raw && typeof raw === 'object') {
      return { ...(raw as Record<string, unknown>) } as T;
    }
    return raw;
  }
}

export function formViewMenuPath(formCode: string, viewId: string): string {
  return `/form-render/${formCode}/v/${viewId}`;
}

/**
 * 构建带应用前缀的视图路径（切 Tab 用）。
 * 保留 /app/{code} 或 /app-dev/{code} 前缀。
 */
export function buildFormViewRuntimePath(
  formCode: string,
  viewId: string,
  currentPath: string,
): string {
  const match = currentPath.match(/^\/app\/([^/]+)/);
  const devMatch = currentPath.match(/^\/app-dev\/([^/]+)/);
  if (match?.[1]) {
    return `/app/${match[1]}/form-render/${formCode}/v/${viewId}`;
  }
  if (devMatch?.[1]) {
    return `/app-dev/${devMatch[1]}/form-render/${formCode}/v/${viewId}`;
  }
  return formViewMenuPath(formCode, viewId);
}

export interface ResolvedViewTabItem {
  id: string;
  name: string;
}

/** 按配置顺序解析有效 Tab（过滤已删除的 viewId，去重保序） */
export function resolveViewTabItems(
  viewsConfig: FormViewsConfig,
  viewTabs?: FormViewTabsConfig | Record<string, any> | null,
  options?: { ensureViewId?: string },
): ResolvedViewTabItem[] {
  const tabs = normalizeViewTabsConfig(viewTabs);
  if (!tabs.enabled || tabs.viewIds.length === 0) {
    return [];
  }
  const byId = new Map(viewsConfig.views.map((view) => [view.id, view]));
  const seen = new Set<string>();
  const items: ResolvedViewTabItem[] = [];
  for (const id of tabs.viewIds) {
    if (seen.has(id)) continue;
    const view = byId.get(id);
    if (!view) continue;
    seen.add(id);
    items.push({
      id: view.id,
      name: view.name || view.publish?.menu_name || view.id,
    });
  }
  // 当前页不在配置里时补上，避免 Tab 高亮丢失
  const ensureId = options?.ensureViewId;
  if (ensureId && !seen.has(ensureId)) {
    const view = byId.get(ensureId);
    if (view) {
      items.unshift({
        id: view.id,
        name: view.name || view.publish?.menu_name || view.id,
      });
    }
  }
  return items;
}

/**
 * 解析当前页应展示的 viewTabs：
 * 仅当「当前视图本身是 list 且开启了 viewTabs」时返回；
 * 不从其他 list 借用（避免看板/其他列表菜单页误显示 Tab）。
 */
export function resolveRuntimeViewTabs(
  viewsConfig: FormViewsConfig,
  currentViewId: string,
  currentView?: FormViewItem | null,
): { tabs: FormViewTabsConfig; sourceViewId: string } | null {
  const view =
    currentView ||
    viewsConfig.views.find((item) => item.id === currentViewId) ||
    null;
  if (view?.type !== 'list') {
    return null;
  }
  const own = normalizeViewTabsConfig(view.config?.viewTabs);
  if (own.enabled && own.viewIds.length > 0) {
    return { tabs: own, sourceViewId: view.id };
  }
  return null;
}

export const DEFAULT_LIST_VIEW_ID_KEY = '_defaultListViewId';

/** 旧版单列表发布迁移时的稳定默认 list View ID */
export const LEGACY_DEFAULT_LIST_VIEW_ID = '__legacy_default_list_view__';

export function createDefaultListView(
  listConfig: Record<string, any> = {},
  name = '默认列表',
  viewId?: string,
): FormViewItem {
  const { [DEFAULT_LIST_VIEW_ID_KEY]: _ignored, ...listPayload } = listConfig;
  return {
    id: viewId || listConfig[DEFAULT_LIST_VIEW_ID_KEY] || LEGACY_DEFAULT_LIST_VIEW_ID,
    name,
    type: 'list',
    sort: 0,
    config: cloneJsonData(listPayload),
    publish: { enabled: true },
  };
}

export function createDefaultFormView(name = '表单填写'): FormViewItem {
  return {
    id: uuidv4(),
    name,
    type: 'form',
    sort: 1,
    config: createDefaultFormViewConfig(),
    publish: { enabled: true },
  };
}

/**
 * 按类型生成不冲突的默认视图名称。
 * 同类型第 1 个用基础名；第 n 个（n>=2）用 `基础名${n}`。
 * 若目标名已被占用（改名/删除导致空洞），则顺延找下一个可用序号。
 */
export function nextDefaultViewName(
  baseName: string,
  type: FormViewItem['type'],
  views: FormViewItem[],
): string {
  const occupied = new Set(
    views.map((view) => view.name).filter((name) => typeof name === 'string'),
  );
  let n = views.filter((view) => view.type === type).length + 1;
  while (true) {
    const candidate = n <= 1 ? baseName : `${baseName}${n}`;
    if (!occupied.has(candidate)) {
      return candidate;
    }
    n += 1;
  }
}

function mergePublishConfig(
  viewsPublish?: Record<string, any>,
  listPublish?: Record<string, any>,
): Record<string, any> {
  const fromViews =
    viewsPublish && typeof viewsPublish === 'object' ? viewsPublish : {};
  const fromList = listPublish && typeof listPublish === 'object' ? listPublish : {};
  const viewsPublished = Array.isArray(fromViews.published_views)
    ? fromViews.published_views
    : [];
  const listPublished = Array.isArray(fromList.published_views)
    ? fromList.published_views
    : [];

  // 优先使用非空的 published_views；旧版单菜单发布只有 list_config.publish_config
  const published_views =
    viewsPublished.length > 0
      ? viewsPublished
      : listPublished.length > 0
        ? listPublished
        : [];

  return {
    ...fromList,
    ...fromViews,
    published_views,
  };
}

/** 修复重复 view.id（保留首次出现，后续重复项重新生成 uuid） */
export function ensureUniqueViewIds(views: FormViewItem[]): FormViewItem[] {
  const seen = new Set<string>();
  return views.map((view) => {
    const id = typeof view.id === 'string' ? view.id.trim() : '';
    if (id && !seen.has(id)) {
      seen.add(id);
      return view.id === id ? view : { ...view, id };
    }
    const nextId = uuidv4();
    seen.add(nextId);
    return { ...view, id: nextId };
  });
}

export function normalizeViewsConfig(
  viewsConfig?: FormViewsConfig | Record<string, any> | null,
  listConfig?: Record<string, any> | null,
): FormViewsConfig {
  const raw = viewsConfig && typeof viewsConfig === 'object' ? viewsConfig : {};
  const legacyList = listConfig && typeof listConfig === 'object' ? listConfig : {};
  const views = Array.isArray(raw.views) ? raw.views : [];
  const publish_config = mergePublishConfig(raw.publish_config, legacyList.publish_config);

  if (views.length > 0) {
    const uniqueViews = ensureUniqueViewIds(views as FormViewItem[]);
    const defaultExists = uniqueViews.some((view) => view.id === raw.defaultViewId);
    return {
      defaultViewId: defaultExists
        ? raw.defaultViewId
        : uniqueViews[0]?.id,
      views: uniqueViews,
      publish_config,
    };
  }

  const defaultView = createDefaultListView(legacyList);
  return {
    defaultViewId: defaultView.id,
    views: [defaultView],
    publish_config,
  };
}

export function findViewById(
  viewsConfig: FormViewsConfig,
  viewId: string,
): FormViewItem | undefined {
  return viewsConfig.views.find((view) => view.id === viewId);
}

/** 解析应作为 list_config 兼容镜像的 list View（优先 defaultViewId） */
export function resolvePrimaryListView(
  viewsConfig: FormViewsConfig,
): FormViewItem | undefined {
  const listViews = viewsConfig.views.filter((view) => view.type === 'list');
  if (listViews.length === 0) {
    return undefined;
  }
  if (viewsConfig.defaultViewId) {
    const preferred = listViews.find(
      (view) => view.id === viewsConfig.defaultViewId,
    );
    if (preferred) {
      return preferred;
    }
  }
  return listViews[0];
}

export function getFirstListViewConfig(
  viewsConfig: FormViewsConfig,
): Record<string, any> {
  return resolvePrimaryListView(viewsConfig)?.config || {};
}

/** 获取所有 list 类型视图（按 sort 排序） */
export function getListViews(viewsConfig: FormViewsConfig): FormViewItem[] {
  return viewsConfig.views
    .filter((view) => view.type === 'list')
    .sort((a, b) => a.sort - b.sort);
}

/** 解析表单选择器应使用的 list 视图配置 */
export function resolveFormSelectorListView(
  viewsConfig?: FormViewsConfig | Record<string, any> | null,
  listConfig?: Record<string, any> | null,
  viewId?: string,
): { view: FormViewItem | undefined; viewConfig: Record<string, any> } {
  const normalized = normalizeViewsConfig(viewsConfig, listConfig);
  const listViews = getListViews(normalized);

  if (viewId) {
    const matched = listViews.find((view) => view.id === viewId);
    if (matched) {
      return { view: matched, viewConfig: matched.config || {} };
    }
  }

  if (normalized.defaultViewId) {
    const defaultView = listViews.find(
      (view) => view.id === normalized.defaultViewId,
    );
    if (defaultView) {
      return { view: defaultView, viewConfig: defaultView.config || {} };
    }
  }

  const legacyId = listConfig?.[DEFAULT_LIST_VIEW_ID_KEY];
  if (legacyId) {
    const legacyView = listViews.find((view) => view.id === legacyId);
    if (legacyView) {
      return { view: legacyView, viewConfig: legacyView.config || {} };
    }
  }

  const first = listViews[0];
  if (first) {
    return { view: first, viewConfig: first.config || {} };
  }

  const legacyList =
    listConfig && typeof listConfig === 'object' ? listConfig : {};
  const { [DEFAULT_LIST_VIEW_ID_KEY]: _ignored, ...legacyPayload } =
    legacyList;
  return { view: undefined, viewConfig: legacyPayload };
}

/** 解析表单选择器默认 list 视图 ID */
export function resolveDefaultFormSelectorViewId(
  viewsConfig?: FormViewsConfig | Record<string, any> | null,
  listConfig?: Record<string, any> | null,
): string | undefined {
  return resolveFormSelectorListView(viewsConfig, listConfig).view?.id;
}

const FORM_SELECTOR_LIST_VIEW_TYPE_KEYS: Record<string, string> = {
  table: 'form-design.attribute.listViewTypeTable',
  card: 'form-design.attribute.listViewTypeCard',
  split: 'form-design.attribute.listViewTypeSplit',
};

/** 表单选择器属性面板：list 视图下拉展示文案 */
export function formatFormSelectorListViewOptionLabel(
  view: FormViewItem,
  translate: (key: string) => string,
): string {
  const config = view.config || {};
  const typeLabel = config.tree?.enabled
    ? translate('form-design.attribute.listViewTypeTree')
    : translate(
        FORM_SELECTOR_LIST_VIEW_TYPE_KEYS[config.listType || 'table'] ||
          FORM_SELECTOR_LIST_VIEW_TYPE_KEYS.table,
      );
  return `${view.name}（${typeLabel}）`;
}

export function syncListConfigFromViews(
  viewsConfig: FormViewsConfig,
  listConfig?: Record<string, any>,
): Record<string, any> {
  const base = listConfig ? cloneJsonData(listConfig) : {};
  const listView = resolvePrimaryListView(viewsConfig);
  const listConfigFromView = listView?.config || {};
  return {
    ...listConfigFromView,
    [DEFAULT_LIST_VIEW_ID_KEY]: listView?.id,
    publish_config:
      viewsConfig.publish_config ||
      base.publish_config ||
      listConfigFromView.publish_config,
  };
}

export function isFormViewConfig(config: Record<string, any>): config is FormViewFormConfig {
  return (
    config &&
    (config.submitPolicy === 'unlimited' ||
      config.submitPolicy === 'once_per_user' ||
      config.submitPolicy === 'once_per_browser')
  );
}

export function ensureDefaultListView(viewsConfig: FormViewsConfig): FormViewsConfig {
  const hasList = viewsConfig.views.some((view) => view.type === 'list');
  if (hasList) {
    return viewsConfig;
  }
  const listView = createDefaultListView();
  return {
    ...viewsConfig,
    defaultViewId: viewsConfig.defaultViewId || listView.id,
    views: [listView, ...viewsConfig.views],
  };
}

/** 多 View 之前已发布、无 published_views 记录时的默认 list View */
export function resolveLegacyDefaultPublishedViewId(
  viewsConfig?: FormViewsConfig | null,
  listConfig?: Record<string, any> | null,
): string | undefined {
  const normalized = normalizeViewsConfig(viewsConfig, listConfig);
  return (
    normalized.defaultViewId ||
    normalized.views.find((view) => view.type === 'list')?.id ||
    normalized.views[0]?.id
  );
}

export function getPublishedViewIds(
  viewsConfig?: FormViewsConfig | null,
  listConfig?: Record<string, any> | null,
  formStatus?: string,
): string[] {
  const normalized = normalizeViewsConfig(viewsConfig, listConfig);
  const source = normalized.publish_config?.published_views;
  const ids = new Set<string>();
  if (Array.isArray(source)) {
    for (const item of source) {
      if (item?.view_id) ids.add(item.view_id);
    }
  }
  if (ids.size > 0) {
    return [...ids];
  }

  // 旧版单菜单发布：status=published 但无 published_views
  if (formStatus === 'published') {
    const legacyViewId = resolveLegacyDefaultPublishedViewId(
      normalized,
      listConfig,
    );
    if (legacyViewId) {
      return [legacyViewId];
    }
  }
  return [];
}

export function isViewPublished(
  viewsConfig: FormViewsConfig | undefined | null,
  viewId: string,
  listConfig?: Record<string, any> | null,
  formStatus?: string,
): boolean {
  return getPublishedViewIds(viewsConfig, listConfig, formStatus).includes(viewId);
}

export function getPublishedViewRecords(
  viewsConfig?: FormViewsConfig | null,
  listConfig?: Record<string, any> | null,
  formStatus?: string,
): Array<{ view_id: string; menu_path?: string; view_type?: string }> {
  const normalized = normalizeViewsConfig(viewsConfig, listConfig);
  const published = normalized.publish_config?.published_views;
  if (Array.isArray(published) && published.length > 0) {
    return published;
  }
  if (formStatus === 'published') {
    const legacyViewId = resolveLegacyDefaultPublishedViewId(normalized, listConfig);
    const legacyView = legacyViewId
      ? normalized.views.find((view) => view.id === legacyViewId)
      : undefined;
    if (legacyViewId) {
      return [
        {
          view_id: legacyViewId,
          view_type: legacyView?.type || 'list',
        },
      ];
    }
  }
  return [];
}

/** 旧版 list_config.publish_config 中的菜单配置（无 published_views 时） */
export function getLegacyListPublishConfig(
  listConfig?: Record<string, any> | null,
): Record<string, any> {
  const publishConfig = listConfig?.publish_config;
  if (!publishConfig || typeof publishConfig !== 'object') {
    return {};
  }
  if (Array.isArray(publishConfig.published_views) && publishConfig.published_views.length > 0) {
    return {};
  }
  return publishConfig;
}
