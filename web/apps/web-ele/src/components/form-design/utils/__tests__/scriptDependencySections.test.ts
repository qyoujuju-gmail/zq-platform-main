import { describe, expect, it } from 'vitest';

import {
  buildScriptDependencySelectorSections,
  containsFormItemInTree,
  findParentSubTableItemForTarget,
  getScriptDepsForSection,
  mergeScriptDepsForSection,
  pruneScriptDeps,
} from '../collectFormScriptFields';

const formItems = [
  {
    id: 'f1',
    type: 'input',
    field: 'customer_name',
    label: '客户名称',
  },
  {
    id: 'st1',
    type: 'sub-table',
    field: 'order_items',
    label: '订单明细',
    children: [
      {
        id: 'c1',
        type: 'input-number',
        field: 'amount',
        label: '金额',
      },
      {
        id: 'c2',
        type: 'input-number',
        field: 'qty',
        label: '数量',
      },
    ],
  },
  {
    id: 'st2',
    type: 'sub-table',
    field: 'payments',
    label: '付款记录',
    children: [
      {
        id: 'p1',
        type: 'input-number',
        field: 'pay_amount',
        label: '付款金额',
      },
    ],
  },
];

describe('buildScriptDependencySelectorSections', () => {
  it('builds main form and one select per sub-table for main form field', () => {
    const sections = buildScriptDependencySelectorSections(formItems, {
      activeField: 'total',
      isInsideSubTable: false,
      parentSubTable: null,
      mainFormGroupLabel: '主表单',
      subTableSectionLabelPrefix: '从表',
      subTableWholeSuffix: '（整表）',
      subTableAllRowsSuffix: '（全部行）',
    });

    expect(sections.map((section) => section.key)).toEqual([
      '__main__',
      'order_items',
      'payments',
    ]);
    expect(sections[0]?.options.map((item) => item.field)).toEqual([
      'customer_name',
    ]);
    expect(sections[1]?.options.map((item) => item.field)).toEqual([
      'order_items',
      'order_items.amount',
      'order_items.qty',
    ]);
  });

  it('builds $root main section and per-sub-table sections inside sub-table', () => {
    const sections = buildScriptDependencySelectorSections(formItems, {
      activeField: 'amount',
      isInsideSubTable: true,
      parentSubTable: formItems[1],
      mainFormGroupLabel: '主表单',
      subTableSectionLabelPrefix: '从表',
      subTableWholeSuffix: '（整表）',
      subTableAllRowsSuffix: '（全部行）',
    });

    expect(sections[0]?.key).toBe('__main__');
    expect(sections[0]?.options[0]?.field).toBe('$root.customer_name');

    const orderSection = sections.find((section) => section.key === 'order_items');
    expect(orderSection?.options.map((item) => item.field)).toEqual([
      '$root.order_items',
      'qty',
      '$root.order_items.qty',
    ]);
  });
});

describe('script dependency helpers', () => {
  const section = {
    key: '__main__',
    label: '主表单',
    options: [{ field: 'customer_name', label: '客户名称' }],
  };

  it('merges section deps without dropping other sections', () => {
    expect(
      mergeScriptDepsForSection(section, ['customer_name'], [
        'customer_name',
        'order_items.amount',
      ]),
    ).toEqual(['order_items.amount', 'customer_name']);
  });

  it('prunes deps that are no longer available', () => {
    expect(
      pruneScriptDeps(
        ['customer_name', 'removed_field', 'order_items.amount'],
        buildScriptDependencySelectorSections(formItems, {
          activeField: 'total',
          isInsideSubTable: false,
          parentSubTable: null,
          mainFormGroupLabel: '主表单',
          subTableSectionLabelPrefix: '从表',
          subTableWholeSuffix: '（整表）',
          subTableAllRowsSuffix: '（全部行）',
        }),
      ),
    ).toEqual(['customer_name', 'order_items.amount']);
  });

  it('clears all deps when no sections are available', () => {
    expect(pruneScriptDeps(['legacy_dep'], [])).toEqual([]);
  });

  it('extracts deps for a section', () => {
    expect(
      getScriptDepsForSection(section, [
        'customer_name',
        'order_items.amount',
      ]),
    ).toEqual(['customer_name']);
  });
});

describe('findParentSubTableItemForTarget', () => {
  it('finds parent sub-table for nested layout field', () => {
    const nestedItems = [
      {
        id: 'st1',
        type: 'sub-table',
        field: 'order_items',
        label: '订单明细',
        children: [
          {
            id: 'grid1',
            type: 'grid',
            columns: [
              {
                span: 24,
                children: [
                  {
                    id: 'c1',
                    type: 'input-number',
                    field: 'amount',
                    label: '金额',
                  },
                ],
              },
            ],
          },
        ],
      },
    ];

    expect(containsFormItemInTree(nestedItems[0]!.children, 'c1')).toBe(true);
    expect(findParentSubTableItemForTarget(nestedItems, 'c1')?.field).toBe(
      'order_items',
    );
  });

  it('includes nested sub-table columns in dependency sections', () => {
    const nestedItems = [
      {
        id: 'f1',
        type: 'input',
        field: 'customer_name',
        label: '客户名称',
      },
      {
        id: 'st1',
        type: 'sub-table',
        field: 'order_items',
        label: '订单明细',
        children: [
          {
            id: 'grid1',
            type: 'grid',
            columns: [
              {
                span: 24,
                children: [
                  {
                    id: 'c1',
                    type: 'input-number',
                    field: 'amount',
                    label: '金额',
                  },
                ],
              },
            ],
          },
        ],
      },
    ];

    const sections = buildScriptDependencySelectorSections(nestedItems, {
      activeField: 'total',
      isInsideSubTable: false,
      parentSubTable: null,
      mainFormGroupLabel: '主表单',
      subTableSectionLabelPrefix: '从表',
      subTableWholeSuffix: '（整表）',
      subTableAllRowsSuffix: '（全部行）',
    });

    const orderSection = sections.find((section) => section.key === 'order_items');
    expect(orderSection?.options.map((item) => item.field)).toEqual([
      'order_items',
      'order_items.amount',
    ]);
  });
});
