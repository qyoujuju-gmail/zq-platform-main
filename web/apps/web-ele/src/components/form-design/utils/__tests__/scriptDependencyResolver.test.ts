import { describe, expect, it } from 'vitest';

import {
  resolveScriptDependencyWatchValue,
  resolveScriptDependencyWatchValues,
} from '../scriptDependencyResolver';

describe('scriptDependencyResolver', () => {
  const root = {
    customer_name: 'ACME',
    order_items: [
      { amount: 10, qty: 2 },
      { amount: 20, qty: 1 },
    ],
  };

  it('resolves main form field on root model', () => {
    expect(
      resolveScriptDependencyWatchValue('customer_name', root, root),
    ).toBe('ACME');
  });

  it('resolves sub-table whole table dependency', () => {
    expect(resolveScriptDependencyWatchValue('order_items', root, root)).toEqual(
      root.order_items,
    );
  });

  it('resolves sub-table column dependency as row values array', () => {
    expect(
      resolveScriptDependencyWatchValue('order_items.amount', root, root),
    ).toEqual([10, 20]);
  });

  it('resolves $root main field from sub-table row context', () => {
    const row = { amount: 5 };
    expect(
      resolveScriptDependencyWatchValue('$root.customer_name', row, root),
    ).toBe('ACME');
  });

  it('resolves $root sub-table column from sub-table row context', () => {
    const row = { amount: 5 };
    expect(
      resolveScriptDependencyWatchValue('$root.order_items.qty', row, root),
    ).toEqual([2, 1]);
  });

  it('resolves same-row sibling field in sub-table', () => {
    const row = { amount: 5, qty: 3 };
    expect(resolveScriptDependencyWatchValue('qty', row, root)).toBe(3);
  });

  it('resolves multiple deps', () => {
    expect(
      resolveScriptDependencyWatchValues(
        ['customer_name', 'order_items.amount'],
        root,
        root,
      ),
    ).toEqual(['ACME', [10, 20]]);
  });
});
