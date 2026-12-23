const PLACEHOLDER_RE = /\{\{([\s\S]*?)\}\}/g;

function getPathValue(obj: Record<string, any>, path: string) {
  const parts = path.split('.');
  let current: any = obj;
  for (const part of parts) {
    if (current == null) return undefined;
    current = current[part];
  }
  return current;
}

function formatTemplateValue(value: any) {
  if (value === null || value === undefined) return '';
  if (typeof value === 'object') return JSON.stringify(value);
  return String(value);
}

function parseTemplateLiteral(raw: string) {
  const text = raw.trim();
  if (
    (text.startsWith("'") && text.endsWith("'")) ||
    (text.startsWith('"') && text.endsWith('"'))
  ) {
    return text.slice(1, -1);
  }
  if (text === 'null') return null;
  if (text === 'undefined') return undefined;
  if (text === 'true') return true;
  if (text === 'false') return false;
  const num = Number(text);
  if (!Number.isNaN(num) && text !== '') return num;
  return text;
}

function isEmptyTemplateValue(value: any) {
  return value === null || value === undefined || value === '';
}

function evaluateTemplateExpression(
  expression: string,
  model: Record<string, any>,
  root: Record<string, any>,
) {
  const expr = expression.trim();
  if (!expr) return '';

  const simpleMatch = expr.match(/^(model|\$root)\.([a-zA-Z0-9_.[\]]+)$/);
  if (simpleMatch) {
    const source = simpleMatch[1] === '$root' ? root : model;
    return formatTemplateValue(getPathValue(source, simpleMatch[2]!));
  }

  const fallbackMatch = expr.match(
    /^(model|\$root)\.([a-zA-Z0-9_.[\]]+)\s*(\|\||\?\?)\s*(.+)$/,
  );
  if (fallbackMatch) {
    const source = fallbackMatch[1] === '$root' ? root : model;
    const value = getPathValue(source, fallbackMatch[2]!);
    const operator = fallbackMatch[3];
    const fallback = parseTemplateLiteral(fallbackMatch[4]!);
    if (operator === '??') {
      return formatTemplateValue(
        value === null || value === undefined ? fallback : value,
      );
    }
    return formatTemplateValue(
      isEmptyTemplateValue(value) ? fallback : value,
    );
  }

  return `{{ ${expr} }}`;
}

/** 从模板中提取 model 字段依赖（不含 $root） */
export function extractBlockTemplateDeps(html: string): string[] {
  if (!html?.trim()) return [];
  const deps = new Set<string>();
  for (const match of html.matchAll(PLACEHOLDER_RE)) {
    const expression = match[1] || '';
    const modelRefRe = /model\.([a-zA-Z0-9_]+)/g;
    let fieldMatch: RegExpExecArray | null;
    while ((fieldMatch = modelRefRe.exec(expression)) !== null) {
      deps.add(fieldMatch[1]!);
    }
  }
  return [...deps];
}

/** 从 updated/mounted 脚本提取 model.xxx / $getValue('xxx') 依赖 */
export function extractScriptModelDeps(script: string): string[] {
  if (!script?.trim()) return [];
  const deps = new Set<string>();
  const modelRefRe = /(?:model|\$root)\.([A-Za-z_][\w]*)/g;
  let match: RegExpExecArray | null;
  while ((match = modelRefRe.exec(script)) !== null) {
    deps.add(match[1]!);
  }
  const getValueRe = /\$getValue\(\s*['"]([^.'"]+)['"]\s*\)/g;
  while ((match = getValueRe.exec(script)) !== null) {
    deps.add(match[1]!);
  }
  return [...deps];
}

/**
 * 双花括号模板：{{ model.field }} / {{ $root.field }}
 * 支持 {{ model.field || '默认值' }} / {{ model.field ?? '默认值' }}
 */
export function renderBlockTemplate(
  html: string,
  model: Record<string, any>,
  rootModel?: Record<string, any>,
): string {
  if (!html?.trim()) return '';
  const root = rootModel || model;
  return html.replace(PLACEHOLDER_RE, (_match, expression: string) =>
    evaluateTemplateExpression(expression, model, root),
  );
}

export { getPathValue };
