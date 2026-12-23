import { describe, expect, it } from 'vitest';

import {
  buildLegacyFixedCardFields,
  createCardTemplateBlocks,
  migrateFixedCardFieldsToBlocks,
  normalizeListCardBlocks,
} from '../card-blocks';

describe('card-blocks migrate/normalize', () => {
  it('migrates fixed list cardFields to blocks', () => {
    const { blocks, titleField } = migrateFixedCardFieldsToBlocks({
      icon: { field: 'owner_id', label: '负责人' },
      title: { field: 'name', label: '名称' },
      subtitle: { field: 'code', label: '编码' },
      description: { field: 'remark', label: '备注' },
      tags: [{ field: 'status', label: '状态' }],
      footerLeft: { field: 'created_at', label: '创建时间' },
      footerRight: null,
    });

    expect(titleField).toBe('name');
    expect(blocks[0]?.type).toBe('header');
    expect(blocks[0]?.coverField).toBe('owner_id');
    expect(blocks[0]?.subtitleField).toBe('code');
    expect(blocks.find((b) => b.type === 'tags')?.fields).toEqual(['status']);
    expect(blocks.find((b) => b.type === 'text')?.field).toBe('remark');
    expect(blocks.find((b) => b.type === 'footer')?.leftField).toBe(
      'created_at',
    );
  });

  it('builds legacy fixed cardFields from blocks', () => {
    const blocks = [
      {
        id: 'h',
        type: 'header' as const,
        coverField: 'avatar',
        subtitleField: 'sub',
      },
      { id: 't', type: 'text' as const, field: 'desc' },
    ];
    const legacy = buildLegacyFixedCardFields(blocks, 'name');
    expect(legacy.title.field).toBe('name');
    expect(legacy.icon.field).toBe('avatar');
    expect(legacy.subtitle.field).toBe('sub');
    expect(legacy.description.field).toBe('desc');
  });

  it('normalizeListCardBlocks migrates when cardBlocks missing', () => {
    const result = normalizeListCardBlocks({
      cardFields: {
        title: { field: 'name' },
        icon: { field: 'owner_id' },
      },
    });
    expect(result.cardTitleField).toBe('name');
    expect(result.cardBlocks[0]?.type).toBe('header');
    expect(result.cardFields.title.field).toBe('name');
  });

  it('normalizeListCardBlocks migrates when cardBlocks are invalid', () => {
    const result = normalizeListCardBlocks({
      cardBlocks: [{ type: 'not-a-block' }],
      cardFields: {
        title: { field: 'name' },
      },
    });
    expect(result.cardTitleField).toBe('name');
    expect(result.cardBlocks[0]?.type).toBe('header');
  });

  it('normalizeListCardBlocks keeps existing cardBlocks', () => {
    const blocks = createCardTemplateBlocks('classic');
    blocks[0]!.coverField = 'avatar';
    const result = normalizeListCardBlocks({
      cardBlocks: blocks,
      cardTitleField: 'x',
    });
    expect(result.cardBlocks).toHaveLength(blocks.length);
    expect(result.cardTitleField).toBe('x');
    expect(result.cardBlocks[0]?.coverField).toBe('avatar');
  });

  it('normalizeListCardBlocks migrates when empty template coexists with legacy cardFields', () => {
    const result = normalizeListCardBlocks({
      cardBlocks: createCardTemplateBlocks('classic'),
      cardTitleField: '',
      cardFields: {
        title: { field: 'name', label: '名称' },
        icon: { field: 'owner_id', label: '负责人' },
        subtitle: { field: 'code' },
        tags: [{ field: 'status' }],
      },
    });
    expect(result.cardTitleField).toBe('name');
    expect(result.cardBlocks[0]?.coverField).toBe('owner_id');
    expect(result.cardBlocks[0]?.subtitleField).toBe('code');
    expect(result.cardBlocks.find((b) => b.type === 'tags')?.fields).toEqual([
      'status',
    ]);
  });

  it('normalizeListCardBlocks migrates legacy slots even when cardTitleField is already set', () => {
    const result = normalizeListCardBlocks({
      cardBlocks: createCardTemplateBlocks('classic'),
      cardTitleField: 'name',
      cardFields: {
        title: { field: 'name', label: '名称' },
        icon: { field: 'owner_id', label: '负责人' },
        subtitle: { field: 'code' },
        tags: [{ field: 'status' }],
      },
    });
    expect(result.cardTitleField).toBe('name');
    expect(result.cardBlocks[0]?.coverField).toBe('owner_id');
    expect(result.cardBlocks[0]?.subtitleField).toBe('code');
    expect(result.cardBlocks.find((b) => b.type === 'tags')?.fields).toEqual([
      'status',
    ]);
  });

  it('normalizeListCardBlocks keeps title-only empty template when no legacy slots', () => {
    const empty = createCardTemplateBlocks('classic');
    const result = normalizeListCardBlocks({
      cardBlocks: empty,
      cardTitleField: 'name',
      cardFields: {
        title: null,
        icon: null,
        subtitle: null,
        description: null,
        tags: [],
        footerLeft: null,
        footerRight: null,
      },
    });
    expect(result.cardTitleField).toBe('name');
    expect(result.cardBlocks[0]?.coverField || '').toBe('');
  });
});
