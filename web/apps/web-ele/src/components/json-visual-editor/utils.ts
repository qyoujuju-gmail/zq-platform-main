import type { JsonVisualTreeNode, JsonVisualValueType } from './types';

let nodeSeq = 0;

export function createNodeId(): string {
  nodeSeq += 1;
  return `jv_${Date.now().toString(36)}_${nodeSeq.toString(36)}`;
}

export function createEmptyNode(
  type: JsonVisualValueType = 'string',
  key?: string,
): JsonVisualTreeNode {
  const node: JsonVisualTreeNode = {
    id: createNodeId(),
    key,
    type,
  };

  if (type === 'object' || type === 'array') {
    node.children = [];
  } else if (type === 'boolean') {
    node.value = false;
  } else if (type === 'number') {
    node.value = 0;
  } else if (type === 'null') {
    node.value = null;
  } else {
    node.value = '';
  }

  return node;
}

export function detectValueType(value: unknown): JsonVisualValueType {
  if (value === null) return 'null';
  if (Array.isArray(value)) return 'array';
  if (typeof value === 'object') return 'object';
  if (typeof value === 'boolean') return 'boolean';
  if (typeof value === 'number') return 'number';
  return 'string';
}

/** 将任意 JSON 转为可视化树（根节点始终存在） */
export function valueToTree(value: unknown, key?: string): JsonVisualTreeNode {
  if (value === undefined) {
    return createEmptyNode('object', key);
  }

  if (value === null) {
    return {
      id: createNodeId(),
      key,
      type: 'null',
      value: null,
    };
  }

  if (Array.isArray(value)) {
    return {
      id: createNodeId(),
      key,
      type: 'array',
      children: value.map((item) => valueToTree(item)),
    };
  }

  if (typeof value === 'object') {
    return {
      id: createNodeId(),
      key,
      type: 'object',
      children: Object.entries(value as Record<string, unknown>).map(
        ([childKey, childValue]) => valueToTree(childValue, childKey),
      ),
    };
  }

  if (typeof value === 'boolean') {
    return {
      id: createNodeId(),
      key,
      type: 'boolean',
      value,
    };
  }

  if (typeof value === 'number') {
    return {
      id: createNodeId(),
      key,
      type: 'number',
      value: Number.isFinite(value) ? value : 0,
    };
  }

  return {
    id: createNodeId(),
    key,
    type: 'string',
    value: String(value),
  };
}

/** 将可视化树还原为 JSON 值 */
export function treeToValue(node: JsonVisualTreeNode): unknown {
  switch (node.type) {
    case 'null':
      return null;
    case 'boolean':
      return Boolean(node.value);
    case 'number': {
      if (typeof node.value === 'number' && Number.isFinite(node.value)) {
        return node.value;
      }
      const parsed = Number(node.value);
      return Number.isFinite(parsed) ? parsed : 0;
    }
    case 'string':
      return node.value == null ? '' : String(node.value);
    case 'array':
      return (node.children || []).map((child) => treeToValue(child));
    case 'object': {
      const result: Record<string, unknown> = {};
      for (const child of node.children || []) {
        const childKey = (child.key ?? '').trim();
        if (!childKey) continue;
        result[childKey] = treeToValue(child);
      }
      return result;
    }
    default:
      return null;
  }
}

/** 切换节点类型时保留可兼容的数据 */
export function applyNodeType(
  node: JsonVisualTreeNode,
  nextType: JsonVisualValueType,
): void {
  if (node.type === nextType) return;

  const prevValue = treeToValue(node);
  node.type = nextType;
  delete node.value;
  delete node.children;

  if (nextType === 'object') {
    if (
      prevValue &&
      typeof prevValue === 'object' &&
      !Array.isArray(prevValue)
    ) {
      node.children = Object.entries(prevValue as Record<string, unknown>).map(
        ([k, v]) => valueToTree(v, k),
      );
    } else if (Array.isArray(prevValue)) {
      node.children = prevValue.map((item, index) =>
        valueToTree(item, String(index)),
      );
    } else {
      node.children = [];
    }
    return;
  }

  if (nextType === 'array') {
    if (Array.isArray(prevValue)) {
      node.children = prevValue.map((item) => valueToTree(item));
    } else if (prevValue && typeof prevValue === 'object') {
      node.children = Object.values(prevValue as Record<string, unknown>).map(
        (item) => valueToTree(item),
      );
    } else if (prevValue !== undefined && prevValue !== null) {
      node.children = [valueToTree(prevValue)];
    } else {
      node.children = [];
    }
    return;
  }

  if (nextType === 'null') {
    node.value = null;
    return;
  }

  if (nextType === 'boolean') {
    node.value = Boolean(prevValue);
    return;
  }

  if (nextType === 'number') {
    const n = Number(prevValue);
    node.value = Number.isFinite(n) ? n : 0;
    return;
  }

  if (prevValue === null || prevValue === undefined) {
    node.value = '';
  } else if (typeof prevValue === 'object') {
    node.value = JSON.stringify(prevValue);
  } else {
    node.value = String(prevValue);
  }
}

export function isPlainObject(value: unknown): value is Record<string, unknown> {
  return Boolean(value) && typeof value === 'object' && !Array.isArray(value);
}

/** 深拷贝 JSON 值；undefined 按 null 处理，避免 JSON.stringify(undefined) 得到非字符串 */
export function deepCloneJson<T>(value: T): T {
  if (value === undefined) {
    return null as T;
  }
  return JSON.parse(JSON.stringify(value)) as T;
}

/** 语义相等比较（基于 JSON 序列化） */
export function isJsonEqual(a: unknown, b: unknown): boolean {
  try {
    return JSON.stringify(a) === JSON.stringify(b);
  } catch {
    return false;
  }
}

export function safeParseJson(text: string): {
  ok: true;
  value: unknown;
} | {
  ok: false;
  error: string;
} {
  try {
    return { ok: true, value: JSON.parse(text) as unknown };
  } catch (error: any) {
    return {
      ok: false,
      error: error?.message || 'Invalid JSON',
    };
  }
}

export function stringifyJson(value: unknown, indent = 2): string {
  try {
    return JSON.stringify(value, null, indent) ?? 'null';
  } catch {
    return 'null';
  }
}
