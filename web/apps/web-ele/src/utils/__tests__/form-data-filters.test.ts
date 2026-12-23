import { describe, expect, it } from 'vitest';

import {
  areFormDataSourceFilterDepsReady,
  buildFormDataSourceFilterParams,
  getEffectiveFormFilterMode,
  hasFormDataSourceFilters,
} from '../form-data-filters';

describe('form-data-filters advanced', () => {
  it('detects legacy field mapping mode', () => {
    const settings = {
      formFilters: [{ sourceField: 'a', targetField: 'b', filterType: 'eq' as const }],
    };
    expect(getEffectiveFormFilterMode(settings)).toBe('fieldMapping');
    expect(hasFormDataSourceFilters(settings)).toBe(true);
  });

  it('builds conditions mode with fixed value', () => {
    const params = buildFormDataSourceFilterParams(
      {
        formFilterMode: 'conditions',
        formFilterLogic: 'and',
        formFilterConditions: [
          {
            field: 'status',
            operator: 'eq',
            valueSource: 'fixed',
            value: 'active',
          },
        ],
      },
      {},
      { userId: 'u1', deptId: 'd1' },
    );
    expect(params.defaultFiltersConfig).toBeDefined();
    const parsed = JSON.parse(params.defaultFiltersConfig as string);
    expect(parsed.logic).toBe('and');
    expect(parsed.conditions[0]).toEqual({
      field: 'status',
      operator: 'eq',
      value: 'active',
    });
  });

  it('builds conditions mode with current user variable', () => {
    const params = buildFormDataSourceFilterParams(
      {
        formFilterMode: 'conditions',
        formFilterConditions: [
          {
            field: 'owner_id',
            operator: 'eq',
            valueSource: 'variable',
            valueVariable: 'currentUserId',
          },
        ],
      },
      {},
      { userId: 'user-99', deptId: '' },
    );
    const parsed = JSON.parse(params.defaultFiltersConfig as string);
    expect(parsed.conditions[0].value).toBe('user-99');
  });

  it('blocks load when field source is empty', () => {
    const ready = areFormDataSourceFilterDepsReady(
      {
        formFilterMode: 'conditions',
        formFilterConditions: [
          {
            field: 'customer_id',
            operator: 'eq',
            valueSource: 'field',
            sourceField: 'customer',
          },
        ],
      },
      { customer: '' },
    );
    expect(ready).toBe(false);
  });

  it('builds sql mode params', () => {
    const params = buildFormDataSourceFilterParams(
      {
        formFilterMode: 'sql',
        formFilterSql: 'status = 1',
      },
      {},
    );
    expect(params.defaultFilterSql).toBe('status = 1');
  });

  it('detects sql mode without explicit formFilterMode', () => {
    const settings = { formFilterSql: 'status = 1' };
    expect(getEffectiveFormFilterMode(settings)).toBe('sql');
    expect(hasFormDataSourceFilters(settings)).toBe(true);
  });
});
