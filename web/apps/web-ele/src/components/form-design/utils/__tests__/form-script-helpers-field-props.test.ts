import { describe, expect, it, vi } from 'vitest';

import { createFieldControlHelpers } from '../form-script-helpers';
import {
  mergeFieldProps,
  resolveEffectiveFieldProps,
  resolveEffectiveRequired,
  resolveFormItemSchemaByField,
} from '../fieldPropRuntime';

const formItems = [
  {
    type: 'input',
    field: 'gender',
    props: { required: false, placeholder: '请输入性别' },
  },
  {
    type: 'select',
    field: 'type',
    props: { clearable: true },
    options: [
      { label: '个人', value: 'person' },
      { label: '公司', value: 'company' },
    ],
  },
];

describe('createFieldControlHelpers field prop API', () => {
  it('sets and gets runtime prop overrides', () => {
    const root: Record<string, any> = {};
    const { $setFieldProp, $getFieldProp } = createFieldControlHelpers(root, {
      formItems,
    });

    $setFieldProp('gender', 'required', true);
    expect($getFieldProp('gender', 'required')).toBe(true);
    expect(root.__fieldStates__?.gender?.props).toEqual({ required: true });
  });

  it('falls back to schema props when no override', () => {
    const root: Record<string, any> = {};
    const { $getFieldProp } = createFieldControlHelpers(root, { formItems });

    expect($getFieldProp('gender', 'placeholder')).toBe('请输入性别');
    expect($getFieldProp('gender', 'required')).toBe(false);
  });

  it('clears override when value is undefined', () => {
    const root: Record<string, any> = {};
    const { $setFieldProp, $getFieldProp } = createFieldControlHelpers(root, {
      formItems,
    });

    $setFieldProp('gender', 'placeholder', '动态占位');
    $setFieldProp('gender', 'placeholder', undefined);
    expect($getFieldProp('gender', 'placeholder')).toBe('请输入性别');
  });

  it('$setRequired is sugar for required prop', () => {
    const root: Record<string, any> = {};
    const { $setRequired, $getFieldProp } = createFieldControlHelpers(root, {
      formItems,
    });

    $setRequired('gender', true);
    expect($getFieldProp('gender', 'required')).toBe(true);
  });

  it('$resetFieldProp clears one or all overrides', () => {
    const root: Record<string, any> = {};
    const { $setFieldProp, $resetFieldProp, $getFieldProp } =
      createFieldControlHelpers(root, { formItems });

    $setFieldProp('gender', 'required', true);
    $setFieldProp('gender', 'placeholder', '新占位');
    $resetFieldProp('gender', 'required');
    expect($getFieldProp('gender', 'required')).toBe(false);
    expect($getFieldProp('gender', 'placeholder')).toBe('新占位');

    $resetFieldProp('gender');
    expect($getFieldProp('gender', 'placeholder')).toBe('请输入性别');
  });

  it('$setFieldProps merges multiple keys', () => {
    const root: Record<string, any> = {};
    const { $setFieldProps, $getFieldProp } = createFieldControlHelpers(root, {
      formItems,
    });

    $setFieldProps('gender', { required: true, clearable: true });
    expect($getFieldProp('gender', 'required')).toBe(true);
    expect($getFieldProp('gender', 'clearable')).toBe(true);
  });

  it('rejects structural prop keys', () => {
    const root: Record<string, any> = {};
    const warn = vi.spyOn(console, 'warn').mockImplementation(() => {});
    const { $setFieldProp } = createFieldControlHelpers(root, { formItems });

    $setFieldProp('gender', 'type', 'select');
    expect(root.__fieldStates__?.gender?.props?.type).toBeUndefined();
    expect(warn).toHaveBeenCalled();
    warn.mockRestore();
  });

  it('rejects sub-table field paths in v1', () => {
    const root: Record<string, any> = {};
    const warn = vi.spyOn(console, 'warn').mockImplementation(() => {});
    const { $setFieldProp } = createFieldControlHelpers(root, { formItems });

    $setFieldProp('items.name', 'required', true);
    expect(root.__fieldStates__?.['items.name']).toBeUndefined();
    expect(warn).toHaveBeenCalled();
    warn.mockRestore();
  });
});

describe('fieldPropRuntime merge helpers', () => {
  it('mergeFieldProps prefers overrides', () => {
    expect(
      mergeFieldProps({ required: false, placeholder: 'a' }, { required: true }),
    ).toEqual({ required: true, placeholder: 'a' });
  });

  it('mergeFieldProps returns base copy when overrides empty', () => {
    const base = { placeholder: 'a' };
    const merged = mergeFieldProps(base, {});
    expect(merged).toEqual(base);
    expect(merged).not.toBe(base);
  });

  it('resolveEffectiveFieldProps merges schema and runtime', () => {
    const root = {
      __fieldStates__: { gender: { props: { required: true } } },
    };
    const item = { field: 'gender', props: { required: false } };
    expect(resolveEffectiveFieldProps(item, root)).toEqual({ required: true });
  });

  it('resolveEffectiveRequired honors runtime override', () => {
    const root = {
      __fieldStates__: { gender: { props: { required: false } } },
    };
    const item = { field: 'gender', props: { required: true } };
    expect(resolveEffectiveRequired(item, root)).toBe(false);
  });

  it('resolveFormItemSchemaByField finds field in tree', () => {
    const schema = resolveFormItemSchemaByField(formItems, 'gender');
    expect(schema?.props?.placeholder).toBe('请输入性别');
  });
});
