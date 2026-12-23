import { describe, expect, it } from 'vitest';

import {
  isJsonStringListValue,
  normalizeSelectModelValue,
  parseListLikeRawValue,
  parseListLikeValue,
} from '../parseListLikeValue';

describe('parseListLikeRawValue', () => {
  it('keeps array element types', () => {
    expect(parseListLikeRawValue([1, 'a'])).toEqual([1, 'a']);
  });

  it('parses JSON string and keeps number types', () => {
    expect(parseListLikeRawValue('[1,2,"x"]')).toEqual([1, 2, 'x']);
  });

  it('treats empty as empty list', () => {
    expect(parseListLikeRawValue(null)).toEqual([]);
    expect(parseListLikeRawValue('')).toEqual([]);
  });
});

describe('normalizeSelectModelValue', () => {
  it('normalizes multiple JSON string to array', () => {
    expect(normalizeSelectModelValue('["a","b"]', true)).toEqual(['a', 'b']);
  });

  it('wraps scalar into array for multiple', () => {
    expect(normalizeSelectModelValue('a', true)).toEqual(['a']);
  });

  it('returns empty array for empty multiple', () => {
    expect(normalizeSelectModelValue(null, true)).toEqual([]);
  });

  it('keeps single value type', () => {
    expect(normalizeSelectModelValue(1, false)).toBe(1);
    expect(normalizeSelectModelValue('[1,2]', false)).toBe(1);
  });
});

describe('parseListLikeValue', () => {
  it('stringifies ids', () => {
    expect(parseListLikeValue([1, 2])).toEqual(['1', '2']);
  });
});

describe('isJsonStringListValue', () => {
  it('detects JSON list string', () => {
    expect(isJsonStringListValue('["a"]')).toBe(true);
    expect(isJsonStringListValue('a')).toBe(false);
  });
});
