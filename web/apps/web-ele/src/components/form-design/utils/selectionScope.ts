import type { DeptTreeNode } from '#/api/core/dept';

import { getDeptUsersApi } from '#/api/core/dept';

export type SelectionScopeType =
  | 'all'
  | 'currentDept'
  | 'currentDeptAndChildren'
  | 'custom'
  | 'dept'
  | 'formField';

export interface SelectionScopeConfig {
  type?: SelectionScopeType;
  deptIds?: string[];
  includeChildren?: boolean;
  formField?: string;
}

export interface SelectionScopeContext {
  currentUserDeptId?: string;
  formData?: Record<string, any>;
}

export interface ResolvedSelectionScope {
  mode: 'all' | 'limited';
  deptIds: string[];
  includeChildren: boolean;
}

const EMPTY_LIMITED: ResolvedSelectionScope = {
  mode: 'limited',
  deptIds: [],
  includeChildren: true,
};

function normalizeDeptIds(value: unknown): string[] {
  if (value === null || value === undefined || value === '') {
    return [];
  }
  if (Array.isArray(value)) {
    return value.filter((item) => item !== null && item !== undefined && item !== '');
  }
  return [String(value)];
}

function buildLimitedScope(
  deptIds: string[],
  includeChildren: boolean,
): ResolvedSelectionScope {
  const uniqueIds = [...new Set(deptIds.filter(Boolean))];
  if (uniqueIds.length === 0) {
    return { ...EMPTY_LIMITED, includeChildren };
  }
  return {
    mode: 'limited',
    deptIds: uniqueIds,
    includeChildren,
  };
}

export function resolveSelectionScope(
  config?: SelectionScopeConfig | null,
  ctx: SelectionScopeContext = {},
): ResolvedSelectionScope {
  const type = config?.type || 'all';
  const includeChildren = config?.includeChildren !== false;

  if (type === 'all') {
    return { mode: 'all', deptIds: [], includeChildren: true };
  }

  if (type === 'dept' || type === 'custom') {
    return buildLimitedScope(config?.deptIds || [], includeChildren);
  }

  if (type === 'currentDept') {
    return buildLimitedScope(
      normalizeDeptIds(ctx.currentUserDeptId),
      false,
    );
  }

  if (type === 'currentDeptAndChildren') {
    return buildLimitedScope(
      normalizeDeptIds(ctx.currentUserDeptId),
      true,
    );
  }

  if (type === 'formField') {
    const field = config?.formField;
    if (!field || !ctx.formData) {
      return { ...EMPTY_LIMITED, includeChildren };
    }
    return buildLimitedScope(
      normalizeDeptIds(ctx.formData[field]),
      includeChildren,
    );
  }

  return { mode: 'all', deptIds: [], includeChildren: true };
}

function collectDescendantIds(node: DeptTreeNode): Set<string> {
  const ids = new Set<string>([node.id]);
  if (node.children?.length) {
    for (const child of node.children) {
      for (const id of collectDescendantIds(child)) {
        ids.add(id);
      }
    }
  }
  return ids;
}

function findNodeById(
  nodes: DeptTreeNode[],
  id: string,
): DeptTreeNode | null {
  for (const node of nodes) {
    if (node.id === id) {
      return node;
    }
    if (node.children?.length) {
      const found = findNodeById(node.children, id);
      if (found) {
        return found;
      }
    }
  }
  return null;
}

function cloneSubtree(node: DeptTreeNode): DeptTreeNode {
  return {
    ...node,
    children: node.children?.map((child) => cloneSubtree(child)),
  };
}

export function getAllowedDeptIdSet(
  tree: DeptTreeNode[],
  resolved: ResolvedSelectionScope,
): Set<string> {
  if (resolved.mode === 'all') {
    return new Set();
  }

  const allowed = new Set<string>();
  for (const deptId of resolved.deptIds) {
    const node = findNodeById(tree, deptId);
    if (!node) {
      allowed.add(deptId);
      continue;
    }
    if (resolved.includeChildren) {
      for (const id of collectDescendantIds(node)) {
        allowed.add(id);
      }
    } else {
      allowed.add(deptId);
    }
  }
  return allowed;
}

export function filterDeptTree(
  tree: DeptTreeNode[],
  resolved: ResolvedSelectionScope,
): DeptTreeNode[] {
  if (resolved.mode === 'all') {
    return tree;
  }
  if (resolved.deptIds.length === 0) {
    return [];
  }

  const result: DeptTreeNode[] = [];
  for (const deptId of resolved.deptIds) {
    const node = findNodeById(tree, deptId);
    if (!node) {
      continue;
    }
    if (resolved.includeChildren) {
      result.push(cloneSubtree(node));
    } else {
      result.push({
        ...node,
        children: [],
      });
    }
  }
  return result;
}

export function isDeptInScope(
  deptId: string,
  resolved: ResolvedSelectionScope,
  fullTree: DeptTreeNode[],
): boolean {
  if (resolved.mode === 'all') {
    return true;
  }
  if (!deptId) {
    return false;
  }
  const allowed = getAllowedDeptIdSet(fullTree, resolved);
  return allowed.has(deptId);
}

export function collectDeptSelectorFields(
  items: any[],
  excludeField?: string,
): Array<{ field: string; label: string }> {
  const fields: Array<{ field: string; label: string }> = [];

  function walk(nodes: any[]) {
    for (const item of nodes) {
      if (
        item.type === 'dept-selector' &&
        item.field &&
        item.field !== excludeField
      ) {
        fields.push({
          field: item.field,
          label: item.label || item.field,
        });
      }
      if (item.children?.length) {
        walk(item.children);
      }
      if (item.columns?.length) {
        for (const col of item.columns) {
          if (col.children?.length) {
            walk(col.children);
          }
        }
      }
      if (item.items?.length) {
        for (const sub of item.items) {
          if (sub.children?.length) {
            walk(sub.children);
          }
        }
      }
    }
  }

  walk(items);
  return fields;
}

export async function mergeDeptUsers(
  deptIds: string[],
  includeChildren: boolean,
): Promise<any[]> {
  const uniqueIds = [...new Set(deptIds.filter(Boolean))];
  if (uniqueIds.length === 0) {
    return [];
  }

  const userMap = new Map<string, any>();
  await Promise.all(
    uniqueIds.map(async (deptId) => {
      try {
        const users = await getDeptUsersApi(deptId, {
          include_children: includeChildren,
        });
        const list = Array.isArray(users) ? users : [];
        for (const user of list) {
          if (user?.id && !userMap.has(user.id)) {
            userMap.set(user.id, user);
          }
        }
      } catch (error) {
        console.error(`Failed to load users for dept ${deptId}:`, error);
      }
    }),
  );

  return [...userMap.values()];
}

export function isUserInScope(
  user: { dept_id?: string; deptId?: string },
  resolved: ResolvedSelectionScope,
  fullTree: DeptTreeNode[],
): boolean {
  if (resolved.mode === 'all') {
    return true;
  }
  const deptId = user.dept_id || user.deptId;
  if (!deptId) {
    return false;
  }
  return isDeptInScope(deptId, resolved, fullTree);
}
