import { describe, expect, it } from 'vitest';

import {
  getRowPk,
  getRowPkString,
  getRowUiKey,
  resolveFormPkField,
  resolveSubTablePkField,
} from '../form-pk';

describe('form-pk', () => {
  it('resolves pk field with fallback', () => {
    expect(resolveFormPkField(undefined)).toBe('id');
    expect(resolveFormPkField({ pk_field: 'order_id' })).toBe('order_id');
    expect(resolveFormPkField({ pkField: 'code' })).toBe('code');
  });

  it('reads row pk by field name', () => {
    expect(getRowPk({ order_id: 'A1', name: 'x' }, 'order_id')).toBe('A1');
    expect(getRowPk({ Order_Id: 'A1' }, 'order_id')).toBe('A1');
    expect(getRowPkString({ order_id: 12 }, 'order_id')).toBe('12');
    expect(getRowPkString({}, 'order_id')).toBeUndefined();
  });

  it('builds stable ui keys', () => {
    expect(getRowUiKey({ order_id: 'A1' }, 'order_id')).toBe('A1');
    expect(getRowUiKey({ id: 'x' })).toBe('x');
    expect(getRowUiKey({ _id: 'y' })).toBe('y');
  });

  it('resolves sub table pk from meta', () => {
    expect(
      resolveSubTablePkField(
        {
          sub_tables: [{ table_name: 'lines', pk_field: 'line_id' }],
        },
        'lines',
      ),
    ).toBe('line_id');
    expect(
      resolveSubTablePkField(
        {
          form_config: {
            tableConfigs: [
              {
                type: 'sub',
                tableName: 'lines',
                alias: 'order_lines',
                fields: [
                  { name: 'line_id', isPrimaryKey: true },
                  { name: 'qty', isPrimaryKey: false },
                ],
              },
            ],
          },
        },
        'order_lines',
      ),
    ).toBe('line_id');
    expect(resolveSubTablePkField(null, 'lines')).toBe('id');
  });
});
