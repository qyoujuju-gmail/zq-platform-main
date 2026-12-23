import type { DashboardWidget } from '#/components/dashboard-design/store/dashboardDesignStore';

export const PAGE_TYPE_DASHBOARD = 'dashboard' as const;
export const PAGE_TYPE_CUSTOM = 'custom' as const;

export type PageType = typeof PAGE_TYPE_DASHBOARD | typeof PAGE_TYPE_CUSTOM;

export interface CustomPageConfig {
  version: number;
  templateHtml: string;
  styleCss: string;
  mountedScript?: string;
  updatedScript?: string;
  unmountedScript?: string;
  scriptDeps?: string[];
  widgets: DashboardWidget[];
}

export function isCustomPageType(pageType?: string | null): boolean {
  return pageType === PAGE_TYPE_CUSTOM;
}

export function getPageEditorPath(pageId: string, pageType?: string | null): string {
  if (isCustomPageType(pageType)) {
    return `/online-dev/page-manager/custom-editor/${pageId}`;
  }
  return `/online-dev/page-manager/editor/${pageId}`;
}
