import { describe, expect, it } from 'vitest';

import {
  buildFormDataSearchFields,
  formatFormDataRecordLabel,
  formatRecordLabel,
  formatRuntimeRecordLabel,
  getFormDataLabelFields,
  normalizeLabelFields,
  resolveRuntimeLabelFields,
  resolveRuntimeLabelSeparator,
  setFormDataLabelFields,
} from '../displayLabelFields';

describe('displayLabelFields', () => {
  it('normalizes legacy single field', () => {
    expect(normalizeLabelFields(undefined, 'name')).toEqual(['name']);
    expect(getFormDataLabelFields({ formLabelField: 'title' })).toEqual([
      'title',
    ]);
  });

  it('prefers formLabelFields over legacy', () => {
    expect(
      getFormDataLabelFields({
        formLabelField: 'name',
        formLabelFields: ['code', 'name'],
      }),
    ).toEqual(['code', 'name']);
  });

  it('joins with custom separator and skips empty', () => {
    expect(
      formatRecordLabel(
        { code: 'A01', name: '张三', phone: '' },
        ['code', 'name', 'phone'],
        ' / ',
      ),
    ).toBe('A01 / 张三');
  });

  it('uses formLabelSeparator for form data', () => {
    expect(
      formatFormDataRecordLabel(
        { code: 'C1', name: '客户' },
        {
          formLabelFields: ['code', 'name'],
          formLabelSeparator: '·',
        },
      ),
    ).toBe('C1·客户');
  });

  it('syncs legacy field when setting multi fields', () => {
    const config: Record<string, any> = {};
    setFormDataLabelFields(config, ['a', 'b']);
    expect(config.formLabelFields).toEqual(['a', 'b']);
    expect(config.formLabelField).toBe('a');
  });

  it('falls back to legacy when formLabelFields is empty array', () => {
    expect(
      getFormDataLabelFields({
        formLabelField: 'name',
        formLabelFields: [],
      }),
    ).toEqual(['name']);
  });

  it('builds search fields including desc', () => {
    expect(
      buildFormDataSearchFields({
        formLabelFields: ['code', 'name'],
        formDescField: 'remark',
      }),
    ).toEqual(['code', 'name', 'remark']);
  });

  it('resolves runtime fields for table-selector fallback', () => {
    expect(resolveRuntimeLabelFields('table-selector', { type: 'dict' })).toEqual([
      'label',
    ]);
    expect(
      formatRuntimeRecordLabel(
        'table-selector',
        { label: '启用', value: '1' },
        { labelField: 'label' },
        '1',
      ),
    ).toBe('启用');
    expect(
      formatRuntimeRecordLabel(
        'formData',
        { code: 'A', name: 'B' },
        { formLabelFields: ['code', 'name'], formLabelSeparator: '/' },
        '',
      ),
    ).toBe('A/B');
  });

  it('uses labelSeparator for non-formData table-selector', () => {
    expect(
      resolveRuntimeLabelSeparator('table-selector', {
        labelFields: ['label', 'value'],
        labelSeparator: '·',
      }),
    ).toBe('·');
    expect(
      resolveRuntimeLabelSeparator('table-selector', {
        formLabelFields: ['code', 'name'],
        formLabelSeparator: '/',
        labelSeparator: '·',
      }),
    ).toBe('/');
  });
});
