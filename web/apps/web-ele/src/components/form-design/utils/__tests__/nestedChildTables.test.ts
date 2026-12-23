import { describe, expect, it } from 'vitest';

import {
  cascadeNestedChildrenAfterParentReplace,
  collectParentRowKeys,
  createNestedChildTableConfig,
  filterNestedChildRows,
  filterOrphanNestedChildRows,
  filterRowsWithParentFk,
  findSubTableSchema,
  getParentRowKey,
  mergeNestedChildRows,
  normalizeNestedChildTables,
  remapNestedChildParentKeys,
  removeNestedChildRowsForParent,
  resolvePkFieldFromSubTableItem,
} from '../nestedChildTables';

describe('nestedChildTables', () => {
  it('normalizes nested child configs with stable ids', () => {
    const raw = [
      { childTable: ' aa ', parentFkField: ' a_id ', buttonText: '明细' },
    ];
    const list1 = normalizeNestedChildTables(raw);
    const list2 = normalizeNestedChildTables(raw);
    expect(list1).toHaveLength(1);
    expect(list1[0]!.childTable).toBe('aa');
    expect(list1[0]!.parentFkField).toBe('a_id');
    expect(list1[0]!.id).toBe(list2[0]!.id);
    expect(list1[0]!.dialogWidth).toBe('860px');
    expect(list1[0]!.dialogDraggable).toBe(true);
  });

  it('creates config with id and dialog defaults', () => {
    const cfg = createNestedChildTableConfig({ childTable: 'lines' });
    expect(cfg.childTable).toBe('lines');
    expect(cfg.id).toBeTruthy();
    expect(cfg.dialogWidth).toBe('860px');
    expect(cfg.dialogContentHeight).toBe('480px');
    expect(cfg.dialogFullscreen).toBe(false);
  });

  it('finds nested sub-table schema in grid', () => {
    const items = [
      {
        type: 'grid',
        columns: [
          {
            children: [
              { type: 'sub-table', field: 'aa', children: [{ field: 'name' }] },
            ],
          },
        ],
      },
    ];
    const found = findSubTableSchema(items, 'aa');
    expect(found?.field).toBe('aa');
    expect(found?.children).toHaveLength(1);
  });

  it('filters / merges / removes nested rows by parent key', () => {
    const all = [
      { id: '1', a_id: 'A1', name: 'x' },
      { id: '2', a_id: 'A2', name: 'y' },
      { id: '3', a_id: 'A1', name: 'z' },
    ];
    expect(filterNestedChildRows(all, 'a_id', 'A1')).toHaveLength(2);

    const merged = mergeNestedChildRows(all, 'a_id', 'A1', [
      { id: '9', name: 'new', _isEditing: true },
    ]);
    expect(merged).toHaveLength(2);
    expect(merged.find((r) => r.id === '2')?.name).toBe('y');
    expect(merged.find((r) => r.id === '9')?.a_id).toBe('A1');
    expect(merged.find((r) => r.id === '9')?._isEditing).toBe(false);

    expect(removeNestedChildRowsForParent(all, 'a_id', 'A1')).toEqual([
      { id: '2', a_id: 'A2', name: 'y' },
    ]);
  });

  it('filters orphan nested rows and cascades after parent replace', () => {
    const parents = [{ id: 'A1' }, { id: 'A2', _id: 'tmp2' }];
    const keys = collectParentRowKeys(parents, 'id');
    expect(keys.has('A1')).toBe(true);
    expect(keys.has('A2')).toBe(true);
    expect(keys.has('tmp2')).toBe(true);

    expect(
      filterOrphanNestedChildRows(
        [
          { id: '1', a_id: 'A1' },
          { id: '2', a_id: 'GONE' },
          { id: '3', a_id: '' },
        ],
        'a_id',
        keys,
      ),
    ).toEqual([{ id: '1', a_id: 'A1' }]);

    const root: Record<string, any> = {
      aa: [
        { id: '1', a_id: 'A1' },
        { id: '2', a_id: 'A2' },
      ],
    };
    cascadeNestedChildrenAfterParentReplace(
      root,
      [{ id: 'A1' }, { id: 'A2' }],
      [{ id: 'A1' }],
      [{ id: 'n1', childTable: 'aa', parentFkField: 'a_id', buttonText: 'x' }],
      'id',
    );
    expect(root.aa).toEqual([{ id: '1', a_id: 'A1' }]);
  });

  it('getParentRowKey prefers pk then _id', () => {
    expect(getParentRowKey({ id: 'p1', _id: 'tmp' }, 'id')).toBe('p1');
    expect(getParentRowKey({ _id: 'tmp' }, 'id')).toBe('tmp');
    expect(getParentRowKey({}, 'id')).toBe('');
  });

  it('filterRowsWithParentFk drops empty fk', () => {
    expect(
      filterRowsWithParentFk(
        [{ a_id: '1' }, { a_id: '' }, { a_id: null }, {}],
        'a_id',
      ),
    ).toEqual([{ a_id: '1' }]);
  });

  it('remaps nested parent fk keys', () => {
    const rows = [
      { id: '1', a_id: 'tmp', name: 'x' },
      { id: '2', a_id: 'other', name: 'y' },
    ];
    expect(remapNestedChildParentKeys(rows, 'a_id', 'tmp', 'real')).toEqual([
      { id: '1', a_id: 'real', name: 'x' },
      { id: '2', a_id: 'other', name: 'y' },
    ]);
  });

  it('resolves pk field from sub-table item children', () => {
    expect(
      resolvePkFieldFromSubTableItem({
        children: [
          { field: 'line_id', isSystemField: true },
          { field: 'name' },
        ],
      }),
    ).toBe('line_id');
    expect(
      resolvePkFieldFromSubTableItem({
        children: [{ field: 'id', isSystemField: true }, { field: 'name' }],
      }),
    ).toBe('id');
  });
});
