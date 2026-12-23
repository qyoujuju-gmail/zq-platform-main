import { describe, expect, it } from 'vitest';

import { normalizeSchemaRules } from '../formItemRules';

describe('normalizeSchemaRules', () => {
  it('converts string pattern to RegExp', () => {
    const rules = normalizeSchemaRules(
      [{ pattern: '^1[3-9]\\d{9}$', message: '手机号不正确' }],
      { type: 'input', label: '电话' },
    );
    expect(rules).toHaveLength(1);
    expect(rules[0]?.pattern).toBeInstanceOf(RegExp);
    expect((rules[0]?.pattern as RegExp).test('13800138000')).toBe(true);
    expect((rules[0]?.pattern as RegExp).test('12345')).toBe(false);
  });

  it('keeps required rule with message', () => {
    const rules = normalizeSchemaRules(
      [{ required: true, message: '请输入学号' }],
      { type: 'input', label: '学号' },
    );
    expect(rules[0]).toMatchObject({
      required: true,
      message: '请输入学号',
      trigger: 'blur',
    });
  });
});
