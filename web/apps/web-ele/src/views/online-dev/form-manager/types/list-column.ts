/**
 * 列表列树形配置类型（支持多级表头）
 */

import type { DataSourceParamConfig } from '#/components/form-design/store/formDesignStore';

/** 单元格数据源 Popover 展示字段 */
export interface ListCellPopoverDisplayField {
  field: string;
  label?: string;
}

/** 单元格数据源 Popover 配置 */
export interface ListCellPopoverConfig {
  enabled: boolean;
  /** 默认 click（表格滚动场景更稳） */
  trigger?: 'click' | 'hover';
  /**
   * 弹出容器：气泡 Popover（默认）或 ZqDialog 对话框
   */
  overlayMode?: 'popover' | 'dialog';
  dataSourceCode?: string;
  /**
   * 数据源 result_type（选源时写入，运行态解析用）
   * 如 list / paged / object / value / chart-table / tree
   */
  resultType?: string;
  /** 仅使用 fixed / field；field 取当前行 */
  dataSourceParams?: DataSourceParamConfig[];
  displayMode?: 'auto' | 'descriptions' | 'table';
  /**
   * 描述列表列数（仅 descriptions / auto→descriptions 生效）
   * 默认 1，可选 1~3
   */
  descColumns?: number;
  displayFields?: ListCellPopoverDisplayField[];
  titleField?: string;
  /** 默认 360 */
  width?: number;
  /** 弹层内容区最大高度（px），默认 420 */
  maxHeight?: number;
  /** 弹层内容区最小高度（px），默认 80 */
  minHeight?: number;
  /** 单元格后显示展开箭头（关闭向右 / 打开向下），默认 true */
  showArrow?: boolean;
  /** 默认 bottom-start（仅 popover 模式） */
  placement?: string;
}

export function createDefaultListCellPopoverConfig(
  partial?: Partial<ListCellPopoverConfig>,
): ListCellPopoverConfig {
  return {
    enabled: false,
    trigger: 'click',
    overlayMode: 'popover',
    dataSourceCode: '',
    resultType: '',
    dataSourceParams: [],
    displayMode: 'auto',
    descColumns: 1,
    displayFields: [],
    titleField: '',
    width: 360,
    maxHeight: 420,
    minHeight: 80,
    showArrow: true,
    placement: 'bottom-start',
    ...partial,
  };
}

export function normalizeListCellPopoverConfig(
  raw?: Partial<ListCellPopoverConfig> | null,
): ListCellPopoverConfig {
  const base = createDefaultListCellPopoverConfig();
  if (!raw || typeof raw !== 'object') {
    return base;
  }

  const dataSourceParams = Array.isArray(raw.dataSourceParams)
    ? raw.dataSourceParams.map((param) => ({
        ...param,
        name: String(param?.name || '').trim(),
        valueSource:
          param?.valueSource === 'field' ? ('field' as const) : ('fixed' as const),
        sourceField:
          param?.valueSource === 'field'
            ? String(param?.sourceField || '')
            : undefined,
        fixedValue:
          param?.valueSource === 'field' ? undefined : param?.fixedValue,
      })).filter((param) => !!param.name)
    : [];

  const displayFields = Array.isArray(raw.displayFields)
    ? raw.displayFields
        .map((item) => ({
          field: String(item?.field || '').trim(),
          label: item?.label ? String(item.label) : undefined,
        }))
        .filter((item) => !!item.field)
    : [];

  const normalizePx = (value: unknown, fallback: number) => {
    const n = Number(value);
    return Number.isFinite(n) && n > 0 ? n : fallback;
  };

  let maxHeight = normalizePx(raw.maxHeight, 420);
  let minHeight = normalizePx(raw.minHeight, 80);
  // 保证最小高度不超过最大高度
  if (minHeight > maxHeight) {
    minHeight = maxHeight;
  }

  return {
    enabled: !!raw.enabled,
    trigger: raw.trigger === 'hover' ? 'hover' : 'click',
    overlayMode: raw.overlayMode === 'dialog' ? 'dialog' : 'popover',
    dataSourceCode: String(raw.dataSourceCode || '').trim(),
    resultType: String(raw.resultType || '').trim(),
    dataSourceParams,
    displayMode:
      raw.displayMode === 'descriptions' || raw.displayMode === 'table'
        ? raw.displayMode
        : 'auto',
    descColumns: (() => {
      const n = Number(raw.descColumns);
      if (!Number.isFinite(n)) return 1;
      return Math.min(3, Math.max(1, Math.floor(n)));
    })(),
    displayFields,
    titleField: String(raw.titleField || '').trim(),
    width: normalizePx(raw.width, 360),
    maxHeight,
    minHeight,
    showArrow: raw.showArrow !== false,
    placement: raw.placement || 'bottom-start',
  };
}

/** 落库用：仅保留「启用且已选数据源」的配置 */
export function toPersistedListCellPopoverConfig(
  raw?: Partial<ListCellPopoverConfig> | null,
): ListCellPopoverConfig | undefined {
  const normalized = normalizeListCellPopoverConfig(raw);
  if (!normalized.enabled || !normalized.dataSourceCode) {
    return undefined;
  }
  return normalized;
}

/** 分组节点：仅表头，不绑定字段 */
export interface ListColumnGroup {
  id: string;
  type: 'group';
  label: string;
  align?: 'center' | 'left' | 'right';
  headerAlign?: 'center' | 'left' | 'right';
  children: ListColumnNode[];
}

/** 字段叶子节点 */
export interface ListColumnLeaf {
  type?: 'field';
  field: string;
  label: string;
  /** 单元格数据源 Popover */
  cellPopover?: ListCellPopoverConfig;
  [key: string]: any;
}

export type ListColumnNode = ListColumnGroup | ListColumnLeaf;

export interface FlattenedListColumnLeaf extends ListColumnLeaf {
  /** 分组路径，如 "Delivery Info / State" */
  groupPath?: string;
}

export interface ListColumnTreeValidationIssue {
  type: 'error' | 'warning';
  message: string;
  nodeId?: string;
  field?: string;
}

/** 判断是否为分组节点 */
export function isListColumnGroup(node: ListColumnNode): node is ListColumnGroup {
  if (node && typeof node === 'object' && (node as ListColumnGroup).type === 'group') {
    return true;
  }
  const anyNode = node as any;
  if (anyNode?.field) {
    return false;
  }
  return Array.isArray(anyNode?.children);
}

/** 获取节点唯一键（分组 id / 叶子 field） */
export function getListColumnNodeKey(node: ListColumnNode): string {
  if (isListColumnGroup(node)) {
    return node.id;
  }
  return node.field;
}
