import type { AssistantPageContext } from '../api';

import { useRoute } from 'vue-router';

import { useAccessStore } from '@vben/stores';

import { useAppContextStore } from '#/store/app-context';

import { useFormRuntimeContext } from './useFormRuntimeContext';

function firstString(...values: unknown[]): string | undefined {
  for (const value of values) {
    if (typeof value === 'string' && value.trim()) {
      return value.trim();
    }
  }
  return undefined;
}

/**
 * 从路由解析在线表单运行态参数（兼容字面量菜单 path / 参数化路由 / query）。
 */
export function parseOnlineFormRoute(path: string, route: {
  params?: Record<string, unknown>;
  query?: Record<string, unknown>;
}): Partial<AssistantPageContext> {
  const params = route.params || {};
  const query = route.query || {};

  const viewMatch = path.match(/\/form-render\/([^/]+)\/v\/([^/]+)/);
  if (viewMatch) {
    // /v/:viewId 可能是 list/kanban/gantt 等，mode 交给运行时注册表判定
    return {
      page_type: 'online_form_runtime',
      form_code: viewMatch[1],
      view_id: viewMatch[2],
      formCode: viewMatch[1],
      viewId: viewMatch[2],
    };
  }

  const pageMatch = path.match(
    /\/form-render\/([^/]+)\/(add|edit|view)(?:\/([^/]+))?/,
  );
  if (pageMatch) {
    const mode = pageMatch[2] as 'add' | 'edit' | 'view';
    return {
      page_type: 'online_form_runtime',
      form_code: pageMatch[1],
      mode,
      record_id: pageMatch[3],
      formCode: pageMatch[1],
      recordId: pageMatch[3],
    };
  }

  const formCode = firstString(
    query.formCode,
    query.form_code,
    params.formCode,
    params.code,
  );
  const viewId = firstString(query.viewId, query.view_id, params.viewId);
  if (!formCode) return {};

  const pathMode = path.includes('/edit')
    ? 'edit'
    : path.includes('/view')
      ? 'view'
      : path.includes('/add')
        ? 'add'
        : viewId
          ? 'list'
          : undefined;

  return {
    page_type: 'online_form_runtime',
    form_code: formCode,
    view_id: viewId,
    mode: pathMode,
    record_id: firstString(params.id, query.id),
    formCode,
    viewId,
    recordId: firstString(params.id, query.id),
  };
}

/**
 * 从路由 + 菜单 + 应用上下文 + 表单运行时注册表收集页面上下文，随对话请求发送。
 */
export function useAssistantPageContext() {
  const route = useRoute();
  const accessStore = useAccessStore();
  const appContextStore = useAppContextStore();
  const { getContext } = useFormRuntimeContext();

  function collectPageContext(): AssistantPageContext {
    const path = route.path || '';
    const matchedMenu = accessStore.getMenuByPath?.(path);
    const menuName =
      (matchedMenu as any)?.name ||
      (matchedMenu as any)?.meta?.title ||
      '';
    const pageTitle =
      (route.meta?.title as string) ||
      menuName ||
      (typeof document !== 'undefined' ? document.title : '') ||
      '';

    const applicationId = appContextStore.currentApp?.id || undefined;
    const parsed = parseOnlineFormRoute(path, {
      params: route.params as Record<string, unknown>,
      query: route.query as Record<string, unknown>,
    });
    const runtime = getContext();
    // KeepAlive 离页后 runtime 可能残留：仅当当前路由仍是在线表单时才合并
    const pathLooksLikeOnlineForm =
      !!parsed.page_type ||
      /\/form-render\//.test(path) ||
      /\/form-layout\//.test(path);
    const runtimeUsable =
      !!runtime &&
      pathLooksLikeOnlineForm &&
      (!parsed.form_code ||
        !runtime.form_code ||
        parsed.form_code === runtime.form_code);

    const formCode =
      (runtimeUsable ? runtime?.form_code : undefined) ||
      parsed.form_code ||
      firstString(
        route.params?.formCode,
        route.params?.code,
        route.query?.formCode,
        route.query?.form_code,
      );

    const viewId =
      (runtimeUsable ? runtime?.view_id : undefined) || parsed.view_id;
    const mode =
      (runtimeUsable ? runtime?.mode : undefined) ?? parsed.mode;
    const recordId =
      (runtimeUsable ? runtime?.record_id : undefined) || parsed.record_id;
    const pageType = pathLooksLikeOnlineForm
      ? (runtimeUsable ? runtime?.page_type : undefined) ||
        parsed.page_type ||
        (formCode ? 'online_form_runtime' : undefined)
      : undefined;
    const viewType = runtimeUsable ? runtime?.view_type : undefined;

    return {
      page_path: path,
      page_title: pageTitle,
      menu_name: menuName || undefined,
      application_id: applicationId,
      page_type: pageType,
      form_code: formCode,
      form_name: runtimeUsable ? runtime?.form_name : undefined,
      view_id: viewId,
      view_type: viewType,
      view_name: runtimeUsable ? runtime?.view_name : undefined,
      mode,
      record_id: recordId,
      permissions: runtimeUsable ? runtime?.permissions : undefined,
      path,
      title: pageTitle,
      appId: applicationId,
      formCode,
      viewId,
      recordId,
    };
  }

  return { collectPageContext };
}
