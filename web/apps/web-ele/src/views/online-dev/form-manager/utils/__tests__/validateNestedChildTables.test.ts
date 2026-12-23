import { beforeAll, describe, expect, it, vi } from 'vitest';

vi.mock('@vben/locales', () => ({
  $t: (key: string, params?: Record<string, unknown>) =>
    params ? `${key}:${JSON.stringify(params)}` : key,
}));

describe('validateNestedChildTables', () => {
  let validateNestedChildTables: typeof import('../validateNestedChildTables').validateNestedChildTables;

  beforeAll(async () => {
    ({ validateNestedChildTables } = await import('../validateNestedChildTables'));
  });

  const tableConfigs = [
    {
      type: 'main',
      tableName: 'orders',
      fields: [{ name: 'id', isPrimaryKey: true }],
      pkStrategy: 'auto_uuid',
    },
    {
      type: 'sub',
      tableName: 'order_lines',
      fields: [
        { name: 'id', isPrimaryKey: true },
        { name: 'order_id' },
      ],
      pkStrategy: 'auto_uuid',
    },
    {
      type: 'sub',
      tableName: 'line_details',
      fields: [
        { name: 'id', isPrimaryKey: true },
        { name: 'order_id' },
        { name: 'line_id' },
      ],
      pkStrategy: 'auto_uuid',
    },
  ];

  it('accepts valid nested child config', () => {
    const items = [
      {
        type: 'sub-table',
        field: 'order_lines',
        label: '明细',
        props: {
          nestedChildTables: [
            {
              id: '1',
              childTable: 'line_details',
              parentFkField: 'line_id',
              buttonText: '明细行',
            },
          ],
        },
        children: [],
      },
      {
        type: 'sub-table',
        field: 'line_details',
        label: '孙表',
        props: { nestHostOnly: true },
        children: [
          { field: 'name', type: 'input' },
          { field: 'line_id', type: 'input' },
        ],
      },
    ];
    const errors = validateNestedChildTables(items, tableConfigs);
    expect(errors.filter((e) => e.type === 'error')).toHaveLength(0);
    expect(errors.filter((e) => e.type === 'warning')).toHaveLength(0);
  });

  it('warns when nested child is not nestHostOnly', () => {
    const items = [
      {
        type: 'sub-table',
        field: 'order_lines',
        props: {
          nestedChildTables: [
            {
              id: '1',
              childTable: 'line_details',
              parentFkField: 'line_id',
              buttonText: 'x',
            },
          ],
        },
      },
      {
        type: 'sub-table',
        field: 'line_details',
        props: {},
        children: [{ field: 'line_id', type: 'input' }],
      },
    ];
    const errors = validateNestedChildTables(items, tableConfigs);
    expect(
      errors.some(
        (e) =>
          e.type === 'warning' &&
          e.message.includes('nestedChildMissingNestHostOnly'),
      ),
    ).toBe(true);
  });

  it('errors when same child nested under multiple parents', () => {
    const items = [
      {
        type: 'sub-table',
        field: 'order_lines',
        props: {
          nestedChildTables: [
            {
              id: '1',
              childTable: 'line_details',
              parentFkField: 'line_id',
              buttonText: 'x',
            },
          ],
        },
      },
      {
        type: 'sub-table',
        field: 'order_extras',
        props: {
          nestedChildTables: [
            {
              id: '2',
              childTable: 'line_details',
              parentFkField: 'line_id',
              buttonText: 'y',
            },
          ],
        },
      },
      {
        type: 'sub-table',
        field: 'line_details',
        props: { nestHostOnly: true },
        children: [{ field: 'line_id', type: 'input' }],
      },
    ];
    const configs = [
      ...tableConfigs,
      {
        type: 'sub',
        tableName: 'order_extras',
        fields: [{ name: 'id', isPrimaryKey: true }],
        pkStrategy: 'auto_uuid',
      },
    ];
    const errors = validateNestedChildTables(items, configs);
    expect(
      errors.some(
        (e) => e.type === 'error' && e.message.includes('nestedChildSharedHost'),
      ),
    ).toBe(true);
  });

  it('warns when parent FK is missing from child schema children', () => {
    const items = [
      {
        type: 'sub-table',
        field: 'order_lines',
        props: {
          nestedChildTables: [
            {
              id: '1',
              childTable: 'line_details',
              parentFkField: 'line_id',
              buttonText: '明细行',
            },
          ],
        },
        children: [],
      },
      {
        type: 'sub-table',
        field: 'line_details',
        props: { nestHostOnly: true },
        children: [{ field: 'name', type: 'input' }],
      },
    ];
    const errors = validateNestedChildTables(items, tableConfigs);
    expect(errors.filter((e) => e.type === 'error')).toHaveLength(0);
    expect(errors.some((e) => e.type === 'warning')).toBe(true);
  });

  it('errors when child schema missing', () => {
    const items = [
      {
        type: 'sub-table',
        field: 'order_lines',
        props: {
          nestedChildTables: [
            {
              id: '1',
              childTable: 'line_details',
              parentFkField: 'line_id',
              buttonText: 'x',
            },
          ],
        },
      },
    ];
    const errors = validateNestedChildTables(items, tableConfigs);
    expect(errors.some((e) => e.type === 'error')).toBe(true);
  });

  it('errors when parent pkStrategy is not auto_uuid', () => {
    const configs = tableConfigs.map((t) =>
      t.tableName === 'order_lines' ? { ...t, pkStrategy: 'db_default' } : t,
    );
    const items = [
      {
        type: 'sub-table',
        field: 'order_lines',
        props: {
          nestedChildTables: [
            {
              id: '1',
              childTable: 'line_details',
              parentFkField: 'line_id',
              buttonText: 'x',
            },
          ],
        },
      },
      {
        type: 'sub-table',
        field: 'line_details',
        props: { nestHostOnly: true },
        children: [{ field: 'line_id', type: 'input' }],
      },
    ];
    const errors = validateNestedChildTables(items, configs);
    expect(errors.some((e) => e.type === 'error')).toBe(true);
  });

  it('errors on depth > 1', () => {
    const items = [
      {
        type: 'sub-table',
        field: 'order_lines',
        props: {
          nestedChildTables: [
            {
              id: '1',
              childTable: 'line_details',
              parentFkField: 'line_id',
              buttonText: 'x',
            },
          ],
        },
      },
      {
        type: 'sub-table',
        field: 'line_details',
        props: {
          nestHostOnly: true,
          nestedChildTables: [
            {
              id: '2',
              childTable: 'order_lines',
              parentFkField: 'order_id',
              buttonText: 'bad',
            },
          ],
        },
        children: [{ field: 'line_id', type: 'input' }],
      },
    ];
    const errors = validateNestedChildTables(items, tableConfigs);
    expect(
      errors.some((e) => e.message.includes('line_details') || e.type === 'error'),
    ).toBe(true);
  });
});
