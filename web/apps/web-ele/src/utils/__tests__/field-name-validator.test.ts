import { describe, expect, it } from 'vitest';

import { validateTableNameCode } from '#/utils/field-name-validator';

describe('validateTableNameCode', () => {
  it('accepts valid table names', () => {
    expect(validateTableNameCode('employee')).toEqual({ valid: true });
    expect(validateTableNameCode('order_info')).toEqual({ valid: true });
    expect(validateTableNameCode('_temp_table')).toEqual({ valid: true });
  });

  it('rejects empty names', () => {
    expect(validateTableNameCode('')).toEqual({
      valid: false,
      errorKey: 'tableNameRequired',
    });
    expect(validateTableNameCode('   ')).toEqual({
      valid: false,
      errorKey: 'tableNameRequired',
    });
  });

  it('rejects invalid formats', () => {
    expect(validateTableNameCode('My-Table')).toEqual({
      valid: false,
      errorKey: 'tableNameInvalidFormat',
    });
    expect(validateTableNameCode('123table')).toEqual({
      valid: false,
      errorKey: 'tableNameInvalidFormat',
    });
    expect(validateTableNameCode('表名')).toEqual({
      valid: false,
      errorKey: 'tableNameInvalidFormat',
    });
  });
});
