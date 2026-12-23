import { describe, expect, it } from 'vitest';

import {
  applyNodeType,
  createEmptyNode,
  deepCloneJson,
  isJsonEqual,
  isPlainObject,
  treeToValue,
  valueToTree,
} from '../utils';

describe('json-visual-editor utils', () => {
  it('round-trips nested object and array', () => {
    const input = {
      name: 'demo',
      count: 2,
      enabled: true,
      meta: null,
      tags: ['a', 'b'],
      nested: { x: 1, y: [true, false] },
    };

    const tree = valueToTree(input);
    expect(tree.type).toBe('object');
    expect(treeToValue(tree)).toEqual(input);
  });

  it('round-trips root array', () => {
    const input = [{ id: 1 }, 'x', null];
    expect(treeToValue(valueToTree(input))).toEqual(input);
  });

  it('round-trips root null', () => {
    expect(treeToValue(valueToTree(null))).toBeNull();
  });

  it('skips empty object keys when converting back', () => {
    const node = valueToTree({ keep: 1 });
    node.children?.push(createEmptyNode('string', ''));
    expect(treeToValue(node)).toEqual({ keep: 1 });
  });

  it('converts types while preserving compatible data', () => {
    const node = valueToTree({ a: 1, b: 2 });
    applyNodeType(node, 'array');
    expect(treeToValue(node)).toEqual([1, 2]);

    applyNodeType(node, 'string');
    expect(typeof treeToValue(node)).toBe('string');
  });

  it('deepCloneJson handles null and undefined', () => {
    expect(deepCloneJson(null)).toBeNull();
    expect(deepCloneJson(undefined as unknown as null)).toBeNull();
    expect(deepCloneJson({ a: 1 })).toEqual({ a: 1 });
  });

  it('isJsonEqual compares by serialization', () => {
    expect(isJsonEqual({ a: 1 }, { a: 1 })).toBe(true);
    expect(isJsonEqual({ a: 1 }, { a: 2 })).toBe(false);
    expect(isJsonEqual(null, null)).toBe(true);
  });

  it('isPlainObject distinguishes objects from arrays/null', () => {
    expect(isPlainObject({ a: 1 })).toBe(true);
    expect(isPlainObject([])).toBe(false);
    expect(isPlainObject(null)).toBe(false);
    expect(isPlainObject('x')).toBe(false);
  });

  it('duplicate keys keep the last value', () => {
    const node = valueToTree({});
    node.children = [
      createEmptyNode('string', 'a'),
      createEmptyNode('number', 'a'),
    ];
    node.children[0]!.value = 'first';
    node.children[1]!.value = 2;
    expect(treeToValue(node)).toEqual({ a: 2 });
  });
});
