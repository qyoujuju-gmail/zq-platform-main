import { describe, expect, it } from 'vitest';

import {
  applyFieldMappingOptions,
  buildDesignTimeDataSourceParams,
  buildProbeDataSourceParams,
  buildRuntimeDataSourceParams,
  extractFieldsFromSqlSelect,
  extractListRows,
  inferFieldOptionsFromRows,
  mergeTableSelectorFieldOptions,
} from '../table-selector-field-probe';

describe('table-selector-field-probe', () => {
  it('builds design-time params from fixed values and defaults', () => {
    const params = buildDesignTimeDataSourceParams([
      {
        name: 'status',
        valueSource: 'fixed',
        fixedValue: '1',
      },
      {
        name: 'limit',
        valueSource: 'field',
        sourceField: 'count',
        default: 10,
      },
    ]);
    expect(params).toEqual({ status: '1', limit: 10 });
  });

  it('builds probe params with placeholders for required field bindings', () => {
    const params = buildProbeDataSourceParams([
      {
        name: 'user_id',
        valueSource: 'field',
        sourceField: 'sys_creator_id',
        required: true,
        type: 'string',
      },
      {
        name: 'status',
        valueSource: 'fixed',
        fixedValue: '1',
      },
      {
        name: 'optional_id',
        valueSource: 'field',
        sourceField: 'id',
        required: false,
      },
    ]);
    expect(params).toEqual({
      status: '1',
      user_id: '__probe__',
    });
  });

  it('prefers probe sample overrides over placeholders', () => {
    const params = buildProbeDataSourceParams(
      [
        {
          name: 'user_id',
          valueSource: 'field',
          sourceField: 'sys_creator_id',
          required: true,
          type: 'string',
        },
      ],
      { user_id: 'u-real' },
    );
    expect(params).toEqual({ user_id: 'u-real' });
  });

  it('extracts fields from SQL select list', () => {
    expect(
      extractFieldsFromSqlSelect(
        'SELECT u.id, u.username AS name, u.email FROM users u WHERE u.id = :user_id',
      ),
    ).toEqual([
      { field: 'id', label: 'id' },
      { field: 'name', label: 'name' },
      { field: 'email', label: 'email' },
    ]);
    expect(extractFieldsFromSqlSelect('SELECT * FROM users')).toEqual([]);
  });
  it('extracts list rows from common response shapes', () => {
    expect(extractListRows([{ id: 1 }])).toEqual([{ id: 1 }]);
    expect(extractListRows({ items: [{ id: 2 }] })).toEqual([{ id: 2 }]);
    expect(extractListRows({ data: [{ id: 3 }] })).toEqual([{ id: 3 }]);
  });

  it('infers fields from sample rows with mapping labels', () => {
    const fields = inferFieldOptionsFromRows(
      [{ id: 1, name: 'A' }, { id: 2, code: 'B' }],
      { id: '编号', name: '名称' },
    );
    expect(fields).toEqual([
      { field: 'code', label: 'code' },
      { field: 'id', label: '编号' },
      { field: 'name', label: '名称' },
    ]);
  });

  it('merges field options without duplicates', () => {
    const merged = mergeTableSelectorFieldOptions(
      [{ field: 'id', label: 'ID' }],
      [{ field: 'name', label: '名称' }, { field: 'id', label: '编号' }],
    );
    expect(merged).toEqual([
      { field: 'id', label: 'ID' },
      { field: 'name', label: '名称' },
    ]);
  });

  it('adds field_mapping keys even when sample rows are empty', () => {
    const fields = applyFieldMappingOptions([], {
      id: '编号',
      name: '名称',
    });
    expect(fields).toEqual([
      { field: 'id', label: '编号' },
      { field: 'name', label: '名称' },
    ]);
  });

  it('builds runtime params with field and search bindings', () => {
    const params = buildRuntimeDataSourceParams(
      [
        { name: 'status', valueSource: 'fixed', fixedValue: '1' },
        { name: 'owner', valueSource: 'field', sourceField: 'user_id' },
        { name: 'keyword', valueSource: 'search' },
      ],
      { user_id: 'u1' },
      'abc',
    );
    expect(params).toEqual({
      status: '1',
      owner: 'u1',
      keyword: 'abc',
    });
  });
});
