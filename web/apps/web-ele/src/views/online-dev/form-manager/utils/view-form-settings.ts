import type {
  FormContainerSettings,
  FormViewCalendarConfig,
  FormViewGanttConfig,
  FormViewKanbanConfig,
} from '../views/types';
import { createDefaultFormContainerSettings } from '../views/types';

import type { FormViewDataQuerySettings } from './list-data-query-settings';
import {
  createDefaultDataQuerySettings,
  normalizeDataQuerySettings,
} from './list-data-query-settings';

/** 各 View 共用的「数据查询 + 表单容器」设置 */
export interface ViewFormSettings {
  dataQuery: FormViewDataQuerySettings;
  container: FormContainerSettings;
}

export function createDefaultViewFormSettings(): ViewFormSettings {
  return {
    dataQuery: createDefaultDataQuerySettings(),
    container: createDefaultFormContainerSettings(),
  };
}

function mergeContainerSettings(
  raw?: Partial<FormContainerSettings> | Record<string, any> | null,
): FormContainerSettings {
  const defaults = createDefaultFormContainerSettings();
  const value = raw && typeof raw === 'object' ? raw : {};
  return {
    ...defaults,
    ...value,
    dialog: { ...defaults.dialog, ...(value.dialog || {}) },
    drawer: { ...defaults.drawer, ...(value.drawer || {}) },
    page: { ...defaults.page, ...(value.page || {}) },
    layout: { ...defaults.layout, ...(value.layout || {}) },
    showConfirmButton: value.showConfirmButton ?? defaults.showConfirmButton,
    afterSaveAction: value.afterSaveAction || defaults.afterSaveAction,
  };
}

/** 从列表 list_config 片段提取共用设置（dataQuery 存于 table 子对象） */
export function extractViewFormSettingsFromListConfig(
  config?: Record<string, any> | null,
): ViewFormSettings {
  const raw = config && typeof config === 'object' ? config : {};
  return {
    dataQuery: normalizeDataQuerySettings(raw.table),
    container: mergeContainerSettings({
      containerType: raw.containerType,
      dialog: raw.dialog,
      drawer: raw.drawer,
      page: raw.page,
      layout: raw.layout,
      showConfirmButton: raw.showConfirmButton,
      afterSaveAction: raw.afterSaveAction,
    }),
  };
}

/** 将共用设置写回列表 listSettings（就地更新） */
export function applyViewFormSettingsToListSettings(
  listSettings: Record<string, any>,
  settings: ViewFormSettings,
) {
  const { container, dataQuery } = settings;
  listSettings.containerType = container.containerType;
  listSettings.dialog = { ...container.dialog };
  listSettings.drawer = { ...container.drawer };
  listSettings.page = { ...container.page };
  listSettings.layout = { ...container.layout };
  listSettings.showConfirmButton = container.showConfirmButton;
  listSettings.afterSaveAction = container.afterSaveAction;

  listSettings.table = {
    ...(listSettings.table || {}),
    defaultSort: dataQuery.defaultSort,
    defaultFilterMode: dataQuery.defaultFilterMode,
    defaultFilterSql: dataQuery.defaultFilterSql,
    defaultFilterLogic: dataQuery.defaultFilterLogic,
    defaultFilters: dataQuery.defaultFilters,
  };
}

/** 从看板 config 提取共用设置 */
export function extractViewFormSettingsFromKanbanConfig(
  config?: Partial<FormViewKanbanConfig> | Record<string, any> | null,
): ViewFormSettings {
  const raw = config && typeof config === 'object' ? config : {};
  return {
    dataQuery: normalizeDataQuerySettings(raw.dataQuery),
    container: mergeContainerSettings(raw),
  };
}

/** 将共用设置合并进看板 config 片段 */
export function mergeKanbanConfigWithViewFormSettings(
  config: Partial<FormViewKanbanConfig>,
  settings: ViewFormSettings,
): Partial<FormViewKanbanConfig> {
  return {
    ...config,
    ...settings.container,
    dataQuery: settings.dataQuery,
  };
}

/** 从甘特 config 提取共用设置 */
export function extractViewFormSettingsFromGanttConfig(
  config?: Partial<FormViewGanttConfig> | Record<string, any> | null,
): ViewFormSettings {
  const raw = config && typeof config === 'object' ? config : {};
  return {
    dataQuery: normalizeDataQuerySettings(raw.dataQuery),
    container: mergeContainerSettings(raw),
  };
}

/** 将共用设置合并进甘特 config 片段 */
export function mergeGanttConfigWithViewFormSettings(
  config: Partial<FormViewGanttConfig>,
  settings: ViewFormSettings,
): Partial<FormViewGanttConfig> {
  return {
    ...config,
    ...settings.container,
    dataQuery: settings.dataQuery,
  };
}

/** 从日历 config 提取共用设置 */
export function extractViewFormSettingsFromCalendarConfig(
  config?: Partial<FormViewCalendarConfig> | Record<string, any> | null,
): ViewFormSettings {
  const raw = config && typeof config === 'object' ? config : {};
  return {
    dataQuery: normalizeDataQuerySettings(raw.dataQuery),
    container: mergeContainerSettings(raw),
  };
}

/** 将共用设置合并进日历 config 片段 */
export function mergeCalendarConfigWithViewFormSettings(
  config: Partial<FormViewCalendarConfig>,
  settings: ViewFormSettings,
): Partial<FormViewCalendarConfig> {
  return {
    ...config,
    ...settings.container,
    dataQuery: settings.dataQuery,
  };
}
