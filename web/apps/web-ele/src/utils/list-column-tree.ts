import { v4 as uuidv4 } from 'uuid';

import type {
  FlattenedListColumnLeaf,
  ListColumnGroup,
  ListColumnLeaf,
  ListColumnNode,
  ListColumnTreeValidationIssue,
} from '#/views/online-dev/form-manager/types/list-column';
import { isListColumnGroup } from '#/views/online-dev/form-manager/types/list-column';

export type { FlattenedListColumnLeaf, ListColumnNode };

/** 创建空分组节点 */
export function createListColumnGroup(
  label = '',
  children: ListColumnNode[] = [],
): ListColumnGroup {
  return {
    id: uuidv4(),
    type: 'group',
    label,
    headerAlign: 'center',
    children,
  };
}

/** 深度优先展平为叶子列表 */
export function flattenListColumns(
  nodes: ListColumnNode[] | undefined | null,
  groupPath = '',
): FlattenedListColumnLeaf[] {
  if (!nodes?.length) return [];

  const result: FlattenedListColumnLeaf[] = [];

  for (const node of nodes) {
    if (isListColumnGroup(node)) {
      const nextPath = groupPath
        ? `${groupPath} / ${node.label || ''}`
        : node.label || '';
      result.push(...flattenListColumns(node.children, nextPath));
      continue;
    }

    result.push({
      ...(node as ListColumnLeaf),
      groupPath: groupPath || undefined,
    });
  }

  return result;
}

/** 不可变递归映射 */
export function mapListColumnTree<T extends ListColumnNode>(
  nodes: ListColumnNode[],
  mapper: (node: ListColumnNode, depth: number) => T | null,
  depth = 0,
): T[] {
  const result: T[] = [];

  for (const node of nodes) {
    const mapped = mapper(node, depth);
    if (!mapped) continue;

    if (isListColumnGroup(mapped)) {
      const children = mapListColumnTree(
        (node as ListColumnGroup).children || [],
        mapper,
        depth + 1,
      );
      result.push({ ...mapped, children } as T);
      continue;
    }

    result.push(mapped);
  }

  return result;
}

/** 递归过滤：分组下无可见叶子则移除分组 */
export function filterListColumnTree(
  nodes: ListColumnNode[],
  predicate: (node: ListColumnLeaf) => boolean,
): ListColumnNode[] {
  const result: ListColumnNode[] = [];

  for (const node of nodes) {
    if (isListColumnGroup(node)) {
      const children = filterListColumnTree(node.children || [], predicate);
      if (children.length > 0) {
        result.push({ ...node, children });
      }
      continue;
    }

    if (predicate(node as ListColumnLeaf)) {
      result.push(node);
    }
  }

  return result;
}

/** 按 id 或 field 查找节点及其父 children 引用 */
export function findListColumnNode(
  nodes: ListColumnNode[],
  key: string,
): { node: ListColumnNode; parent: ListColumnNode[]; index: number } | null {
  for (let i = 0; i < nodes.length; i++) {
    const node = nodes[i]!;
    const nodeKey = isListColumnGroup(node) ? node.id : node.field;
    if (nodeKey === key) {
      return { node, parent: nodes, index: i };
    }

    if (isListColumnGroup(node) && node.children?.length) {
      const found = findListColumnNode(node.children, key);
      if (found) return found;
    }
  }

  return null;
}

/** 规范化列树（补全 id / type） */
export function normalizeListColumns(
  nodes: ListColumnNode[] | undefined | null,
): ListColumnNode[] {
  if (!nodes?.length) return [];

  return nodes.map((node) => {
      if (isListColumnGroup(node)) {
        return {
          id: node.id || uuidv4(),
          type: 'group' as const,
          label: node.label || '',
          align: node.align,
          headerAlign: node.headerAlign || 'center',
          children: normalizeListColumns(node.children || []),
        };
      }

    return {
      ...node,
      type: node.type || 'field',
      field: node.field,
      label: node.label ?? node.field,
    } as ListColumnLeaf;
  });
}

/** 序列化分组节点（剔除叶子专属 UI 字段） */
export function serializeListColumnGroup(node: ListColumnGroup): ListColumnGroup {
  return {
    id: node.id,
    type: 'group',
    label: node.label,
    align: node.align,
    headerAlign: node.headerAlign,
    children: serializeListColumns(node.children || []),
  };
}

/** 序列化列树用于持久化 */
export function serializeListColumns(nodes: ListColumnNode[]): ListColumnNode[] {
  return nodes.map((node) => {
    if (isListColumnGroup(node)) {
      return serializeListColumnGroup(node);
    }
    return { ...node };
  });
}

/** 删除分组并将子节点提升到父级 */
export function dissolveListColumnGroup(
  nodes: ListColumnNode[],
  groupId: string,
): ListColumnNode[] {
  const result: ListColumnNode[] = [];

  for (const node of nodes) {
    if (isListColumnGroup(node)) {
      if (node.id === groupId) {
        result.push(...(node.children || []));
        continue;
      }
      result.push({
        ...node,
        children: dissolveListColumnGroup(node.children || [], groupId),
      });
      continue;
    }

    result.push(node);
  }

  return result;
}

/** 校验列树 */
export function validateListColumnTree(
  nodes: ListColumnNode[],
): ListColumnTreeValidationIssue[] {
  const issues: ListColumnTreeValidationIssue[] = [];
  const seenFields = new Set<string>();
  const seenGroupIds = new Set<string>();

  function walk(items: ListColumnNode[], depth: number) {
    for (const node of items) {
      if (isListColumnGroup(node)) {
        if (!node.id) {
          issues.push({
            type: 'error',
            message: 'groupMissingId',
            nodeId: node.id,
          });
        } else if (seenGroupIds.has(node.id)) {
          issues.push({
            type: 'error',
            message: 'duplicateGroupId',
            nodeId: node.id,
          });
        } else {
          seenGroupIds.add(node.id);
        }

        if (!node.label?.trim()) {
          issues.push({
            type: 'warning',
            message: 'emptyGroupLabel',
            nodeId: node.id,
          });
        }

        if (!node.children?.length) {
          issues.push({
            type: 'warning',
            message: 'emptyGroup',
            nodeId: node.id,
          });
        } else {
          walk(node.children, depth + 1);
        }
        continue;
      }

      const leaf = node as ListColumnLeaf;
      if (!leaf.field) {
        issues.push({
          type: 'warning',
          message: 'columnNoField',
          field: leaf.label,
        });
        continue;
      }

      if (seenFields.has(leaf.field)) {
        issues.push({
          type: 'error',
          message: 'duplicateField',
          field: leaf.field,
        });
      } else {
        seenFields.add(leaf.field);
      }
    }
  }

  walk(nodes, 0);
  return issues;
}

/** 判断 zq-table 列是否为分组列 */
export function isZqColumnGroup(col: any): boolean {
  return (
    Array.isArray(col?.children) &&
    col.children.length > 0 &&
    !col.prop &&
    !col.dataKey &&
    !col.type
  );
}

/** 展平 zq-table 列配置（含 children 分组列） */
export function flattenZqColumns(columns: any[]): any[] {
  const result: any[] = [];

  for (const col of columns || []) {
    if (isZqColumnGroup(col)) {
      result.push(...flattenZqColumns(col.children));
      continue;
    }
    if (col?.type === 'selection' || col?.type === 'index') {
      result.push(col);
      continue;
    }
    if (col?.prop || col?.key || col?.dataKey) {
      result.push(col);
    }
  }

  return result;
}

/** 从列树提取表头结构（分组 + 字段引用，不含列配置） */
export function extractHeaderStructureFromTree(
  nodes: ListColumnNode[],
): ListColumnNode[] {
  return nodes.map((node) => {
    if (isListColumnGroup(node)) {
      return {
        id: node.id,
        type: 'group' as const,
        label: node.label,
        align: node.align,
        headerAlign: node.headerAlign,
        children: extractHeaderStructureFromTree(node.children || []),
      };
    }

    return {
      type: 'field' as const,
      field: node.field,
      label: node.label,
    } as ListColumnLeaf;
  });
}

/** 合并表头结构与列表字段配置 */
export function mergeHeaderWithLeafConfigs(
  headerTree: ListColumnNode[],
  leafConfigs: ListColumnLeaf[],
): ListColumnNode[] {
  const configMap = new Map(leafConfigs.map((item) => [item.field, item]));

  function merge(nodes: ListColumnNode[]): ListColumnNode[] {
    const result: ListColumnNode[] = [];

    for (const node of nodes) {
      if (isListColumnGroup(node)) {
        result.push({
          ...node,
          children: merge(node.children || []),
        });
        continue;
      }

      const config = configMap.get(node.field);
      if (config) {
        result.push({ ...config });
      }
    }

    return result;
  }

  if (!headerTree.length) {
    return leafConfigs.map((item) => ({ ...item }));
  }

  const merged = merge(headerTree);
  const usedFields = new Set(
    flattenListColumns(merged).map((item) => item.field),
  );

  for (const config of leafConfigs) {
    if (!usedFields.has(config.field)) {
      merged.push({ ...config });
    }
  }

  return merged;
}

/** 从表头树中移除指定字段 */
export function removeFieldFromListColumnTree(
  nodes: ListColumnNode[],
  fieldName: string,
): ListColumnNode[] {
  const result: ListColumnNode[] = [];

  for (const node of nodes) {
    if (isListColumnGroup(node)) {
      const children = removeFieldFromListColumnTree(node.children || [], fieldName);
      if (children.length > 0) {
        result.push({ ...node, children });
      }
      continue;
    }

    if (node.field !== fieldName) {
      result.push(node);
    }
  }

  return result;
}

/** 表头树是否仅为根级平铺字段（无分组） */
export function isFlatHeaderTree(nodes: ListColumnNode[]): boolean {
  return nodes.every((node) => !isListColumnGroup(node));
}

/** 按 field 查找叶子列配置 */
export function findListColumnLeaf(
  nodes: ListColumnNode[],
  field: string,
): ListColumnLeaf | null {
  for (const node of nodes) {
    if (isListColumnGroup(node)) {
      const found = findListColumnLeaf(node.children, field);
      if (found) return found;
    } else if ((node as ListColumnLeaf).field === field) {
      return node as ListColumnLeaf;
    }
  }
  return null;
}

/** 展平 zq-table 列并保留分组路径 */
export function flattenZqColumnsWithPath(
  columns: any[],
  groupPath = '',
): any[] {
  const result: any[] = [];

  for (const col of columns || []) {
    if (isZqColumnGroup(col)) {
      const label = col.label || col.title || '';
      const nextPath = groupPath ? `${groupPath} / ${label}` : label;
      result.push(...flattenZqColumnsWithPath(col.children, nextPath));
      continue;
    }
    if (col?.type === 'selection' || col?.type === 'index') {
      result.push(col);
      continue;
    }
    if (col?.prop || col?.key || col?.dataKey) {
      result.push({
        ...col,
        groupPath: groupPath || undefined,
      });
    }
  }

  return result;
}

/** 检测列配置是否含多级表头 */
export function hasNestedZqColumns(columns: any[] | undefined | null): boolean {
  if (!columns?.length) return false;
  return columns.some((col) => isZqColumnGroup(col));
}

/** 根据列状态裁剪/应用固定列（保留分组树形） */
export function applyColumnStateToZqTree(
  columns: any[],
  stateMap: Map<string, { visible: boolean; fixed: 'left' | 'right' | false }>,
): any[] {
  const result: any[] = [];

  for (const col of columns || []) {
    if (isZqColumnGroup(col)) {
      const children = applyColumnStateToZqTree(col.children, stateMap);
      if (children.length > 0) {
        result.push({
          ...col,
          children,
        });
      }
      continue;
    }

    if (col?.type === 'selection' || col?.type === 'index') {
      result.push(col);
      continue;
    }

    const key = col.key || col.dataKey || col.prop;
    const state = stateMap.get(key);
    if (state && !state.visible) continue;

    result.push({
      ...col,
      fixed: state?.fixed ?? col.fixed,
    });
  }

  return result;
}

