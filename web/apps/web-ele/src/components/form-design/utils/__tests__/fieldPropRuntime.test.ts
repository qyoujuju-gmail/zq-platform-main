import { describe, expect, it } from 'vitest';

import {
  FIELD_STATES_KEY,
  resolveEffectiveRequired,
} from '../fieldPropRuntime';

describe('resolveEffectiveRequired', () => {
  it('returns false when not required', () => {
    expect(
      resolveEffectiveRequired({ props: { required: false } }, {}),
    ).toBe(false);
  });

  it('returns true when statically required without condition', () => {
    expect(
      resolveEffectiveRequired({ props: { required: true } }, {}),
    ).toBe(true);
  });

  it('returns true when rules.required is set', () => {
    expect(
      resolveEffectiveRequired({ rules: [{ required: true }] }, {}),
    ).toBe(true);
  });

  it('requires only when condition is true', () => {
    const item = {
      props: { required: true },
      requiredCondition: "model.type === 'company'",
    };
    expect(resolveEffectiveRequired(item, { type: 'company' })).toBe(true);
    expect(resolveEffectiveRequired(item, { type: 'person' })).toBe(false);
  });

  it('ignores condition when not statically required', () => {
    const item = {
      props: { required: false },
      requiredCondition: 'model.type === "company"',
    };
    expect(resolveEffectiveRequired(item, { type: 'company' })).toBe(false);
  });

  it('lets script override win', () => {
    const root = {
      [FIELD_STATES_KEY]: { name: { props: { required: false } } },
    };
    expect(
      resolveEffectiveRequired(
        { field: 'name', props: { required: true } },
        root,
      ),
    ).toBe(false);
  });

  it('evaluates sub-table column conditions against parent fields', () => {
    const item = {
      props: { required: true },
      requiredCondition: "model.type === 'company'",
    };
    const row = { name: 'acme' };
    expect(resolveEffectiveRequired(item, { type: 'company' }, row)).toBe(true);
    expect(resolveEffectiveRequired(item, { type: 'person' }, row)).toBe(false);
  });

  it('prefers row fields over parent fields when both exist', () => {
    const item = {
      props: { required: true },
      requiredCondition: "model.status === 'draft'",
    };
    expect(
      resolveEffectiveRequired(item, { status: 'draft' }, { status: 'done' }),
    ).toBe(false);
  });

  it('keeps required when condition evaluation throws', () => {
    const item = {
      props: { required: true },
      requiredCondition: 'model.missing(',
    };
    expect(resolveEffectiveRequired(item, {})).toBe(true);
  });
});
