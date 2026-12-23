import { describe, expect, it } from 'vitest';

import {
  getComponentBindProps,
  normalizeSwitchTrackWidth,
} from '../formDesignItemUtils';

describe('normalizeSwitchTrackWidth', () => {
  it('keeps positive numbers', () => {
    expect(normalizeSwitchTrackWidth(40)).toBe(40);
    expect(normalizeSwitchTrackWidth(56)).toBe(56);
  });

  it('falls back for percent / invalid layout values', () => {
    expect(normalizeSwitchTrackWidth('100%')).toBe(40);
    expect(normalizeSwitchTrackWidth('')).toBe(40);
    expect(normalizeSwitchTrackWidth(undefined)).toBe(40);
    expect(normalizeSwitchTrackWidth(0)).toBe(40);
  });

  it('parses px-like strings', () => {
    expect(normalizeSwitchTrackWidth('48')).toBe(48);
    expect(normalizeSwitchTrackWidth('48px')).toBe(48);
  });
});

describe('getComponentBindProps', () => {
  it('normalizes switch width away from 100%', () => {
    const props = getComponentBindProps('switch', {
      width: '100%',
      activeText: '是',
    });
    expect(props.width).toBe(40);
    expect(props.activeText).toBe('是');
  });

  it('keeps numeric switch width', () => {
    expect(getComponentBindProps('switch', { width: 56 }).width).toBe(56);
  });
});
