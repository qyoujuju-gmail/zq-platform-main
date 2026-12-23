/**
 * 数据源视图运行时：执行 paged 数据源并归一化为列表结构
 */
import {
  executeDataSourceGetApi,
  executeDataSourcePostApi,
} from '#/api/core/data-source';

import type {
  FormViewDataSourceConfig,
  FormViewDataSourceQueryField,
} from '#/views/online-dev/form-manager/views/types';
import {
  resolveDefaultFilterValue,
  buildDefaultFiltersQueryParam,
  type DefaultFilterContext,
} from './default-filter-helpers';

export interface DataSourceViewListResult {
  items: Record<string, any>[];
  total: number;
  page: number;
  page_size: number;
}

function unwrapExecutePayload(raw: any): any {
  if (raw == null) return raw;
  if (typeof raw === 'object' && 'data' in raw && raw.data !== undefined) {
    const inner = raw.data;
    if (
      inner &&
      typeof inner === 'object' &&
      ('items' in inner || 'list' in inner || 'records' in inner)
    ) {
      return inner;
    }
    if (Array.isArray(inner)) return inner;
    return inner;
  }
  return raw;
}

export function normalizePagedExecuteResult(
  raw: any,
  page: number,
  pageSize: number,
): DataSourceViewListResult {
  const payload = unwrapExecutePayload(raw);

  if (payload && typeof payload === 'object' && !Array.isArray(payload)) {
    const items = Array.isArray(payload.items)
      ? payload.items
      : Array.isArray(payload.list)
        ? payload.list
        : Array.isArray(payload.records)
          ? payload.records
          : Array.isArray(payload.rows)
            ? payload.rows
            : Array.isArray(payload.data)
              ? payload.data
              : [];
    const total = Number(
      payload.total ??
        payload.count ??
        payload.totalCount ??
        payload.total_count ??
        items.length,
    );
    return {
      items,
      total: Number.isFinite(total) ? total : items.length,
      page: Number(payload.page) > 0 ? Number(payload.page) : page,
      page_size:
        Number(payload.page_size ?? payload.pageSize) > 0
          ? Number(payload.page_size ?? payload.pageSize)
          : pageSize,
    };
  }

  if (Array.isArray(payload)) {
    const start = (page - 1) * pageSize;
    return {
      items: payload.slice(start, start + pageSize),
      total: payload.length,
      page,
      page_size: pageSize,
    };
  }

  return { items: [], total: 0, page, page_size: pageSize };
}

/** 从执行结果提取字段目录 */
export function extractFieldCatalogFromExecuteResult(
  raw: any,
): Array<{ field: string; label: string }> {
  const normalized = normalizePagedExecuteResult(raw, 1, 20);
  const first = normalized.items[0];
  if (!first || typeof first !== 'object') return [];
  return Object.keys(first).map((field) => ({ field, label: field }));
}

/** 后端自动注入 WHERE 的结构化筛选入参 */
export const DATA_SOURCE_AUTO_FILTERS_KEY = '__autoFilters__';

function hasFilterValue(value: any): boolean {
  if (value === undefined || value === null || value === '') return false;
  if (Array.isArray(value) && value.length === 0) return false;
  return true;
}

function buildAutoFilterItem(
  field: FormViewDataSourceQueryField,
  value: any,
  config: FormViewDataSourceConfig,
) {
  const column =
    config.filterParamMapping?.[field.field] ||
    field.paramName?.trim() ||
    field.field;
  return {
    column,
    type: field.type || 'like',
    value,
    caseSensitive: field.caseSensitive !== false,
  };
}

/** 将 table 默认过滤（条件/SQL 模式）转为执行入参 */
export function buildDataSourceDefaultFilterParams(
  config: FormViewDataSourceConfig,
  filterContext?: DefaultFilterContext,
): Record<string, any> {
  const table = config.table || ({} as any);
  const ctx = filterContext || { userId: '', deptId: '' };

  const mode = table.defaultFilterMode === 'sql' ? 'sql' : 'conditions';
  if (mode === 'sql') {
    const params = buildDefaultFiltersQueryParam(table, ctx);
    if (params.defaultFilterSql) {
      if (ctx.userId) {
        params.currentUserId = ctx.userId;
      }
      if (ctx.deptId) {
        params.currentDeptId = ctx.deptId;
      }
    }
    return params;
  }

  const filters = Array.isArray(table.defaultFilters) ? table.defaultFilters : [];
  if (filters.length === 0) return {};

  const logic = table.defaultFilterLogic === 'or' ? 'or' : 'and';
  const conditions: Array<{ field: string; operator: string; value?: string }> = [];

  for (const condition of filters) {
    if (!condition?.field || !condition?.operator) continue;
    const field =
      config.filterParamMapping?.[condition.field] || condition.field;
    if (condition.operator === 'null' || condition.operator === 'not_null') {
      conditions.push({ field, operator: condition.operator });
      continue;
    }
    const resolved = resolveDefaultFilterValue(condition as any, ctx);
    if (!hasFilterValue(resolved)) continue;
    conditions.push({
      field,
      operator: condition.operator,
      value: String(resolved),
    });
  }

  if (conditions.length === 0) return {};
  return {
    defaultFiltersConfig: JSON.stringify({ logic, conditions }),
  };
}

export function buildDataSourceViewExecuteParams(
  config: FormViewDataSourceConfig,
  options: {
    page: number;
    pageSize: number;
    filterValues?: Record<string, any>;
    columnFilters?: Record<string, any>;
    sortField?: string;
    sortOrder?: 'asc' | 'desc';
    filterContext?: DefaultFilterContext;
  },
): Record<string, any> {
  const params: Record<string, any> = {
    ...buildDataSourceDefaultFilterParams(config, options.filterContext),
  };

  for (const item of config.staticParams || []) {
    if (item?.name) {
      params[item.name] = item.value;
    }
  }

  // 默认排序
  const defaultSort = config.table?.defaultSort;
  if (Array.isArray(defaultSort) && defaultSort.length > 0 && !options.sortField) {
    const first = defaultSort[0];
    if (first?.field) {
      params.sortField = first.field;
      params.sort_field = first.field;
      params.orderBy = first.field;
      params.sortOrder = first.order || 'desc';
      params.sort_order = first.order || 'desc';
      params.order = first.order || 'desc';
    }
  }

  if (options.sortField) {
    params.sortField = options.sortField;
    params.sort_field = options.sortField;
    params.orderBy = options.sortField;
    params.sortOrder = options.sortOrder || 'asc';
    params.sort_order = options.sortOrder || 'asc';
    params.order = options.sortOrder || 'asc';
  }

  const filterValues = {
    ...(options.filterValues || {}),
    ...(options.columnFilters || {}),
  };

  const autoFilters: Array<{
    column: string;
    type: string;
    value: any;
    caseSensitive?: boolean;
  }> = [];

  const queryFieldDefs = [
    ...(config.queryFields || []),
    ...(config.sidebarFilterFields || []),
  ];
  const appliedQueryFields = new Set<string>();

  for (const field of queryFieldDefs) {
    if (!field?.field || field.hidden) continue;
    if (appliedQueryFields.has(field.field)) continue;
    appliedQueryFields.add(field.field);

    const value = filterValues[field.field];
    if (!hasFilterValue(value)) continue;
    autoFilters.push(buildAutoFilterItem(field, value, config));
  }

  // 列头过滤（未在查询/侧栏字段中的字段）
  for (const [field, value] of Object.entries(options.columnFilters || {})) {
    if (!hasFilterValue(value)) continue;
    if (appliedQueryFields.has(field)) continue;
    const column = config.filterParamMapping?.[field] || field;
    autoFilters.push({
      column,
      type: Array.isArray(value) ? 'in' : 'eq',
      value,
      caseSensitive: true,
    });
  }

  if (autoFilters.length > 0) {
    params[DATA_SOURCE_AUTO_FILTERS_KEY] = autoFilters;
  }

  params.page = options.page;
  params.pageSize = options.pageSize;
  params.page_size = options.pageSize;
  params.offset = (options.page - 1) * options.pageSize;
  params.limit = options.pageSize;

  return params;
}

export async function loadDataSourceViewList(
  config: FormViewDataSourceConfig,
  options: {
    page: number;
    pageSize: number;
    filterValues?: Record<string, any>;
    columnFilters?: Record<string, any>;
    sortField?: string;
    sortOrder?: 'asc' | 'desc';
    filterContext?: DefaultFilterContext;
  },
): Promise<DataSourceViewListResult> {
  const code = (config.dataSourceCode || '').trim();
  if (!code) {
    return {
      items: [],
      total: 0,
      page: options.page,
      page_size: options.pageSize,
    };
  }

  const params = buildDataSourceViewExecuteParams(config, options);
  const execParams = { ...params };
  if (
    config.executeMethod !== 'post' &&
    Array.isArray(execParams[DATA_SOURCE_AUTO_FILTERS_KEY])
  ) {
    execParams[DATA_SOURCE_AUTO_FILTERS_KEY] = JSON.stringify(
      execParams[DATA_SOURCE_AUTO_FILTERS_KEY],
    );
  }
  const raw =
    config.executeMethod === 'post'
      ? await executeDataSourcePostApi(code, execParams)
      : await executeDataSourceGetApi(code, execParams);

  return normalizePagedExecuteResult(raw, options.page, options.pageSize);
}

/** 前端组树（parentField） */
export function buildClientTree(
  items: Record<string, any>[],
  parentField: string,
  idField = 'id',
): Record<string, any>[] {
  if (!parentField || !items.length) return items;
  const map = new Map<string, Record<string, any>>();
  const roots: Record<string, any>[] = [];
  for (const item of items) {
    const id = String(item[idField] ?? '');
    map.set(id, { ...item, children: [] });
  }
  for (const item of items) {
    const id = String(item[idField] ?? '');
    const node = map.get(id)!;
    const parentId = item[parentField];
    if (parentId === undefined || parentId === null || parentId === '') {
      roots.push(node);
      continue;
    }
    const parent = map.get(String(parentId));
    if (parent) {
      parent.children.push(node);
    } else {
      roots.push(node);
    }
  }
  // 清理空 children
  function clean(nodes: Record<string, any>[]) {
    for (const n of nodes) {
      if (Array.isArray(n.children) && n.children.length === 0) {
        delete n.children;
      } else if (Array.isArray(n.children)) {
        clean(n.children);
      }
    }
  }
  clean(roots);
  return roots;
}
