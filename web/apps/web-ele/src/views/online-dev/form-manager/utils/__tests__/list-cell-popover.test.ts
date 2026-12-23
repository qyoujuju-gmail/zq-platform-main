import { describe, expect, it } from 'vitest';

import {
  arePopoverFieldDepsReady,
  inferPopoverDisplayMode,
  parsePopoverExecuteResult,
} from '../list-cell-popover';

describe('parsePopoverExecuteResult', () => {
  it('parses list array', () => {
    const parsed = parsePopoverExecuteResult(
      [
        { id: 1, name: 'a' },
        { id: 2, name: 'b' },
      ],
      { preferredKind: 'list' },
    );
    expect(parsed.kind).toBe('list');
    expect(parsed.rows).toHaveLength(2);
    expect(parsed.fields.map((f) => f.field)).toEqual(['id', 'name']);
  });

  it('parses paged payload', () => {
    const parsed = parsePopoverExecuteResult(
      {
        items: [{ user_id: 'u1', title: 't1' }],
        total: 42,
        page: 1,
        page_size: 10,
      },
      { preferredKind: 'paged' },
    );
    expect(parsed.kind).toBe('paged');
    expect(parsed.rows).toEqual([{ user_id: 'u1', title: 't1' }]);
    expect(parsed.total).toBe(42);
    expect(parsed.fields.map((f) => f.field)).toEqual(['title', 'user_id']);
  });

  it('parses chart-table header/dataset', () => {
    const parsed = parsePopoverExecuteResult(
      {
        header: ['姓名', '年龄'],
        dataset: [
          ['张三', '18'],
          ['李四', '20'],
        ],
      },
      { preferredKind: 'chart-table' },
    );
    expect(parsed.kind).toBe('chart-table');
    expect(parsed.fields).toEqual([
      { field: '姓名', label: '姓名' },
      { field: '年龄', label: '年龄' },
    ]);
    expect(parsed.rows).toEqual([
      { 姓名: '张三', 年龄: '18' },
      { 姓名: '李四', 年龄: '20' },
    ]);
  });

  it('parses object and value', () => {
    expect(
      parsePopoverExecuteResult({ name: 'n1', age: 1 }, { preferredKind: 'object' }),
    ).toMatchObject({
      kind: 'object',
      rows: [{ name: 'n1', age: 1 }],
    });

    expect(parsePopoverExecuteResult('hello', { preferredKind: 'value' })).toEqual(
      {
        kind: 'value',
        rows: [],
        fields: [],
        scalar: 'hello',
      },
    );
  });

  it('treats null as empty object when preferred object', () => {
    expect(
      parsePopoverExecuteResult({ data: null }, { preferredKind: 'object' }),
    ).toEqual({ kind: 'object', rows: [], fields: [] });
  });

  it('keeps object with nested items as object when preferred', () => {
    const payload = {
      id: 1,
      name: 'order',
      items: [{ sku: 'a' }, { sku: 'b' }],
    };
    const parsed = parsePopoverExecuteResult(payload, {
      preferredKind: 'object',
    });
    expect(parsed.kind).toBe('object');
    expect(parsed.rows).toEqual([payload]);
    // items 在 META_KEYS 中，默认字段探测会忽略，但行数据完整保留
    expect(parsed.fields.map((f) => f.field)).toEqual(['id', 'name']);
    expect(parsed.rows[0]?.items).toEqual([{ sku: 'a' }, { sku: 'b' }]);
  });

  it('flattens tree children', () => {
    const parsed = parsePopoverExecuteResult(
      [
        {
          id: 1,
          name: 'root',
          children: [{ id: 2, name: 'child' }],
        },
      ],
      { preferredKind: 'tree' },
    );
    expect(parsed.kind).toBe('tree');
    expect(parsed.rows).toEqual([
      { id: 1, name: 'root' },
      { id: 2, name: 'child' },
    ]);
  });

  it('applies field mapping labels', () => {
    const parsed = parsePopoverExecuteResult([{ user_id: '1' }], {
      preferredKind: 'list',
      fieldMapping: { user_id: '用户ID' },
    });
    expect(parsed.fields).toEqual([{ field: 'user_id', label: '用户ID' }]);
  });
});

describe('inferPopoverDisplayMode', () => {
  it('uses configured mode when not auto', () => {
    expect(
      inferPopoverDisplayMode(
        { kind: 'list', rows: [{ a: 1 }, { a: 2 }], fields: [] },
        'descriptions',
      ),
    ).toBe('descriptions');
  });

  it('value kind overrides configured table/descriptions', () => {
    expect(
      inferPopoverDisplayMode(
        { kind: 'value', rows: [], fields: [], scalar: 1 },
        'table',
      ),
    ).toBe('value');
  });

  it('auto picks by result shape', () => {
    expect(
      inferPopoverDisplayMode({
        kind: 'value',
        rows: [],
        fields: [],
        scalar: 1,
      }),
    ).toBe('value');
    expect(
      inferPopoverDisplayMode({
        kind: 'object',
        rows: [{ a: 1 }],
        fields: [],
      }),
    ).toBe('descriptions');
    expect(
      inferPopoverDisplayMode({
        kind: 'chart-table',
        rows: [{ a: 1 }, { a: 2 }],
        fields: [],
      }),
    ).toBe('table');
  });
});

describe('unwrap execute envelope', () => {
  it('unwraps { data: list }', () => {
    const parsed = parsePopoverExecuteResult(
      { data: [{ id: 1 }, { id: 2 }] },
      { preferredKind: 'list' },
    );
    expect(parsed.kind).toBe('list');
    expect(parsed.rows).toHaveLength(2);
  });

  it('unwraps { data: paged }', () => {
    const parsed = parsePopoverExecuteResult(
      {
        data: {
          items: [{ id: 1 }],
          total: 9,
          page: 1,
          page_size: 10,
        },
      },
      { preferredKind: 'paged' },
    );
    expect(parsed.kind).toBe('paged');
    expect(parsed.total).toBe(9);
    expect(parsed.rows).toEqual([{ id: 1 }]);
  });

  it('unwraps { data: chart-table }', () => {
    const parsed = parsePopoverExecuteResult(
      {
        data: {
          header: ['A', 'B'],
          dataset: [['1', '2']],
        },
      },
      { preferredKind: 'chart-table' },
    );
    expect(parsed.kind).toBe('chart-table');
    expect(parsed.rows).toEqual([{ A: '1', B: '2' }]);
  });

  it('unwraps { data: scalar } for value', () => {
    expect(
      parsePopoverExecuteResult({ data: 42 }, { preferredKind: 'value' }),
    ).toEqual({
      kind: 'value',
      rows: [],
      fields: [],
      scalar: 42,
    });
  });

  it('unwraps { code, data } envelope', () => {
    const parsed = parsePopoverExecuteResult(
      { code: 0, message: 'ok', data: [{ id: 1 }] },
      { preferredKind: 'list' },
    );
    expect(parsed.kind).toBe('list');
    expect(parsed.rows).toEqual([{ id: 1 }]);
  });
});

describe('arePopoverFieldDepsReady', () => {
  it('requires field params', () => {
    expect(
      arePopoverFieldDepsReady(
        [
          {
            name: 'uid',
            valueSource: 'field',
            required: true,
            sourceField: 'user_id',
          },
        ],
        { user_id: '' },
      ),
    ).toBe(false);
    expect(
      arePopoverFieldDepsReady(
        [
          {
            name: 'uid',
            valueSource: 'field',
            required: true,
            sourceField: 'user_id',
          },
        ],
        { user_id: 'u1' },
      ),
    ).toBe(true);
  });

  it('requires fixed params when no default', () => {
    expect(
      arePopoverFieldDepsReady(
        [
          {
            name: 'status',
            valueSource: 'fixed',
            required: true,
            fixedValue: '',
          },
        ],
        {},
      ),
    ).toBe(false);
    expect(
      arePopoverFieldDepsReady(
        [
          {
            name: 'status',
            valueSource: 'fixed',
            required: true,
            fixedValue: 'ok',
          },
        ],
        {},
      ),
    ).toBe(true);
  });
});
