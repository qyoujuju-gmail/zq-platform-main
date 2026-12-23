import { describe, expect, it } from 'vitest';

import {
  coerceExpandMultipleToRowsCellValue,
  collectSubTableCellIds,
  emptySelectableFieldValue,
  healExpandMultipleToRowsRows,
  isExpandMultipleToRowsField,
  isMultipleStorageField,
} from '../subTableHelpers';

describe('isExpandMultipleToRowsField', () => {
  it('detects expand flag', () => {
    expect(
      isExpandMultipleToRowsField({ props: { expandMultipleToRows: true } }),
    ).toBe(true);
    expect(isExpandMultipleToRowsField({ props: { multiple: true } })).toBe(
      false,
    );
  });
});

describe('isMultipleStorageField', () => {
  it('treats checkbox / transfer as array storage', () => {
    expect(isMultipleStorageField({ type: 'checkbox' })).toBe(true);
    expect(isMultipleStorageField({ type: 'transfer' })).toBe(true);
  });

  it('does not store arrays when expanding multi-select to rows', () => {
    expect(
      isMultipleStorageField({
        type: 'form-selector',
        props: { multiple: true, expandMultipleToRows: true },
      }),
    ).toBe(false);
  });

  it('stores arrays for plain multi-select', () => {
    expect(
      isMultipleStorageField({
        type: 'form-selector',
        props: { multiple: true },
      }),
    ).toBe(true);
  });
});

describe('coerceExpandMultipleToRowsCellValue', () => {
  it('unwraps array and JSON string to a single id', () => {
    expect(
      coerceExpandMultipleToRowsCellValue([
        '223705c4-e19c-4f20-ae04-057268f36556',
      ]),
    ).toBe('223705c4-e19c-4f20-ae04-057268f36556');
    expect(
      coerceExpandMultipleToRowsCellValue(
        '["223705c4-e19c-4f20-ae04-057268f36556"]',
      ),
    ).toBe('223705c4-e19c-4f20-ae04-057268f36556');
  });

  it('keeps scalar id', () => {
    expect(
      coerceExpandMultipleToRowsCellValue(
        '5031f3de-55bd-4acf-b174-126d7378d32b',
      ),
    ).toBe('5031f3de-55bd-4acf-b174-126d7378d32b');
  });

  it('treats empty as null', () => {
    expect(coerceExpandMultipleToRowsCellValue([])).toBeNull();
    expect(coerceExpandMultipleToRowsCellValue(null)).toBeNull();
    expect(coerceExpandMultipleToRowsCellValue('')).toBeNull();
  });
});

describe('emptySelectableFieldValue', () => {
  it('returns null for expand-to-rows', () => {
    expect(
      emptySelectableFieldValue({
        props: { multiple: true, expandMultipleToRows: true },
      }),
    ).toBeNull();
  });

  it('returns empty array for plain multiple', () => {
    expect(emptySelectableFieldValue({ props: { multiple: true } })).toEqual(
      [],
    );
  });
});

describe('healExpandMultipleToRowsRows', () => {
  it('splits extra ids into new rows without copying pk', () => {
    const rows = [
      {
        id: 'row-1',
        _id: 'ui-1',
        product_id: ['id-a', 'id-b'],
        qty: 2,
      },
    ];
    const healed = healExpandMultipleToRowsRows(rows, [
      {
        field: 'product_id',
        props: { expandMultipleToRows: true },
      },
    ]);
    expect(healed).toHaveLength(2);
    expect(healed[0]!.product_id).toBe('id-a');
    expect(healed[0]!.id).toBe('row-1');
    expect(healed[1]!.product_id).toBe('id-b');
    expect(healed[1]!.id).toBeUndefined();
    expect(healed[1]!.qty).toBe(2);
    expect(healed[1]!._id).toBeTruthy();
    expect(healed[1]!._id).not.toBe('ui-1');
  });
});

describe('collectSubTableCellIds', () => {
  it('flattens array / JSON / scalar', () => {
    expect(collectSubTableCellIds(['a', 'b'])).toEqual(['a', 'b']);
    expect(collectSubTableCellIds('["a"]')).toEqual(['a']);
    expect(collectSubTableCellIds('a')).toEqual(['a']);
  });
});
