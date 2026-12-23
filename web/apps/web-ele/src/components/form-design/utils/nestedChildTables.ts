import { v4 as uuidv4 } from 'uuid';

/** 嵌套孙表 Dialog 外观默认值（与列表 Form Dialog 预设对齐） */
export const DEFAULT_NESTED_CHILD_DIALOG = {
  width: '860px',
  contentHeight: '480px',
  fullscreen: false,
  draggable: true,
  closeOnClickModal: false,
  closeOnPressEscape: true,
} as const;

/** 一级子表行操作打开 Dialog 维护的嵌套孙表配置 */
export interface NestedChildTableConfig {
  id: string;
  /** 孙表表名（须对应 form 中 sub-table.field / tableConfigs） */
  childTable: string;
  /** 孙表上指向父行主键的列名，如 a_id */
  parentFkField: string;
  buttonText: string;
  buttonIcon?: string;
  /** Dialog 宽度，如 800px / 90% */
  dialogWidth?: string;
  /** Dialog 内容区高度，如 480px */
  dialogContentHeight?: string;
  /** 打开时默认全屏 */
  dialogFullscreen?: boolean;
  /** 可拖拽 */
  dialogDraggable?: boolean;
  /** 点击遮罩关闭 */
  dialogCloseOnClickModal?: boolean;
  /** ESC 关闭 */
  dialogCloseOnPressEscape?: boolean;
}

export function createNestedChildTableConfig(
  partial?: Partial<NestedChildTableConfig>,
): NestedChildTableConfig {
  return {
    id: uuidv4().replaceAll('-', ''),
    childTable: '',
    parentFkField: '',
    buttonText: '',
    buttonIcon: '',
    dialogWidth: DEFAULT_NESTED_CHILD_DIALOG.width,
    dialogContentHeight: DEFAULT_NESTED_CHILD_DIALOG.contentHeight,
    dialogFullscreen: DEFAULT_NESTED_CHILD_DIALOG.fullscreen,
    dialogDraggable: DEFAULT_NESTED_CHILD_DIALOG.draggable,
    dialogCloseOnClickModal: DEFAULT_NESTED_CHILD_DIALOG.closeOnClickModal,
    dialogCloseOnPressEscape: DEFAULT_NESTED_CHILD_DIALOG.closeOnPressEscape,
    ...partial,
  };
}

function normalizeDialogSize(value: unknown, fallback: string): string {
  if (typeof value === 'number' && Number.isFinite(value) && value > 0) {
    return `${value}px`;
  }
  const text = String(value ?? '').trim();
  return text || fallback;
}

/** 解析嵌套弹窗运行时参数（缺省走默认值） */
export function resolveNestedChildDialogOptions(
  cfg: NestedChildTableConfig | null | undefined,
) {
  return {
    width: normalizeDialogSize(
      cfg?.dialogWidth,
      DEFAULT_NESTED_CHILD_DIALOG.width,
    ),
    contentHeight: normalizeDialogSize(
      cfg?.dialogContentHeight,
      DEFAULT_NESTED_CHILD_DIALOG.contentHeight,
    ),
    fullscreen: cfg?.dialogFullscreen === true,
    draggable: cfg?.dialogDraggable !== false,
    closeOnClickModal: cfg?.dialogCloseOnClickModal === true,
    closeOnPressEscape: cfg?.dialogCloseOnPressEscape !== false,
  };
}

export function normalizeNestedChildTables(
  value: unknown,
): NestedChildTableConfig[] {
  if (!Array.isArray(value)) return [];
  return value
    .filter((item) => item && typeof item === 'object')
    .map((item: any, index: number) => {
      const childTable = String(item.childTable || '').trim();
      const parentFkField = String(item.parentFkField || '').trim();
      const buttonText = String(item.buttonText || '').trim();
      const buttonIcon = String(item.buttonIcon || '').trim();
      // 无 id 时用稳定派生键，避免每次 normalize 生成新 uuid 导致行操作按钮 remount
      const stableId =
        String(item.id || '').trim() ||
        [childTable, parentFkField, buttonText, String(index)].join('|') ||
        `nested-${index}`;
      return {
        id: stableId,
        childTable,
        parentFkField,
        buttonText,
        buttonIcon,
        dialogWidth: normalizeDialogSize(
          item.dialogWidth,
          DEFAULT_NESTED_CHILD_DIALOG.width,
        ),
        dialogContentHeight: normalizeDialogSize(
          item.dialogContentHeight,
          DEFAULT_NESTED_CHILD_DIALOG.contentHeight,
        ),
        dialogFullscreen: item.dialogFullscreen === true,
        dialogDraggable: item.dialogDraggable !== false,
        dialogCloseOnClickModal: item.dialogCloseOnClickModal === true,
        dialogCloseOnPressEscape: item.dialogCloseOnPressEscape !== false,
      };
    });
}

/** 递归查找 sub-table schema（含布局容器内） */
export function findSubTableSchema(
  items: any[] | null | undefined,
  tableField: string,
): any | null {
  if (!items?.length || !tableField) return null;

  for (const item of items) {
    if (item?.type === 'sub-table' && item.field === tableField) {
      return item;
    }
    if (item?.columns) {
      for (const col of item.columns) {
        const found = findSubTableSchema(col?.children, tableField);
        if (found) return found;
      }
    }
    if (item?.items) {
      for (const sub of item.items) {
        const found = findSubTableSchema(sub?.children, tableField);
        if (found) return found;
      }
    }
    if (item?.children && item.type !== 'sub-table') {
      const found = findSubTableSchema(item.children, tableField);
      if (found) return found;
    }
  }
  return null;
}

/** 收集表单中所有 sub-table 组件 */
export function collectSubTableSchemas(items: any[] | null | undefined): any[] {
  const result: any[] = [];
  if (!items?.length) return result;

  for (const item of items) {
    if (item?.type === 'sub-table' && item.field) {
      result.push(item);
    }
    if (item?.columns) {
      for (const col of item.columns) {
        result.push(...collectSubTableSchemas(col?.children));
      }
    }
    if (item?.items) {
      for (const sub of item.items) {
        result.push(...collectSubTableSchemas(sub?.children));
      }
    }
    if (item?.children && item.type !== 'sub-table') {
      result.push(...collectSubTableSchemas(item.children));
    }
  }
  return result;
}

export function resolveTablePkField(
  tableConfig:
    | {
        fields?: Array<{ name?: string; isPrimaryKey?: boolean }>;
        pkStrategy?: string;
      }
    | null
    | undefined,
  fallback = 'id',
): string {
  const fields = tableConfig?.fields || [];
  const pks = fields
    .filter((f) => f?.isPrimaryKey && f?.name)
    .map((f) => String(f.name).trim())
    .filter(Boolean);
  if (pks.length === 1) return pks[0]!;
  if (pks.includes('id')) return 'id';
  return pks[0] || fallback;
}

/** 父行用于关联孙表的稳定键（优先业务主键，否则 _id） */
export function getParentRowKey(
  row: Record<string, any> | null | undefined,
  pkField = 'id',
): string {
  if (!row) return '';
  const pk = row[pkField];
  if (pk !== undefined && pk !== null && String(pk).trim() !== '') {
    return String(pk);
  }
  if (row._id !== undefined && row._id !== null && String(row._id).trim() !== '') {
    return String(row._id);
  }
  return '';
}

/** 确保子表行具备 auto_uuid 主键；返回主键值 */
export function ensureSubTableRowAutoUuid(
  row: Record<string, any>,
  pkField = 'id',
): string {
  const existing = row[pkField];
  if (existing !== undefined && existing !== null && String(existing).trim() !== '') {
    return String(existing);
  }
  const id = uuidv4().replaceAll('-', '');
  row[pkField] = id;
  if (!row._id) {
    row._id = id;
  }
  return id;
}

export function filterNestedChildRows(
  allRows: any[] | null | undefined,
  parentFkField: string,
  parentKey: string,
): any[] {
  if (!Array.isArray(allRows) || !parentFkField || !parentKey) return [];
  return allRows.filter(
    (row) => row && String(row[parentFkField] ?? '') === String(parentKey),
  );
}

/** 去掉子表行 UI 态字段（不落库） */
export function stripSubTableRowUiState(row: Record<string, any>): Record<string, any> {
  const { _isEditing, _originalData, ...rest } = row;
  return rest;
}

/**
 * 将 Dialog 内编辑的孙表行合并回扁平数组：
 * 保留其它父行的孙表行，替换当前父行下的行。
 */
export function mergeNestedChildRows(
  allRows: any[] | null | undefined,
  parentFkField: string,
  parentKey: string,
  editedRows: any[],
): any[] {
  const others = (Array.isArray(allRows) ? allRows : []).filter(
    (row) => !row || String(row[parentFkField] ?? '') !== String(parentKey),
  );
  const stamped = (editedRows || []).map((row) => {
    const next = stripSubTableRowUiState({ ...row });
    next[parentFkField] = parentKey;
    // 合并回主表单后退出编辑态，避免 nestHostOnly=false 时主画布仍显示编辑中
    next._isEditing = false;
    delete next._originalData;
    return next;
  });
  return [...others, ...stamped];
}

export interface NestedChildEdge {
  parentTable: string;
  childTable: string;
  parentFkField: string;
}

/** 收集表单中全部嵌套边（父表 → 孙表） */
export function collectNestedChildEdges(
  items: any[] | null | undefined,
): NestedChildEdge[] {
  const edges: NestedChildEdge[] = [];
  for (const sub of collectSubTableSchemas(items)) {
    const parentTable = String(sub?.field || '').trim();
    if (!parentTable) continue;
    for (const nested of normalizeNestedChildTables(
      sub?.props?.nestedChildTables,
    )) {
      if (!nested.childTable || !nested.parentFkField) continue;
      edges.push({
        parentTable,
        childTable: nested.childTable,
        parentFkField: nested.parentFkField,
      });
    }
  }
  return edges;
}

/** 收集父行可用于关联的全部键（业务主键 + _id） */
export function collectParentRowKeys(
  parentRows: any[] | null | undefined,
  pkField = 'id',
): Set<string> {
  const keys = new Set<string>();
  if (!Array.isArray(parentRows)) return keys;
  for (const row of parentRows) {
    if (!row) continue;
    const pk = row[pkField];
    if (pk !== undefined && pk !== null && String(pk).trim() !== '') {
      keys.add(String(pk));
    }
    if (row._id !== undefined && row._id !== null && String(row._id).trim() !== '') {
      keys.add(String(row._id));
    }
  }
  return keys;
}

/**
 * 提交前：剔除父行已不存在的孤儿孙表行（脚本/自动行等路径可能未级联删除）。
 */
export function filterOrphanNestedChildRows(
  childRows: any[] | null | undefined,
  parentFkField: string,
  parentKeys: Set<string>,
): any[] {
  if (!Array.isArray(childRows) || !parentFkField) return [];
  return childRows.filter((row) => {
    if (!row) return false;
    const v = row[parentFkField];
    if (v === undefined || v === null || String(v).trim() === '') return false;
    return parentKeys.has(String(v));
  });
}

/**
 * 父行数组被整体替换后，按「消失的父键」级联清理孙表。
 */
export function cascadeNestedChildrenAfterParentReplace(
  rootModel: Record<string, any>,
  previousRows: any[] | null | undefined,
  nextRows: any[] | null | undefined,
  nestedConfigs: NestedChildTableConfig[],
  pkField = 'id',
) {
  if (!nestedConfigs.length) return;
  const prevKeys = collectParentRowKeys(previousRows, pkField);
  const nextKeys = collectParentRowKeys(nextRows, pkField);
  for (const key of prevKeys) {
    if (nextKeys.has(key)) continue;
    for (const nested of nestedConfigs) {
      if (!nested.childTable || !nested.parentFkField) continue;
      rootModel[nested.childTable] = removeNestedChildRowsForParent(
        rootModel[nested.childTable],
        nested.parentFkField,
        key,
      );
    }
  }
}

/** 删除父行时级联移除其孙表行 */
export function removeNestedChildRowsForParent(
  allRows: any[] | null | undefined,
  parentFkField: string,
  parentKey: string,
): any[] {
  if (!Array.isArray(allRows) || !parentFkField || !parentKey) {
    return Array.isArray(allRows) ? [...allRows] : [];
  }
  return allRows.filter(
    (row) => !row || String(row[parentFkField] ?? '') !== String(parentKey),
  );
}

/** 提交前：去掉缺少 parentFk 的孙表行 */
export function filterRowsWithParentFk(
  rows: any[] | null | undefined,
  parentFkField: string,
): any[] {
  if (!Array.isArray(rows) || !parentFkField) return [];
  return rows.filter((row) => {
    if (!row) return false;
    const v = row[parentFkField];
    return v !== undefined && v !== null && String(v).trim() !== '';
  });
}

/**
 * 父行主键从临时键升级为业务主键后，重写孙表外键，避免 Dialog 过滤不到历史行。
 */
export function remapNestedChildParentKeys(
  allRows: any[] | null | undefined,
  parentFkField: string,
  fromKey: string,
  toKey: string,
): any[] {
  if (!Array.isArray(allRows) || !parentFkField || !fromKey || !toKey) {
    return Array.isArray(allRows) ? [...allRows] : [];
  }
  if (String(fromKey) === String(toKey)) {
    return allRows;
  }
  return allRows.map((row) => {
    if (!row || String(row[parentFkField] ?? '') !== String(fromKey)) {
      return row;
    }
    return { ...row, [parentFkField]: toKey };
  });
}

/** 从子表单 schema children 推断主键字段名 */
export function resolvePkFieldFromSubTableItem(
  item: {
    children?: Array<{
      field?: string;
      isSystemField?: boolean;
      isPrimaryKey?: boolean;
      props?: { isPrimaryKey?: boolean };
    }>;
  } | null | undefined,
  fallback = 'id',
): string {
  const children = item?.children || [];
  const explicitPk = children.find(
    (c) => c?.field && (c.isPrimaryKey || c.props?.isPrimaryKey),
  );
  if (explicitPk?.field) return String(explicitPk.field);
  if (children.some((c) => c?.field === 'id')) return 'id';
  const system = children.find((c) => c?.isSystemField && c?.field);
  return system?.field || fallback;
}

/** 优先用 tableConfigs 的主键定义，否则回退 schema children */
export function resolveSubTablePkField(
  item: { field?: string; children?: any[] } | null | undefined,
  tableConfigs?: any[] | null,
  fallback = 'id',
): string {
  const tableName = item?.field;
  if (tableName && Array.isArray(tableConfigs)) {
    const cfg = tableConfigs.find(
      (t) => t?.type === 'sub' && t.tableName === tableName,
    );
    if (cfg) return resolveTablePkField(cfg, fallback);
  }
  return resolvePkFieldFromSubTableItem(item, fallback);
}

/** 某子表是否被其它子表声明为嵌套孙表 */
export function isReferencedAsNestedChild(
  items: any[] | null | undefined,
  childTable: string,
): boolean {
  if (!childTable) return false;
  for (const sub of collectSubTableSchemas(items)) {
    const nested = normalizeNestedChildTables(sub?.props?.nestedChildTables);
    if (nested.some((n) => n.childTable === childTable)) {
      return true;
    }
  }
  return false;
}
