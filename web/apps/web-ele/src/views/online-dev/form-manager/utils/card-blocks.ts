/**
 * 共用卡片区块模型（列表卡片 / 看板 / 数据源卡片）
 */

/** 卡片单字段展示属性 */
export interface FormViewCardFieldProps {
  columnLabel?: string;
  showAsAvatar?: boolean;
  showAsTag?: boolean;
  tagEffect?: 'dark' | 'light' | 'plain';
  tagRound?: boolean;
  showDisplayName?: boolean;
  displayField?: string;
  formatter?: string;
  prefix?: string;
  suffix?: string;
  options?: Array<{ label: string; value: any; tagType?: string; color?: string }>;
}

/** @deprecated 使用 FormViewCardFieldProps */
export type FormViewKanbanCardFieldProps = FormViewCardFieldProps;

/** 看板旧固定区域（字符串字段名） */
export interface FormViewKanbanCardFields {
  coverField?: string;
  subtitleField?: string;
  descriptionField?: string;
  tagFields: string[];
  footerLeftField?: string;
  footerRightField?: string;
  extraFields: string[];
  fieldProps?: Record<string, FormViewCardFieldProps>;
}

export interface FormViewKanbanCardDisplay {
  showFieldLabels: boolean;
  showCover: boolean;
}

/** 列表/数据源固定槽位卡片字段（对象引用） */
export interface ListFixedCardFields {
  icon: any;
  title: any;
  subtitle: any;
  description: any;
  tags: any[];
  footerLeft: any;
  footerRight: any;
}

export type CardBlockType = 'fields' | 'footer' | 'header' | 'tags' | 'text';

/** @deprecated 使用 CardBlockType */
export type KanbanCardBlockType = CardBlockType;

/**
 * 卡片区块：有序组成卡片；header 固定置顶且唯一（标题存于外部 titleField）。
 */
export interface FormViewCardBlock {
  id: string;
  type: CardBlockType;
  coverField?: string;
  subtitleField?: string;
  field?: string;
  fields?: string[];
  leftField?: string;
  rightField?: string;
}

/** @deprecated 使用 FormViewCardBlock */
export type FormViewKanbanCardBlock = FormViewCardBlock;

export interface CardTemplateMeta {
  key: string;
  labelKey: string;
  descKey: string;
  blockTypes: CardBlockType[];
}

/** @deprecated 使用 CardTemplateMeta */
export type KanbanCardTemplateMeta = CardTemplateMeta;

export const CARD_BLOCK_TEMPLATES: CardTemplateMeta[] = [
  {
    key: 'classic',
    labelKey: 'form-manager.views.kanbanDesigner.templates.classic',
    descKey: 'form-manager.views.kanbanDesigner.templates.classicDesc',
    blockTypes: ['header', 'tags', 'text', 'fields', 'footer'],
  },
  {
    key: 'task',
    labelKey: 'form-manager.views.kanbanDesigner.templates.task',
    descKey: 'form-manager.views.kanbanDesigner.templates.taskDesc',
    blockTypes: ['header', 'tags', 'footer'],
  },
  {
    key: 'info',
    labelKey: 'form-manager.views.kanbanDesigner.templates.info',
    descKey: 'form-manager.views.kanbanDesigner.templates.infoDesc',
    blockTypes: ['header', 'fields', 'footer'],
  },
  {
    key: 'simple',
    labelKey: 'form-manager.views.kanbanDesigner.templates.simple',
    descKey: 'form-manager.views.kanbanDesigner.templates.simpleDesc',
    blockTypes: ['header'],
  },
];

/** @deprecated 使用 CARD_BLOCK_TEMPLATES */
export const KANBAN_CARD_TEMPLATES = CARD_BLOCK_TEMPLATES;

const CARD_BLOCK_TYPES: CardBlockType[] = [
  'header',
  'tags',
  'text',
  'fields',
  'footer',
];

export const CARD_BLOCK_FIELD_LIMITS: Record<'fields' | 'tags', number> = {
  tags: 3,
  fields: 5,
};

/** @deprecated 使用 CARD_BLOCK_FIELD_LIMITS */
export const KANBAN_CARD_BLOCK_FIELD_LIMITS = CARD_BLOCK_FIELD_LIMITS;

let cardBlockSeed = 0;

export function createCardBlock(
  type: CardBlockType,
  id?: string,
): FormViewCardBlock {
  cardBlockSeed += 1;
  const block: FormViewCardBlock = {
    id: id || `block-${Date.now().toString(36)}-${cardBlockSeed}`,
    type,
  };
  if (type === 'tags' || type === 'fields') {
    block.fields = [];
  }
  return block;
}

/** @deprecated 使用 createCardBlock */
export const createKanbanCardBlock = createCardBlock;

export function createCardTemplateBlocks(templateKey: string): FormViewCardBlock[] {
  const template =
    CARD_BLOCK_TEMPLATES.find((item) => item.key === templateKey) ||
    CARD_BLOCK_TEMPLATES[0]!;
  return template.blockTypes.map((type, index) =>
    createCardBlock(type, `${template.key}-${type}-${index}`),
  );
}

/** @deprecated 使用 createCardTemplateBlocks */
export const createKanbanCardTemplateBlocks = createCardTemplateBlocks;

function slotFieldKey(slot: any): string {
  if (!slot) return '';
  if (typeof slot === 'string') return slot;
  return String(slot.field || '');
}

function makeLegacySlotRef(
  field: string,
  fieldMeta?: Record<string, { label?: string; component?: string }>,
): any {
  if (!field) return null;
  const meta = fieldMeta?.[field];
  return {
    field,
    label: meta?.label || field,
    component: meta?.component || 'input',
  };
}

/**
 * 列表/数据源旧固定槽位 → cardBlocks + titleField
 */
export function migrateFixedCardFieldsToBlocks(
  cardFields?: Partial<ListFixedCardFields> | null,
  titleField?: string,
): { blocks: FormViewCardBlock[]; titleField: string } {
  const cf = cardFields || {};
  const resolvedTitle =
    titleField || slotFieldKey(cf.title) || '';

  const hasContent =
    resolvedTitle ||
    slotFieldKey(cf.icon) ||
    slotFieldKey(cf.subtitle) ||
    slotFieldKey(cf.description) ||
    (Array.isArray(cf.tags) && cf.tags.length > 0) ||
    slotFieldKey(cf.footerLeft) ||
    slotFieldKey(cf.footerRight);

  if (!hasContent) {
    return {
      blocks: createCardTemplateBlocks('classic'),
      titleField: resolvedTitle,
    };
  }

  const blocks: FormViewCardBlock[] = [
    {
      id: 'legacy-header',
      type: 'header',
      coverField: slotFieldKey(cf.icon) || '',
      subtitleField: slotFieldKey(cf.subtitle) || '',
    },
  ];

  const tagFields = (Array.isArray(cf.tags) ? cf.tags : [])
    .map(slotFieldKey)
    .filter(Boolean)
    .slice(0, CARD_BLOCK_FIELD_LIMITS.tags);
  if (tagFields.length > 0) {
    blocks.push({ id: 'legacy-tags', type: 'tags', fields: tagFields });
  }

  const descriptionField = slotFieldKey(cf.description);
  if (descriptionField) {
    blocks.push({
      id: 'legacy-text',
      type: 'text',
      field: descriptionField,
    });
  }

  const footerLeft = slotFieldKey(cf.footerLeft);
  const footerRight = slotFieldKey(cf.footerRight);
  if (footerLeft || footerRight) {
    blocks.push({
      id: 'legacy-footer',
      type: 'footer',
      leftField: footerLeft,
      rightField: footerRight,
    });
  }

  return { blocks, titleField: resolvedTitle };
}

/**
 * cardBlocks → 列表/数据源旧固定槽位镜像
 */
export function buildLegacyFixedCardFields(
  blocks: FormViewCardBlock[],
  titleField: string,
  fieldMeta?: Record<string, { label?: string; component?: string }>,
): ListFixedCardFields {
  const header = blocks.find((item) => item.type === 'header');
  const tags = blocks.find((item) => item.type === 'tags');
  const text = blocks.find((item) => item.type === 'text');
  const footer = blocks.find((item) => item.type === 'footer');

  return {
    icon: makeLegacySlotRef(header?.coverField || '', fieldMeta),
    title: makeLegacySlotRef(titleField || '', fieldMeta),
    subtitle: makeLegacySlotRef(header?.subtitleField || '', fieldMeta),
    description: makeLegacySlotRef(text?.field || '', fieldMeta),
    tags: (tags?.fields || [])
      .slice(0, CARD_BLOCK_FIELD_LIMITS.tags)
      .map((field) => makeLegacySlotRef(field, fieldMeta))
      .filter(Boolean),
    footerLeft: makeLegacySlotRef(footer?.leftField || '', fieldMeta),
    footerRight: makeLegacySlotRef(footer?.rightField || '', fieldMeta),
  };
}

/**
 * cardBlocks → 看板旧 cardFields 镜像（不含 fieldProps）
 */
export function buildLegacyKanbanCardFields(
  blocks: FormViewCardBlock[],
  fieldProps: Record<string, FormViewCardFieldProps> = {},
): FormViewKanbanCardFields {
  const header = blocks.find((item) => item.type === 'header');
  const tags = blocks.find((item) => item.type === 'tags');
  const text = blocks.find((item) => item.type === 'text');
  const fieldsBlock = blocks.find((item) => item.type === 'fields');
  const footer = blocks.find((item) => item.type === 'footer');
  return {
    coverField: header?.coverField || '',
    subtitleField: header?.subtitleField || '',
    descriptionField: text?.field || '',
    tagFields: (tags?.fields || []).slice(0, CARD_BLOCK_FIELD_LIMITS.tags),
    extraFields: (fieldsBlock?.fields || []).slice(
      0,
      CARD_BLOCK_FIELD_LIMITS.fields,
    ),
    footerLeftField: footer?.leftField || '',
    footerRightField: footer?.rightField || '',
    fieldProps,
  };
}

function sanitizeBlocks(raw: any[]): FormViewCardBlock[] {
  return raw
    .filter(
      (item) =>
        item &&
        typeof item === 'object' &&
        CARD_BLOCK_TYPES.includes(item.type),
    )
    .map((item, index) => {
      const type = item.type as CardBlockType;
      const block: FormViewCardBlock = {
        ...item,
        id: item.id || `${type}-${index}`,
        type,
      };
      if (type === 'tags' || type === 'fields') {
        block.fields = Array.isArray(item.fields)
          ? item.fields.slice(0, CARD_BLOCK_FIELD_LIMITS[type])
          : [];
      }
      return block;
    });
}

/** 是否存在可识别的有效 cardBlocks（过滤非法 type 后） */
export function hasValidCardBlocks(
  config?: { cardBlocks?: any[] } | Record<string, any> | null,
): boolean {
  const raw = Array.isArray(config?.cardBlocks) ? config!.cardBlocks : [];
  return sanitizeBlocks(raw).length > 0;
}

/** 区块或标题是否已绑定字段（空模板不算“已配置内容”） */
export function hasAssignedCardBlockContent(
  blocks: FormViewCardBlock[],
  titleField?: string,
): boolean {
  return collectCardBlockFields(blocks, titleField).length > 0;
}

/**
 * 旧 cardFields 是否含有可迁移的槽位内容
 */
export function hasLegacyFixedCardContent(
  cardFields?: Partial<ListFixedCardFields> | null,
): boolean {
  const cf = cardFields || {};
  return !!(
    slotFieldKey(cf.title) ||
    slotFieldKey(cf.icon) ||
    slotFieldKey(cf.subtitle) ||
    slotFieldKey(cf.description) ||
    (Array.isArray(cf.tags) && cf.tags.some((t) => !!slotFieldKey(t))) ||
    slotFieldKey(cf.footerLeft) ||
    slotFieldKey(cf.footerRight)
  );
}

function ensureHeaderOnTop(blocks: FormViewCardBlock[]): FormViewCardBlock[] {
  const headerIndex = blocks.findIndex((item) => item.type === 'header');
  let next = blocks;
  if (headerIndex === -1) {
    next = [createCardBlock('header', 'auto-header'), ...blocks];
  } else if (headerIndex > 0) {
    const header = blocks[headerIndex]!;
    next = [header, ...blocks.filter((item) => item !== header)];
  }
  return next.filter((item, index) => item.type !== 'header' || index === 0);
}

/**
 * 规范化卡片区块：
 * 1. 已有 cardBlocks 时校验、限长；
 * 2. 无 cardBlocks 时用 fallbackBlocks；
 * 3. 仍空则经典模板；
 * 4. 确保 header 唯一且置顶。
 */
export function normalizeCardBlocks(
  config?: { cardBlocks?: any[] } | Record<string, any> | null,
  fallbackBlocks?: FormViewCardBlock[],
): FormViewCardBlock[] {
  const raw = Array.isArray(config?.cardBlocks) ? config!.cardBlocks : [];
  let blocks = sanitizeBlocks(raw);

  if (blocks.length === 0 && fallbackBlocks?.length) {
    blocks = sanitizeBlocks(fallbackBlocks);
  }

  if (blocks.length === 0) {
    blocks = createCardTemplateBlocks('classic');
  }

  return ensureHeaderOnTop(blocks);
}

export function createDefaultKanbanCardFields(): FormViewKanbanCardFields {
  return {
    coverField: '',
    subtitleField: '',
    descriptionField: '',
    tagFields: [],
    footerLeftField: '',
    footerRightField: '',
    extraFields: [],
    fieldProps: {},
  };
}

export function createDefaultKanbanCardDisplay(): FormViewKanbanCardDisplay {
  return {
    showFieldLabels: true,
    showCover: true,
  };
}

export function createDefaultListFixedCardFields(): ListFixedCardFields {
  return {
    icon: null,
    title: null,
    subtitle: null,
    description: null,
    tags: [],
    footerLeft: null,
    footerRight: null,
  };
}

export function normalizeKanbanCardFields(
  config?: Record<string, any> | null,
): FormViewKanbanCardFields {
  const defaults = createDefaultKanbanCardFields();
  const raw = config?.cardFields || {};
  return {
    ...defaults,
    ...raw,
    descriptionField:
      raw.descriptionField ||
      config?.descriptionField ||
      defaults.descriptionField,
    tagFields: Array.isArray(raw.tagFields) ? raw.tagFields.slice(0, 3) : [],
    extraFields: Array.isArray(raw.extraFields)
      ? raw.extraFields.slice(0, 5)
      : [],
    fieldProps:
      raw.fieldProps && typeof raw.fieldProps === 'object'
        ? { ...raw.fieldProps }
        : {},
  };
}

export function normalizeKanbanCardDisplay(
  config?: Record<string, any> | null,
): FormViewKanbanCardDisplay {
  return {
    ...createDefaultKanbanCardDisplay(),
    ...(config?.cardDisplay || {}),
  };
}

/**
 * 看板：规范化 cardBlocks（兼容旧 cardFields）
 */
export function normalizeKanbanCardBlocks(
  config?: Record<string, any> | null,
): FormViewCardBlock[] {
  const legacy = normalizeKanbanCardFields(config);
  const hasLegacyContent =
    legacy.coverField ||
    legacy.subtitleField ||
    legacy.descriptionField ||
    legacy.tagFields.length > 0 ||
    legacy.extraFields.length > 0 ||
    legacy.footerLeftField ||
    legacy.footerRightField ||
    config?.titleField;

  let fallback: FormViewCardBlock[] | undefined;
  if (hasLegacyContent) {
    fallback = [
      {
        id: 'legacy-header',
        type: 'header',
        coverField: legacy.coverField || '',
        subtitleField: legacy.subtitleField || '',
      },
    ];
    if (legacy.tagFields.length > 0) {
      fallback.push({
        id: 'legacy-tags',
        type: 'tags',
        fields: [...legacy.tagFields],
      });
    }
    if (legacy.descriptionField) {
      fallback.push({
        id: 'legacy-text',
        type: 'text',
        field: legacy.descriptionField,
      });
    }
    if (legacy.extraFields.length > 0) {
      fallback.push({
        id: 'legacy-fields',
        type: 'fields',
        fields: [...legacy.extraFields],
      });
    }
    if (legacy.footerLeftField || legacy.footerRightField) {
      fallback.push({
        id: 'legacy-footer',
        type: 'footer',
        leftField: legacy.footerLeftField || '',
        rightField: legacy.footerRightField || '',
      });
    }
  }

  return normalizeCardBlocks(config, fallback);
}

export interface NormalizedListCardConfig {
  cardBlocks: FormViewCardBlock[];
  cardTitleField: string;
  cardFields: ListFixedCardFields;
}

/**
 * 列表/数据源：规范化 cardBlocks + cardTitleField，并镜像旧 cardFields
 */
export function normalizeListCardBlocks(
  config?: Record<string, any> | null,
  fieldMeta?: Record<string, { label?: string; component?: string }>,
): NormalizedListCardConfig {
  const rawTitle =
    typeof config?.cardTitleField === 'string'
      ? config.cardTitleField
      : typeof config?.titleField === 'string'
        ? config.titleField
        : '';

  const hasBlocks = hasValidCardBlocks(config);
  const existingBlocks = hasBlocks ? normalizeCardBlocks(config) : [];
  const titleHint =
    rawTitle || slotFieldKey(config?.cardFields?.title) || '';
  // 迁移决策只看区块槽位是否已绑字段；单独的 cardTitleField 不算“已配置内容”，
  // 否则「空模板 + 已设标题 + 仍有旧 cardFields」会跳过迁移并丢掉 icon/tags 等。
  const blocksHaveSlotFields = hasAssignedCardBlockContent(existingBlocks, '');
  const legacyHasContent = hasLegacyFixedCardContent(config?.cardFields);

  // 已有槽位内容的 blocks，或空模板且无旧槽位可迁 → 保留 blocks
  if (hasBlocks && (blocksHaveSlotFields || !legacyHasContent)) {
    const blocks = existingBlocks;
    const titleField = titleHint;
    return {
      cardBlocks: blocks,
      cardTitleField: titleField,
      cardFields: buildLegacyFixedCardFields(blocks, titleField, fieldMeta),
    };
  }

  const migrated = migrateFixedCardFieldsToBlocks(
    config?.cardFields,
    titleHint,
  );
  const blocks = normalizeCardBlocks(
    { cardBlocks: migrated.blocks },
    migrated.blocks,
  );
  return {
    cardBlocks: blocks,
    cardTitleField: migrated.titleField,
    cardFields: buildLegacyFixedCardFields(
      blocks,
      migrated.titleField,
      fieldMeta,
    ),
  };
}

/** 收集 cardBlocks + titleField 中引用的全部字段名 */
export function collectCardBlockFields(
  blocks: FormViewCardBlock[],
  titleField?: string,
): string[] {
  const fields = new Set<string>();
  if (titleField) fields.add(titleField);
  for (const block of blocks || []) {
    if (block.coverField) fields.add(block.coverField);
    if (block.subtitleField) fields.add(block.subtitleField);
    if (block.field) fields.add(block.field);
    if (block.leftField) fields.add(block.leftField);
    if (block.rightField) fields.add(block.rightField);
    for (const f of block.fields || []) {
      if (f) fields.add(f);
    }
  }
  return [...fields];
}
