import { describe, expect, it } from 'vitest';
import { reactive } from 'vue';

import {
  normalizeMultipleFieldsInFormData,
  useFormData,
} from '../useFormData';

const expandCol = {
  type: 'form-selector',
  field: 'product_id',
  props: { multiple: true, expandMultipleToRows: true },
};

const items = [
  {
    type: 'sub-table',
    field: 'lines',
    children: [expandCol],
  },
];

describe('normalizeMultipleFieldsInFormData expand-to-rows', () => {
  it('coerces historical array / JSON string to a single id', () => {
    const data = {
      lines: [
        { product_id: ['223705c4-e19c-4f20-ae04-057268f36556'] },
        { product_id: '["5031f3de-55bd-4acf-b174-126d7378d32b"]' },
        { product_id: 'plain-id' },
      ],
    };

    normalizeMultipleFieldsInFormData(data, items);

    expect(data.lines[0]!.product_id).toBe(
      '223705c4-e19c-4f20-ae04-057268f36556',
    );
    expect(data.lines[1]!.product_id).toBe(
      '5031f3de-55bd-4acf-b174-126d7378d32b',
    );
    expect(data.lines[2]!.product_id).toBe('plain-id');
  });

  it('splits a JSON array of multiple ids into extra rows on load', () => {
    const data = {
      lines: [
        { id: 'keep', product_id: '["id-a","id-b"]', qty: 1 },
      ],
    };

    normalizeMultipleFieldsInFormData(data, items);

    expect(data.lines).toHaveLength(2);
    expect(data.lines[0]!.product_id).toBe('id-a');
    expect(data.lines[0]!.id).toBe('keep');
    expect(data.lines[1]!.product_id).toBe('id-b');
    expect(data.lines[1]!.id).toBeUndefined();
  });

  it('does not wrap scalar expand field into an array', () => {
    const data = {
      lines: [{ product_id: 'scalar-id' }],
    };

    normalizeMultipleFieldsInFormData(data, items);

    expect(data.lines[0]!.product_id).toBe('scalar-id');
  });
});

describe('extractSubTables expand-to-rows', () => {
  it('submits extra rows when a cell still holds multiple ids', () => {
    const formData = reactive({
      lines: [
        {
          _id: 'ui-1',
          _isEditing: true,
          id: 'keep',
          product_id: ['id-a', 'id-b'],
          qty: 1,
        },
      ],
    });
    const { extractSubTables } = useFormData(formData);

    expect(extractSubTables(items).lines).toEqual([
      { id: 'keep', product_id: 'id-a', qty: 1 },
      { product_id: 'id-b', qty: 1 },
    ]);
    expect(formData.lines).toHaveLength(2);
  });

  it('submits a single id even if the cell still holds an array', () => {
    const formData = reactive({
      lines: [
        {
          _id: 'ui-1',
          _isEditing: true,
          product_id: ['223705c4-e19c-4f20-ae04-057268f36556'],
        },
      ],
    });
    const { extractSubTables } = useFormData(formData);

    expect(extractSubTables(items).lines).toEqual([
      { product_id: '223705c4-e19c-4f20-ae04-057268f36556' },
    ]);
  });
});
