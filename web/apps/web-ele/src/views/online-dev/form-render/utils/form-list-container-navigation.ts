import type { RouteLocationRaw } from 'vue-router';

import { buildDefaultFormRouteQuery } from './route-default-form-data';

export type FormListContainerType = 'dialog' | 'drawer' | 'layout' | 'page';

export interface FormListContainerPageConfig {
  showBackButton?: boolean;
  openInNewTab?: boolean;
}

export interface FormListContainerLayoutConfig {
  showBackButton?: boolean;
  renderMode?: 'condition' | 'route';
}

export interface FormListContainerConfigSlice {
  containerType?: FormListContainerType;
  page?: FormListContainerPageConfig;
  layout?: FormListContainerLayoutConfig;
}

export function mergeListViewConfig(
  listConfig?: Record<string, any> | null,
  viewConfig?: Record<string, any> | null,
): Record<string, any> {
  const base =
    listConfig && typeof listConfig === 'object' ? { ...listConfig } : {};
  const view =
    viewConfig && typeof viewConfig === 'object' ? viewConfig : {};
  if (Object.keys(view).length === 0) {
    return base;
  }
  return {
    ...base,
    ...view,
    dialog: { ...(base.dialog || {}), ...(view.dialog || {}) },
    drawer: { ...(base.drawer || {}), ...(view.drawer || {}) },
    page: { ...(base.page || {}), ...(view.page || {}) },
    layout: { ...(base.layout || {}), ...(view.layout || {}) },
    table: { ...(base.table || {}), ...(view.table || {}) },
    buttons: { ...(base.buttons || {}), ...(view.buttons || {}) },
  };
}

export function resolveFormListContainerConfig(
  config?: Record<string, any> | null,
): FormListContainerConfigSlice & { containerType: FormListContainerType } {
  const raw = config && typeof config === 'object' ? config : {};
  return {
    containerType: (raw.containerType as FormListContainerType) || 'drawer',
    page: {
      showBackButton: raw.page?.showBackButton ?? true,
      openInNewTab: raw.page?.openInNewTab ?? true,
    },
    layout: {
      showBackButton: raw.layout?.showBackButton ?? true,
      renderMode: raw.layout?.renderMode || 'condition',
    },
  };
}

export function usesModalFormContainer(
  containerType?: FormListContainerType | string,
): boolean {
  return containerType === 'dialog' || containerType === 'drawer';
}

export function buildFormCrudPath(
  routePath: string,
  formCode: string,
  action: string,
  id?: string | null,
  useLayout = false,
): string {
  const match = routePath.match(/^\/app\/([^/]+)/);
  const devMatch = routePath.match(/^\/app-dev\/([^/]+)/);
  const pathType = useLayout ? 'form-layout' : 'form-render';

  let basePath: string;
  if (match?.[1]) {
    basePath = `/app/${match[1]}/${pathType}/${formCode}`;
  } else if (devMatch?.[1]) {
    basePath = `/app-dev/${devMatch[1]}/${pathType}/${formCode}`;
  } else {
    basePath = `/${pathType}/${formCode}`;
  }
  return id ? `${basePath}/${action}/${id}` : `${basePath}/${action}`;
}

export function buildFormViewReturnPath(
  routePath: string,
  formCode: string,
  viewId?: string,
): string {
  if (!viewId) return '';
  const match = routePath.match(/^\/app\/([^/]+)/);
  const devMatch = routePath.match(/^\/app-dev\/([^/]+)/);
  if (match?.[1]) {
    return `/app/${match[1]}/form-render/${formCode}/v/${viewId}`;
  }
  if (devMatch?.[1]) {
    return `/app-dev/${devMatch[1]}/form-render/${formCode}/v/${viewId}`;
  }
  return `/form-render/${formCode}/v/${viewId}`;
}

export function buildFormCrudNavigationTarget(
  options: {
    routePath: string;
    formCode: string;
    action: 'add' | 'edit' | 'view';
    recordId?: string | null;
    viewId?: string;
    defaultFormData?: Record<string, any>;
    container: FormListContainerConfigSlice & {
      containerType: FormListContainerType;
    };
  },
): RouteLocationRaw | null {
  const {
    routePath,
    formCode,
    action,
    recordId,
    viewId,
    defaultFormData = {},
    container,
  } = options;
  const containerType = container.containerType;

  if (containerType === 'page') {
    const path = buildFormCrudPath(routePath, formCode, action, recordId, false);
    const query: Record<string, string> = {
      ...buildDefaultFormRouteQuery(defaultFormData),
    };
    const returnPath = buildFormViewReturnPath(routePath, formCode, viewId);
    if (returnPath) {
      query.returnPath = returnPath;
    }
    if (container.page?.openInNewTab) {
      const url = new URL(path, window.location.origin);
      Object.entries(query).forEach(([key, val]) => {
        url.searchParams.set(key, val);
      });
      window.open(url.toString(), '_blank');
      return null;
    }
    return { path, query };
  }

  if (containerType === 'layout') {
    const path = buildFormCrudPath(
      routePath,
      formCode,
      action,
      recordId,
      true,
    );
    const query: Record<string, string> = {};
    const returnPath = buildFormViewReturnPath(routePath, formCode, viewId);
    if (returnPath) {
      query.returnPath = returnPath;
    }
    return Object.keys(query).length > 0 ? { path, query } : path;
  }

  return null;
}
