export function extractPythonCodeFromText(text: string): string {
  const trimmed = text?.trim();
  if (!trimmed) return '';
  const fence = trimmed.match(/```(?:python|py)?\s*([\s\S]*?)```/i);
  return fence ? fence[1].trim() : trimmed;
}

const FORBIDDEN_MARKERS = [
  'import os',
  'import sys',
  'import subprocess',
  'from os',
  'from sys',
  'open(',
  'eval(',
  'exec(',
  'compile(',
];

const DUNDER_ATTR_PATTERN = /\.__[a-zA-Z_][\w]*__|\['__[\w]+__'\]|\["__[\w]+__"\]/;

/** 与后端 validate_workflow_python_code 保持一致 */
export function validateWorkflowPythonCode(code: string): string | null {
  if (!code?.trim()) {
    return '代码不能为空';
  }

  const lowered = code.toLowerCase();
  for (const marker of FORBIDDEN_MARKERS) {
    if (lowered.includes(marker)) {
      return `代码包含禁止的操作: ${marker}`;
    }
  }

  for (const line of code.split('\n')) {
    const stripped = line.trim();
    if (
      stripped.startsWith('import ') &&
      !/^import\s+(json|re|math)\b/.test(stripped)
    ) {
      return `不允许的 import: ${stripped}`;
    }
    if (
      stripped.startsWith('from ') &&
      !/^from\s+(json|re|math)\b/.test(stripped)
    ) {
      return `不允许的 from import: ${stripped}`;
    }
  }

  if (DUNDER_ATTR_PATTERN.test(code)) {
    return '不允许访问 __xxx__ 属性';
  }

  return null;
}

/** 与后端 is_valid_workflow_python_code 保持一致 */
export function isValidWorkflowPythonCode(code: string): boolean {
  return validateWorkflowPythonCode(code) === null;
}

/** 读取指定上游节点输出，优先 _node_{nodeId}，否则回退顶层变量 */
export function buildUpstreamVariableAccessSnippet(nodeId: string, key: string): string {
  return `upstream("${nodeId}", "${key}")`;
}

/** 解析测试 mock 默认值（字面量 / JSON / 模板占位） */
export function parseMockDefaultValue(raw: string): unknown {
  const text = raw.trim();
  if (!text) return '';
  if (text === 'true') return true;
  if (text === 'false') return false;
  if (text === 'null') return null;
  if (/^-?\d+$/.test(text)) return Number(text);
  if (/^-?\d+\.\d+$/.test(text)) return Number(text);
  if (
    (text.startsWith('[') && text.endsWith(']')) ||
    (text.startsWith('{') && text.endsWith('}'))
  ) {
    try {
      return JSON.parse(text);
    } catch {
      return text;
    }
  }
  return text;
}

/** 将 {{nodeId.key}} 模板默认值转为测试 mock 结构 */
export function applyTemplateDefaultToMock(
  target: Record<string, unknown>,
  template: string,
): void {
  const match = template.trim().match(/^\{\{\s*([^}]+)\s*\}\}$/);
  if (!match) return;

  const ref = match[1]?.trim() || '';
  const dotIndex = ref.indexOf('.');
  if (dotIndex <= 0) return;

  const nodeId = ref.slice(0, dotIndex).trim();
  const key = ref.slice(dotIndex + 1).trim();
  if (!nodeId || !key) return;

  const nodeKey = `_node_${nodeId}`;
  const nodeBucket =
    target[nodeKey] && typeof target[nodeKey] === 'object'
      ? (target[nodeKey] as Record<string, unknown>)
      : {};
  if (!(nodeKey in target)) {
    target[nodeKey] = nodeBucket;
  }
  if (nodeBucket[key] === undefined) {
    nodeBucket[key] = `mock_${key}`;
  }
}

export function buildCodeNodeMockVariables(
  inputs: Array<{ variable?: string; default_value?: string }>,
): Record<string, unknown> {
  const result: Record<string, unknown> = {};

  inputs.forEach((item) => {
    const variable = item.variable?.trim();
    const raw = (item.default_value ?? '').trim();
    if (!variable || !raw) return;

    if (raw.startsWith('{{')) {
      applyTemplateDefaultToMock(result, raw);
      return;
    }

    result[variable] = parseMockDefaultValue(raw);
  });

  return result;
}
