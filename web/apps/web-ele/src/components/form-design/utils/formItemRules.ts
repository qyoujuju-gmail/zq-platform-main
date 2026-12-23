/** 将 FormItemSchema.rules 转为 Element Plus ElFormItem rules */
export function normalizeSchemaRules(
  schemaRules: unknown[] | undefined,
  item?: { label?: string; type?: string },
): Record<string, unknown>[] {
  if (!Array.isArray(schemaRules) || schemaRules.length === 0) {
    return [];
  }

  const inputTypes = new Set([
    'input',
    'input-number',
    'textarea',
    'money-input',
    'code-editor',
    'zq-mark',
  ]);
  const defaultTrigger = inputTypes.has(item?.type || '')
    ? 'blur'
    : ['change', 'blur'];

  return schemaRules
    .filter((rule): rule is Record<string, unknown> => !!rule && typeof rule === 'object')
    .map((rule) => {
      const normalized: Record<string, unknown> = { ...rule };

      if (!normalized.trigger) {
        normalized.trigger = normalized.required ? defaultTrigger : defaultTrigger;
      }

      if (typeof normalized.pattern === 'string') {
        try {
          const match = normalized.pattern.match(/^\/(.+)\/([gim]*)$/);
          normalized.pattern = match
            ? new RegExp(match[1]!, match[2])
            : new RegExp(normalized.pattern);
        } catch {
          console.error('Invalid regex in rules:', normalized.pattern);
          delete normalized.pattern;
        }
      }

      return normalized;
    });
}
