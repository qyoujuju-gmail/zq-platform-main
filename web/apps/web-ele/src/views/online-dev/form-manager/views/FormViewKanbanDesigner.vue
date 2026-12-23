<script lang="ts" setup>
import type {
  FormViewKanbanCardBlock,
  FormViewKanbanCardFieldProps,
  FormViewKanbanColumn,
  FormViewKanbanConfig,
  KanbanCardBlockType,
} from './types';

import { computed, ref, watch } from 'vue';

import { ArrowDown, ArrowUp, CirclePlus, RefreshCw, Trash2 } from '@vben/icons';
import { $t } from '@vben/locales';

import {
  ElButton,
  ElCheckbox,
  ElCheckboxGroup,
  ElDropdown,
  ElDropdownItem,
  ElDropdownMenu,
  ElForm,
  ElInput,
  ElInputNumber,
  ElOption,
  ElScrollbar,
  ElSelect,
  ElSwitch,
  ElTag,
} from 'element-plus';

import { getDictItemByCodeApi } from '#/api/core/dict';
import { ZqColorPicker } from '#/components/zq-color-picker';
import { ZqTabs, type ZqTabItem } from '@zq/ui';

import ListQueryFieldsConfigPanel from '../modules/ListQueryFieldsConfigPanel.vue';
import ViewFormSettingsPanel from '../modules/ViewFormSettingsPanel.vue';
import SharedCardBlocksDesigner from '../modules/card-blocks/SharedCardBlocksDesigner.vue';
import {
  createListFilterFieldFromFormField,
  mapFilterFieldsFromData,
} from '../utils/list-query-field-design';
import {
  isOptionComponent,
  isRelationComponent,
  isUserSelectorComponent,
  resolveColumnOptionsForField,
  supportsPerOptionTagConfig,
} from '../utils/list-column-field-props';
import {
  createDefaultKanbanViewConfig,
  createKanbanCardBlock,
  KANBAN_CARD_BLOCK_FIELD_LIMITS,
  KANBAN_CARD_TEMPLATES,
  normalizeKanbanCardBlocks,
  normalizeKanbanCardDisplay,
  normalizeKanbanCardFields,
} from './types';
import { normalizeDataQuerySettings } from '../utils/list-data-query-settings';
import {
  extractViewFormSettingsFromKanbanConfig,
  mergeKanbanConfigWithViewFormSettings,
} from '../utils/view-form-settings';
import { generateDisplayField } from '../utils/list-field-display';

interface FieldOption {
  component?: string;
  field: string;
  label: string;
  options?: any;
  dbType?: string;
  props?: Record<string, any>;
  dataSourceType?: string;
  dictCode?: string;
  dataSourceCode?: string;
  formCode?: string;
  valueField?: string;
  labelField?: string;
  columns?: any[];
  searchFields?: any[];
}

const props = withDefaults(
  defineProps<{
    embedded?: boolean;
    formFields?: Array<Record<string, any>>;
    modelValue?: FormViewKanbanConfig;
  }>(),
  {
    embedded: false,
    formFields: () => [],
    modelValue: () => createDefaultKanbanViewConfig(),
  },
);

const emit = defineEmits<{
  'update:modelValue': [value: FormViewKanbanConfig];
}>();

const activeLeftTab = ref('query');

/**
 * 同一次交互内可能连续多次 patchConfig（如 v-model:card-blocks 后再 @assign-field）。
 * emit 后父级 props 未必同步更新；用本地缓存保证后续 patch 基于最新状态，避免互相覆盖。
 */
const syncConfig = ref<FormViewKanbanConfig | null>(null);

watch(
  () => props.modelValue,
  () => {
    syncConfig.value = null;
  },
);

const leftTabItems = computed<ZqTabItem[]>(() => [
  {
    key: 'query',
    label: $t('form-manager.listDesign.queryTab'),
  },
  {
    key: 'formSettings',
    label: $t('form-manager.views.kanbanDesigner.formSettingsTab'),
  },
]);

const config = computed<FormViewKanbanConfig>({
  get: () => {
    const defaults = createDefaultKanbanViewConfig();
    const value = syncConfig.value || props.modelValue || {};
    return {
      ...defaults,
      ...value,
      dialog: { ...defaults.dialog, ...(value.dialog || {}) },
      drawer: { ...defaults.drawer, ...(value.drawer || {}) },
      page: { ...defaults.page, ...(value.page || {}) },
      layout: {
        ...defaults.layout,
        ...(value.layout || {}),
        renderMode: 'route' as const,
      },
      columns: Array.isArray(value.columns) ? value.columns : [],
      searchFields: normalizeSearchFields(value.searchFields),
      cardFields: normalizeKanbanCardFields(value),
      cardBlocks: normalizeKanbanCardBlocks(value),
      cardDisplay: normalizeKanbanCardDisplay(value),
      dataQuery: normalizeDataQuerySettings(value.dataQuery),
      descriptionField:
        normalizeKanbanCardFields(value).descriptionField || value.descriptionField || '',
    };
  },
  set: (value) => {
    syncConfig.value = value;
    emit('update:modelValue', value);
  },
});

const viewFormSettings = computed({
  get: () => extractViewFormSettingsFromKanbanConfig(config.value),
  set: (value) => patchConfig(mergeKanbanConfigWithViewFormSettings(config.value, value)),
});

const availableFields = computed<FieldOption[]>(() =>
  (props.formFields || [])
    .filter((item) => item?.field)
    .map((item) => ({
      component: item.component,
      field: item.field,
      label: item.label || item.field,
      options: item.options,
      dbType: item.dbType,
      props: item.props,
      dataSourceType: item.dataSourceType,
      dictCode: item.dictCode,
      dataSourceCode: item.dataSourceCode,
      formCode: item.formCode,
      valueField: item.valueField,
      labelField: item.labelField,
      columns: item.columns,
      searchFields: item.searchFields,
    })),
);

const queryFields = computed<any[]>({
  get: () => config.value.searchFields || [],
  set: (value) => patchConfig({ searchFields: value }),
});

const selectedQueryFieldKeys = computed({
  get: () => queryFields.value.map((item) => item.field),
  set: (val) => {
    const currentKeys = queryFields.value.map((item) => item.field);
    val.forEach((key) => {
      if (!currentKeys.includes(key)) {
        const field = availableFields.value.find((f) => f.field === key);
        if (field) addQueryField(field);
      }
    });
    currentKeys.forEach((key) => {
      if (!val.includes(key)) {
        const index = queryFields.value.findIndex((item) => item.field === key);
        if (index !== -1) removeQueryField(index);
      }
    });
  },
});

const isQueryAllSelected = computed({
  get: () =>
    availableFields.value.length > 0 &&
    selectedQueryFieldKeys.value.length === availableFields.value.length,
  set: (val) => {
    selectedQueryFieldKeys.value = val
      ? availableFields.value.map((item) => item.field)
      : [];
  },
});

const isQueryIndeterminate = computed(() => {
  return (
    selectedQueryFieldKeys.value.length > 0 &&
    selectedQueryFieldKeys.value.length < availableFields.value.length
  );
});

const selectedGroupField = computed(() =>
  availableFields.value.find((item) => item.field === config.value.groupField),
);

const groupFieldOptions = computed(() => {
  const options = selectedGroupField.value?.options;
  return Array.isArray(options) ? options : [];
});

const hasGroupFieldOptions = computed(() => groupFieldOptions.value.length > 0);

/** 卡片插槽定位：区块 id + 区块内插槽 */
type KanbanCardSlot = 'cover' | 'left' | 'main' | 'right' | 'subtitle' | 'title';

interface CardSlotRef {
  blockId: string;
  slot: KanbanCardSlot;
}

const selectedSlot = ref<CardSlotRef | null>(null);
const selectedPropField = ref<string | null>(null);
const dragOverSlot = ref<CardSlotRef | null>(null);
const draggingField = ref<FieldOption | null>(null);

const cardFields = computed(() => config.value.cardFields);
const cardDisplay = computed(() => config.value.cardDisplay);
const cardBlocks = computed(() => config.value.cardBlocks);

const cardBlocksModel = computed({
  get: () => config.value.cardBlocks,
  set: (blocks) => commitBlocks(blocks),
});

const titleFieldModel = computed({
  get: () => config.value.titleField || '',
  set: (value) => commitBlocks(cardBlocks.value, undefined, { titleField: value || '' }),
});

function onKanbanSelectField(field: string | null) {
  selectedPropField.value = field;
  if (field) ensureFieldProps(field);
}

function onKanbanAssignField(payload: {
  field: { field: string; component?: string };
  slot: { slot: string };
}) {
  const defaults: Partial<FormViewKanbanCardFieldProps> = {};
  if (
    payload.slot.slot === 'cover' &&
    isUserSelectorComponent(payload.field.component)
  ) {
    defaults.showAsAvatar = true;
  }
  ensureFieldProps(payload.field.field, defaults);
  selectedPropField.value = payload.field.field;
}


const cardFieldPool = computed(() =>
  availableFields.value.filter((item) => item.field !== config.value.groupField),
);

function getFieldLabel(field?: string) {
  if (!field) return '';
  return availableFields.value.find((item) => item.field === field)?.label || field;
}

function slotEquals(a: CardSlotRef | null, b: CardSlotRef | null): boolean {
  return !!a && !!b && a.blockId === b.blockId && a.slot === b.slot;
}

function getBlock(blockId: string): FormViewKanbanCardBlock | undefined {
  return cardBlocks.value.find((item) => item.id === blockId);
}

function isSlotFilled(blockId: string, slot: KanbanCardSlot): boolean {
  const block = getBlock(blockId);
  if (!block) return false;
  switch (slot) {
    case 'title':
      return !!config.value.titleField;
    case 'cover':
      return !!block.coverField;
    case 'subtitle':
      return !!block.subtitleField;
    case 'left':
      return !!block.leftField;
    case 'right':
      return !!block.rightField;
    case 'main':
      return block.type === 'text'
        ? !!block.field
        : (block.fields || []).length > 0;
    default:
      return false;
  }
}

function slotClass(blockId: string, slot: KanbanCardSlot) {
  const slotRef = { blockId, slot };
  return [
    isSlotFilled(blockId, slot)
      ? 'border-primary bg-primary/10'
      : 'border-border hover:border-primary',
    slotEquals(selectedSlot.value, slotRef) ? 'selected' : '',
    slotEquals(dragOverSlot.value, slotRef) ? 'drag-over' : '',
  ];
}

/** 取插槽当前绑定的字段（tags/fields 的 main 插槽返回选中的字段） */
function getSlotField(slotRef: CardSlotRef | null): string {
  if (!slotRef) return '';
  const block = getBlock(slotRef.blockId);
  if (!block) return '';
  switch (slotRef.slot) {
    case 'title':
      return config.value.titleField || '';
    case 'cover':
      return block.coverField || '';
    case 'subtitle':
      return block.subtitleField || '';
    case 'left':
      return block.leftField || '';
    case 'right':
      return block.rightField || '';
    case 'main':
      return block.type === 'text'
        ? block.field || ''
        : selectedPropField.value || '';
    default:
      return '';
  }
}

/** 从表单字段元数据计算看板 fieldProps（与列表 view 完全独立） */
function resolveFieldProps(
  field: string,
  defaults?: Partial<FormViewKanbanCardFieldProps>,
): FormViewKanbanCardFieldProps {
  const meta = availableFields.value.find((item) => item.field === field);
  const current = cardFields.value.fieldProps?.[field] || {};
  const baseOptions = meta ? resolveColumnOptionsForField(meta, $t) : undefined;

  const next: FormViewKanbanCardFieldProps = {
    showDisplayName: isRelationComponent(meta?.component),
    showAsAvatar: isUserSelectorComponent(meta?.component),
    showAsTag: false,
    formatter: 'none',
    prefix: '',
    suffix: '',
    options: baseOptions,
    ...current,
    ...defaults,
  };

  if (!next.options?.length && current.options?.length) {
    next.options = current.options;
  }

  if (
    (isUserSelectorComponent(meta?.component) || isRelationComponent(meta?.component)) &&
    !next.displayField
  ) {
    next.displayField = generateDisplayField(field);
  }

  return next;
}

function ensureFieldProps(field: string, defaults?: Partial<FormViewKanbanCardFieldProps>) {
  if (!field) return;
  patchFieldProps(field, resolveFieldProps(field, defaults));
}

function patchFieldProps(field: string, propsValue: FormViewKanbanCardFieldProps) {
  const fieldProps = {
    ...(cardFields.value.fieldProps || {}),
    [field]: propsValue,
  };
  patchCardFields({ fieldProps });
}

const activePropFieldKey = computed(() => {
  if (selectedPropField.value) return selectedPropField.value;
  return getSlotField(selectedSlot.value);
});

const selectedCardFieldMeta = computed(() => {
  const key = activePropFieldKey.value;
  if (!key) return null;
  return availableFields.value.find((item) => item.field === key) || null;
});

const selectedCardFieldProps = computed<FormViewKanbanCardFieldProps | null>(() => {
  const key = activePropFieldKey.value;
  if (!key) return null;
  return cardFields.value.fieldProps?.[key] ?? resolveFieldProps(key);
});

function updateSelectedFieldProp<K extends keyof FormViewKanbanCardFieldProps>(
  key: K,
  value: FormViewKanbanCardFieldProps[K],
) {
  const field = activePropFieldKey.value;
  if (!field) return;
  const current = selectedCardFieldProps.value || resolveFieldProps(field);
  patchFieldProps(field, { ...current, [key]: value });
}

/** 字典字段：加载选项到看板 fieldProps（不依赖列表列） */
watch(
  () => [activePropFieldKey.value, selectedCardFieldMeta.value] as const,
  async ([field, meta]) => {
    if (!field || !meta?.dictCode) return;
    if (
      !supportsPerOptionTagConfig({
        component: meta.component,
        dataSourceType: meta.dataSourceType,
        dictCode: meta.dictCode,
      })
    ) {
      return;
    }
    const current = cardFields.value.fieldProps?.[field];
    if (current?.options?.length) return;
    try {
      const items = (await getDictItemByCodeApi(meta.dictCode)) || [];
      const existing = current?.options || [];
      const tagByValue = new Map(
        existing.map((opt: any) => [String(opt.value), opt.tagType || '']),
      );
      const options = items.map((item: any) => ({
        label: item.label ?? '',
        value: item.value,
        tagType: tagByValue.get(String(item.value)) || '',
      }));
      patchFieldProps(field, {
        ...(current || resolveFieldProps(field)),
        options,
      });
    } catch (error) {
      console.error('加载字典选项失败:', error);
    }
  },
  { immediate: true },
);

function selectSlot(blockId: string, slot: KanbanCardSlot) {
  selectedSlot.value = { blockId, slot };
  const block = getBlock(blockId);
  const isMultiFieldMain =
    slot === 'main' && (block?.type === 'tags' || block?.type === 'fields');
  if (!isMultiFieldMain) {
    const key = getSlotField(selectedSlot.value);
    selectedPropField.value = key || null;
    if (key) ensureFieldProps(key);
  }
}

function selectPropField(field: string) {
  selectedPropField.value = field;
  ensureFieldProps(field);
}

function blockTypeLabel(type: KanbanCardBlockType) {
  const map: Record<KanbanCardBlockType, string> = {
    header: $t('form-manager.views.kanbanDesigner.blocks.header'),
    tags: $t('form-manager.views.kanbanDesigner.blocks.tags'),
    text: $t('form-manager.views.kanbanDesigner.blocks.text'),
    fields: $t('form-manager.views.kanbanDesigner.blocks.fields'),
    footer: $t('form-manager.views.kanbanDesigner.blocks.footer'),
  };
  return map[type];
}

const selectedSlotLabel = computed(() => {
  const slotRef = selectedSlot.value;
  if (!slotRef) return '';
  const block = getBlock(slotRef.blockId);
  if (!block) return '';
  switch (slotRef.slot) {
    case 'cover':
      return $t('form-manager.listDesign.cardAreaIcon');
    case 'title':
      return $t('form-manager.listDesign.cardAreaTitle');
    case 'subtitle':
      return $t('form-manager.listDesign.cardAreaSubtitle');
    case 'left':
      return $t('form-manager.listDesign.cardAreaFooterLeft');
    case 'right':
      return $t('form-manager.listDesign.cardAreaFooterRight');
    default:
      return blockTypeLabel(block.type);
  }
});

/**
 * 从区块列表镜像出旧版 cardFields，保持向后兼容
 * （同类型多个区块时取第一个）。fieldProps 原样保留。
 */
function buildLegacyCardFields(
  blocks: FormViewKanbanCardBlock[],
  fieldProps: Record<string, FormViewKanbanCardFieldProps>,
) {
  const header = blocks.find((item) => item.type === 'header');
  const tags = blocks.find((item) => item.type === 'tags');
  const text = blocks.find((item) => item.type === 'text');
  const fieldsBlock = blocks.find((item) => item.type === 'fields');
  const footer = blocks.find((item) => item.type === 'footer');
  return {
    coverField: header?.coverField || '',
    subtitleField: header?.subtitleField || '',
    descriptionField: text?.field || '',
    tagFields: (tags?.fields || []).slice(0, 3),
    extraFields: (fieldsBlock?.fields || []).slice(0, 5),
    footerLeftField: footer?.leftField || '',
    footerRightField: footer?.rightField || '',
    fieldProps,
  };
}

/**
 * 单次 patch 提交区块变更（区块 + 旧字段镜像 + fieldProps + 其他 config 字段）。
 * 必须合并为一次提交：config 基于 props.modelValue，emit 后父组件 props
 * 在当前同步代码内不会更新，分多次 patch 会互相覆盖。
 */
function commitBlocks(
  blocks: FormViewKanbanCardBlock[],
  extraFieldProps?: Record<string, FormViewKanbanCardFieldProps>,
  configPatch?: Partial<FormViewKanbanConfig>,
) {
  const fieldProps = {
    ...(cardFields.value.fieldProps || {}),
    ...(extraFieldProps || {}),
  };
  const legacy = buildLegacyCardFields(blocks, fieldProps);
  patchConfig({
    ...(configPatch || {}),
    cardBlocks: blocks,
    cardFields: legacy,
    descriptionField: legacy.descriptionField,
  });
}

function clearSlot(blockId: string, slot: KanbanCardSlot) {
  const configPatch: Partial<FormViewKanbanConfig> = {};
  const blocks = cardBlocks.value.map((item) => {
    if (item.id !== blockId) return item;
    const next = { ...item };
    switch (slot) {
      case 'title':
        configPatch.titleField = '';
        break;
      case 'cover':
        next.coverField = '';
        break;
      case 'subtitle':
        next.subtitleField = '';
        break;
      case 'left':
        next.leftField = '';
        break;
      case 'right':
        next.rightField = '';
        break;
      case 'main':
        if (next.type === 'text') next.field = '';
        else next.fields = [];
        break;
    }
    return next;
  });
  commitBlocks(blocks, undefined, configPatch);
}

function assignFieldToSlot(field: FieldOption, slotRef: CardSlotRef) {
  const key = field.field;
  const block = getBlock(slotRef.blockId);
  if (!block) return;

  const defaults: Partial<FormViewKanbanCardFieldProps> = {};
  if (slotRef.slot === 'cover' && isUserSelectorComponent(field.component)) {
    defaults.showAsAvatar = true;
  }

  const configPatch: Partial<FormViewKanbanConfig> = {};
  const blocks = cardBlocks.value.map((item) => {
    if (item.id !== block.id) return item;
    const next = { ...item };
    switch (slotRef.slot) {
      case 'title':
        configPatch.titleField = key;
        break;
      case 'cover':
        next.coverField = key;
        break;
      case 'subtitle':
        next.subtitleField = key;
        break;
      case 'left':
        next.leftField = key;
        break;
      case 'right':
        next.rightField = key;
        break;
      case 'main': {
        if (next.type === 'text') {
          next.field = key;
        } else if (next.type === 'tags' || next.type === 'fields') {
          const limit = KANBAN_CARD_BLOCK_FIELD_LIMITS[next.type];
          const current = [...(next.fields || [])];
          if (!current.includes(key) && current.length < limit) {
            next.fields = [...current, key];
          }
        }
        break;
      }
    }
    return next;
  });

  commitBlocks(blocks, { [key]: resolveFieldProps(key, defaults) }, configPatch);
  selectedPropField.value = key;
}

/** 找到第一个空插槽（按区块顺序；封面最后兜底） */
function findNextEmptySlot(): CardSlotRef | null {
  for (const block of cardBlocks.value) {
    switch (block.type) {
      case 'header': {
        if (!config.value.titleField) return { blockId: block.id, slot: 'title' };
        if (!block.subtitleField) return { blockId: block.id, slot: 'subtitle' };
        break;
      }
      case 'tags': {
        if ((block.fields || []).length < KANBAN_CARD_BLOCK_FIELD_LIMITS.tags) {
          return { blockId: block.id, slot: 'main' };
        }
        break;
      }
      case 'text': {
        if (!block.field) return { blockId: block.id, slot: 'main' };
        break;
      }
      case 'fields': {
        if ((block.fields || []).length < KANBAN_CARD_BLOCK_FIELD_LIMITS.fields) {
          return { blockId: block.id, slot: 'main' };
        }
        break;
      }
      case 'footer': {
        if (!block.leftField) return { blockId: block.id, slot: 'left' };
        if (!block.rightField) return { blockId: block.id, slot: 'right' };
        break;
      }
    }
  }
  const header = cardBlocks.value.find((item) => item.type === 'header');
  if (header && !header.coverField) {
    return { blockId: header.id, slot: 'cover' };
  }
  return null;
}

function handleAvailableFieldClick(field: FieldOption) {
  let target = selectedSlot.value;
  if (!target || !getBlock(target.blockId)) {
    target = findNextEmptySlot();
    if (!target) return;
    selectedSlot.value = target;
  }
  assignFieldToSlot(field, target);
}

function removeBlockField(blockId: string, index: number) {
  const blocks = cardBlocks.value.map((item) => {
    if (item.id !== blockId) return item;
    const fields = [...(item.fields || [])];
    fields.splice(index, 1);
    return { ...item, fields };
  });
  commitBlocks(blocks);
}

// ── 区块增删排序 ──

const ADDABLE_BLOCK_TYPES: KanbanCardBlockType[] = [
  'tags',
  'text',
  'fields',
  'footer',
];

function addBlock(type: KanbanCardBlockType) {
  commitBlocks([...cardBlocks.value, createKanbanCardBlock(type)]);
}

function removeBlock(blockId: string) {
  const block = getBlock(blockId);
  if (!block || block.type === 'header') return;
  commitBlocks(cardBlocks.value.filter((item) => item.id !== blockId));
  if (selectedSlot.value?.blockId === blockId) {
    selectedSlot.value = null;
    selectedPropField.value = null;
  }
}

function moveBlock(blockId: string, direction: -1 | 1) {
  const blocks = [...cardBlocks.value];
  const index = blocks.findIndex((item) => item.id === blockId);
  const target = index + direction;
  // header 固定在 0 位，其余区块在 1..len-1 范围内移动
  if (index <= 0 || target <= 0 || target >= blocks.length) return;
  const current = blocks[index]!;
  blocks[index] = blocks[target]!;
  blocks[target] = current;
  commitBlocks(blocks);
}

// ── 内置模板 ──

/** 当前区块结构匹配的模板 key（用于高亮） */
const activeTemplateKey = computed(() => {
  const types = cardBlocks.value.map((item) => item.type).join(',');
  return (
    KANBAN_CARD_TEMPLATES.find((tpl) => tpl.blockTypes.join(',') === types)?.key ||
    ''
  );
});

/** 应用模板：按类型顺序复用现有区块的字段配置，缺失的补空区块 */
function applyCardTemplate(templateKey: string) {
  const template = KANBAN_CARD_TEMPLATES.find((item) => item.key === templateKey);
  if (!template) return;
  const existing = [...cardBlocks.value];
  const used = new Set<string>();
  const blocks = template.blockTypes.map((type, index) => {
    const match = existing.find(
      (item) => item.type === type && !used.has(item.id),
    );
    if (match) {
      used.add(match.id);
      return { ...match };
    }
    return createKanbanCardBlock(type, `${template.key}-${type}-${index}`);
  });
  selectedSlot.value = null;
  selectedPropField.value = null;
  commitBlocks(blocks);
}

// ── 拖拽 ──

function handleDragStart(event: DragEvent, field: FieldOption) {
  draggingField.value = field;
  if (event.dataTransfer) {
    event.dataTransfer.effectAllowed = 'copy';
    event.dataTransfer.setData('text/plain', field.field);
  }
}

function handleDragEnd() {
  draggingField.value = null;
  dragOverSlot.value = null;
}

function handleDragEnter(blockId: string, slot: KanbanCardSlot) {
  if (draggingField.value) {
    dragOverSlot.value = { blockId, slot };
  }
}

function handleDragLeave() {
  dragOverSlot.value = null;
}

function handleDrop(event: DragEvent, blockId: string, slot: KanbanCardSlot) {
  event.preventDefault();
  if (!draggingField.value) return;
  assignFieldToSlot(draggingField.value, { blockId, slot });
  selectedSlot.value = { blockId, slot };
  draggingField.value = null;
  dragOverSlot.value = null;
}

function patchCardFields(partial: Partial<typeof cardFields.value>) {
  const next = {
    ...config.value.cardFields,
    ...partial,
    tagFields:
      partial.tagFields !== undefined
        ? partial.tagFields.slice(0, 3)
        : config.value.cardFields.tagFields,
    extraFields:
      partial.extraFields !== undefined
        ? partial.extraFields.slice(0, 5)
        : config.value.cardFields.extraFields,
    fieldProps:
      partial.fieldProps !== undefined
        ? { ...(config.value.cardFields.fieldProps || {}), ...partial.fieldProps }
        : config.value.cardFields.fieldProps || {},
  };
  patchConfig({
    cardFields: next,
    descriptionField: next.descriptionField,
  });
}

function patchCardDisplay(partial: Partial<typeof cardDisplay.value>) {
  patchConfig({
    cardDisplay: {
      ...config.value.cardDisplay,
      ...partial,
    },
  });
}

function normalizeSearchFields(fields: any[] | undefined) {
  const normalized = (fields || []).map((field) => ({
    ...field,
    type: field.type || field.queryType || 'like',
  }));
  return mapFilterFieldsFromData(normalized, availableFields.value);
}

function patchConfig(partial: Partial<FormViewKanbanConfig>) {
  const current = config.value;
  const next: FormViewKanbanConfig = {
    ...current,
    ...partial,
    dialog: partial.dialog ? { ...current.dialog, ...partial.dialog } : current.dialog,
    drawer: partial.drawer ? { ...current.drawer, ...partial.drawer } : current.drawer,
    page: partial.page ? { ...current.page, ...partial.page } : current.page,
    layout: partial.layout ? { ...current.layout, ...partial.layout } : current.layout,
    cardFields: partial.cardFields
      ? { ...current.cardFields, ...partial.cardFields }
      : current.cardFields,
    cardDisplay: partial.cardDisplay
      ? { ...current.cardDisplay, ...partial.cardDisplay }
      : current.cardDisplay,
  };
  syncConfig.value = next;
  emit('update:modelValue', next);
}

function addQueryField(field: FieldOption) {
  if (queryFields.value.find((f) => f.field === field.field)) return;
  queryFields.value = [
    ...queryFields.value,
    createListFilterFieldFromFormField(field),
  ];
}

function removeQueryField(index: number) {
  const next = [...queryFields.value];
  next.splice(index, 1);
  queryFields.value = next;
}

function toKanbanColumns(options: any[]): FormViewKanbanColumn[] {
  return options.map((option: any) => ({
    key: String(option?.value ?? option?.key ?? option?.label ?? ''),
    label: String(option?.label ?? option?.value ?? option?.key ?? ''),
    color: '',
  }));
}

function handleGroupFieldChange(value: unknown) {
  const groupField = String(value || '');
  const field = availableFields.value.find((item) => item.field === groupField);
  const options = Array.isArray(field?.options) ? field.options : [];
  patchConfig({
    groupField,
    columns: options.length > 0 ? toKanbanColumns(options) : config.value.columns,
  });
}

function addColumn() {
  const next: FormViewKanbanColumn[] = [
    ...(config.value.columns || []),
    {
      key: '',
      label: '',
      color: '',
    },
  ];
  patchConfig({ columns: next });
}

function removeColumn(index: number) {
  const next = [...(config.value.columns || [])];
  next.splice(index, 1);
  patchConfig({ columns: next });
}

function patchColumn(index: number, partial: Partial<FormViewKanbanColumn>) {
  const next = [...(config.value.columns || [])];
  const current = next[index];
  if (!current) return;
  next[index] = {
    ...current,
    ...partial,
  };
  patchConfig({ columns: next });
}

function importColumnsFromFieldOptions() {
  if (!hasGroupFieldOptions.value) {
    return;
  }
  patchConfig({ columns: toKanbanColumns(groupFieldOptions.value) });
}
</script>

<template>
  <div class="dark:bg-background-deep flex h-full min-h-0 w-full overflow-hidden">
    <!-- 左侧：查询字段 / 表单设置 -->
    <div
      class="bg-card flex h-[calc(100%-12px)] min-h-0 w-[320px] flex-col rounded-[8px]"
      :class="{ 'ml-4': !props.embedded }"
    >
      <div class="px-3 py-4 pb-0">
        <ZqTabs v-model="activeLeftTab" :items="leftTabItems" />
      </div>
      <div class="mt-3 min-h-0 flex-1 overflow-hidden">
        <div v-show="activeLeftTab === 'query'" class="h-full">
          <ElScrollbar class="h-full">
            <div class="p-4">
              <div class="border-border mb-4 flex items-center justify-between">
                <span class="text-muted-foreground text-xs">
                  {{ $t('form-manager.listDesign.querySelectionTip') }}
                </span>
                <ElCheckbox
                  v-if="availableFields.length > 0"
                  v-model="isQueryAllSelected"
                  :indeterminate="isQueryIndeterminate"
                  size="small"
                >
                  {{ $t('form-manager.listDesign.selectAll') }}
                </ElCheckbox>
              </div>
              <ElCheckboxGroup
                v-model="selectedQueryFieldKeys"
                class="flex flex-col gap-2"
              >
                <div
                  v-for="field in availableFields"
                  :key="field.field"
                  class="border-border bg-background hover:border-primary flex items-center rounded border p-3"
                >
                  <ElCheckbox :label="field.field" class="!mr-0 w-full">
                    <div class="flex flex-col">
                      <span class="text-foreground text-sm font-medium">
                        {{ field.label }}
                      </span>
                      <span class="text-muted-foreground text-xs">
                        {{ field.field }}
                      </span>
                    </div>
                  </ElCheckbox>
                </div>
              </ElCheckboxGroup>
              <div
                v-if="availableFields.length === 0"
                class="text-muted-foreground py-8 text-center"
              >
                {{ $t('form-manager.listDesign.noAvailableFields') }}
              </div>
            </div>
          </ElScrollbar>
        </div>

        <div v-show="activeLeftTab === 'formSettings'" class="h-full">
          <ElScrollbar class="h-full">
            <div class="px-4 pb-4">
              <ViewFormSettingsPanel
                v-model="viewFormSettings"
                :available-fields="availableFields"
                layout-route-only
              />
            </div>
          </ElScrollbar>
        </div>
      </div>
    </div>

    <!-- 右侧：查询配置 + 看板配置 -->
    <div class="min-h-0 flex-1 overflow-hidden">
      <ElScrollbar class="h-full">
        <div class="px-3">
          <ListQueryFieldsConfigPanel v-model:query-fields="queryFields" />

          <div
            class="bg-card mt-4 min-h-[420px] rounded-lg shadow-sm"
          >
            <div class="border-border border-b px-4 py-3">
              <h3 class="font-medium">
                {{ $t('form-manager.views.kanbanDesigner.kanbanConfigTitle') }}
              </h3>
            </div>
            <div class="p-4">
              <ElForm label-position="top" size="small" class="kanban-design-form">
                <!-- 上部分：基础设置 + 看板列 -->
                <section class="bg-muted/30 border-border mb-4 rounded-xl border p-4">
                  <div class="grid grid-cols-1 gap-4 xl:grid-cols-2">
                    <!-- 左侧：分组、加载、展示选项 -->
                    <div class="flex flex-col gap-4">
                      <div>
                        <h4 class="text-sm font-semibold">
                          {{ $t('form-manager.views.kanbanDesigner.basicSettingsTitle') }}
                        </h4>
                        <p class="text-muted-foreground mt-1 text-xs">
                          {{ $t('form-manager.views.kanbanDesigner.groupSectionDesc') }}
                        </p>
                      </div>

                      <div class="flex flex-col gap-3">
                        <div
                          class="border-border flex items-center justify-between gap-4 rounded-lg border px-3 py-2.5"
                        >
                          <div class="min-w-0">
                            <p class="text-sm font-medium">
                              {{ $t('form-manager.views.kanbanDesigner.groupField') }}
                              <span class="text-destructive">*</span>
                            </p>
                            <p class="text-muted-foreground mt-0.5 text-xs">
                              {{ $t('form-manager.views.kanbanDesigner.groupFieldHint') }}
                            </p>
                          </div>
                          <ElSelect
                            :model-value="config.groupField"
                            class="kanban-setting-control"
                            size="small"
                            filterable
                            :placeholder="$t('form-manager.views.kanbanDesigner.groupFieldPlaceholder')"
                            @update:model-value="handleGroupFieldChange"
                          >
                            <ElOption
                              v-for="item in availableFields"
                              :key="item.field"
                              :label="item.label"
                              :value="item.field"
                            />
                          </ElSelect>
                        </div>

                        <div
                          class="border-border flex items-center justify-between gap-4 rounded-lg border px-3 py-2.5"
                        >
                          <span class="text-sm">
                            {{ $t('form-manager.views.kanbanDesigner.pageSize') }}
                          </span>
                          <ElInputNumber
                            :model-value="config.pageSize || 200"
                            :min="20"
                            :max="2000"
                            size="small"
                            class="kanban-setting-number"
                            controls-position="right"
                            @update:model-value="patchConfig({ pageSize: Number($event || 200) })"
                          />
                        </div>

                        <div
                          class="border-border flex items-center justify-between gap-4 rounded-lg border px-3 py-2.5"
                        >
                          <div class="min-w-0">
                            <p class="text-sm font-medium">
                              {{ $t('form-manager.views.kanbanDesigner.showCount') }}
                            </p>
                            <p class="text-muted-foreground mt-0.5 text-xs">
                              {{ $t('form-manager.views.kanbanDesigner.showCountHint') }}
                            </p>
                          </div>
                          <ElSwitch
                            :model-value="config.showCount !== false"
                            @update:model-value="patchConfig({ showCount: !!$event })"
                          />
                        </div>

                        <div
                          class="border-border flex items-center justify-between gap-4 rounded-lg border px-3 py-2.5"
                        >
                          <span class="text-sm">
                            {{ $t('form-manager.views.kanbanDesigner.showCover') }}
                          </span>
                          <ElSwitch
                            :model-value="cardDisplay.showCover"
                            @update:model-value="patchCardDisplay({ showCover: !!$event })"
                          />
                        </div>

                        <div
                          class="border-border flex items-center justify-between gap-4 rounded-lg border px-3 py-2.5"
                        >
                          <span class="text-sm">
                            {{ $t('form-manager.views.kanbanDesigner.showFieldLabels') }}
                          </span>
                          <ElSwitch
                            :model-value="cardDisplay.showFieldLabels"
                            @update:model-value="
                              patchCardDisplay({ showFieldLabels: !!$event })
                            "
                          />
                        </div>
                      </div>
                    </div>

                    <!-- 右侧：看板列配置 -->
                    <div class="border-border flex min-h-0 flex-col xl:border-l xl:pl-4">
                      <div class="mb-3 flex flex-wrap items-start justify-between gap-3">
                        <div>
                          <div class="flex items-center gap-2">
                            <h4 class="text-sm font-semibold">
                              {{ $t('form-manager.views.kanbanDesigner.columns') }}
                            </h4>
                            <ElTag v-if="config.columns.length" size="small" effect="plain">
                              {{ config.columns.length }}
                            </ElTag>
                          </div>
                          <p class="text-muted-foreground mt-1 text-xs">
                            {{
                              hasGroupFieldOptions
                                ? $t('form-manager.views.kanbanDesigner.autoColumnsHint')
                                : $t('form-manager.views.kanbanDesigner.manualColumnsHint')
                            }}
                          </p>
                        </div>

                        <div class="flex flex-wrap gap-2">
                          <ElButton
                            v-if="hasGroupFieldOptions"
                            size="small"
                            :icon="RefreshCw"
                            @click="importColumnsFromFieldOptions"
                          >
                            {{ $t('form-manager.views.kanbanDesigner.resetColumns') }}
                          </ElButton>
                          <ElButton size="small" :icon="CirclePlus" @click="addColumn">
                            {{ $t('form-manager.views.kanbanDesigner.addColumn') }}
                          </ElButton>
                        </div>
                      </div>

                      <div
                        v-if="config.columns.length === 0"
                        class="border-border text-muted-foreground flex flex-1 items-center justify-center rounded-xl border border-dashed px-4 py-10 text-center text-sm"
                      >
                        {{
                          hasGroupFieldOptions
                            ? $t('form-manager.views.kanbanDesigner.noColumnsAuto')
                            : $t('form-manager.views.kanbanDesigner.noColumnsManual')
                        }}
                      </div>

                      <div
                        v-else
                        class="max-h-[360px] overflow-y-auto pr-1"
                      >
                        <div class="flex flex-col gap-2">
                          <article
                            v-for="(column, index) in config.columns || []"
                            :key="`${column.key}-${index}`"
                            class="border-border bg-card flex items-center gap-2 rounded-lg border px-2 py-2"
                          >
                            <ZqColorPicker
                              :model-value="column.color || ''"
                              show-alpha
                              class="shrink-0"
                              @update:model-value="
                                patchColumn(index, { color: String($event || '') })
                              "
                            />
                            <ElSelect
                              v-if="hasGroupFieldOptions"
                              :model-value="column.key"
                              class="kanban-column-key min-w-0 flex-1"
                              size="small"
                              :placeholder="$t('form-manager.views.kanbanDesigner.columnKey')"
                              @update:model-value="
                                patchColumn(index, { key: String($event || '') })
                              "
                            >
                              <ElOption
                                v-for="option in groupFieldOptions"
                                :key="String(option?.value ?? option?.key)"
                                :label="String(option?.label ?? option?.value ?? option?.key)"
                                :value="String(option?.value ?? option?.key ?? '')"
                              />
                            </ElSelect>
                            <ElInput
                              v-else
                              :model-value="column.key"
                              size="small"
                              class="kanban-column-key min-w-0 flex-1"
                              :placeholder="$t('form-manager.views.kanbanDesigner.columnKey')"
                              @update:model-value="
                                patchColumn(index, { key: String($event || '') })
                              "
                            />
                            <ElInput
                              :model-value="column.label"
                              size="small"
                              class="kanban-column-label min-w-0 flex-1"
                              :placeholder="$t('form-manager.views.kanbanDesigner.columnLabel')"
                              @update:model-value="
                                patchColumn(index, { label: String($event || '') })
                              "
                            />
                            <ElButton
                              text
                              type="danger"
                              size="small"
                              class="!min-w-0 shrink-0"
                              :icon="Trash2"
                              @click="removeColumn(index)"
                            />
                          </article>
                        </div>
                      </div>
                    </div>
                  </div>
                </section>

                <!-- 下部分：卡片内容设置 -->
                <section class="bg-muted/30 border-border rounded-xl border p-4">
                  <div class="mb-3">
                    <h4 class="text-sm font-semibold">
                      {{ $t('form-manager.views.kanbanDesigner.basicTitle') }}
                    </h4>
                    <p class="text-muted-foreground mt-1 text-xs">
                      {{ $t('form-manager.views.kanbanDesigner.basicDesc') }}
                    </p>
                  </div>

                  <SharedCardBlocksDesigner
                    v-model:card-blocks="cardBlocksModel"
                    v-model:title-field="titleFieldModel"
                    :available-fields="cardFieldPool"
                    show-accent
                    @select-field="onKanbanSelectField"
                    @assign-field="onKanbanAssignField"
                  >
                    <template #side>
                      <div
                        v-if="selectedCardFieldProps && selectedCardFieldMeta"
                        class="mb-4"
                      >
                        <div
                          class="text-muted-foreground mb-2 flex items-center justify-between text-xs"
                        >
                          <span>{{ $t('form-manager.listDesign.fieldProperties') }}</span>
                          <span class="text-primary">
                            {{ selectedCardFieldMeta.label }}
                            ({{ selectedCardFieldMeta.field }})
                          </span>
                        </div>
                        <div class="border-border bg-background rounded-lg border p-3">
                          <div class="flex flex-wrap items-center gap-x-4 gap-y-2">
                            <div
                              v-if="isRelationComponent(selectedCardFieldMeta.component)"
                              class="flex items-center gap-1"
                            >
                              <ElSwitch
                                :model-value="!!selectedCardFieldProps.showDisplayName"
                                size="small"
                                @update:model-value="
                                  updateSelectedFieldProp('showDisplayName', !!$event)
                                "
                              />
                              <span class="text-xs">
                                {{ $t('form-manager.listDesign.showDisplayName') }}
                              </span>
                            </div>

                            <div
                              v-if="isUserSelectorComponent(selectedCardFieldMeta.component)"
                              class="flex items-center gap-1"
                            >
                              <ElSwitch
                                :model-value="!!selectedCardFieldProps.showAsAvatar"
                                size="small"
                                @update:model-value="
                                  updateSelectedFieldProp('showAsAvatar', !!$event)
                                "
                              />
                              <span class="text-xs">
                                {{ $t('form-manager.listDesign.showAvatar') }}
                              </span>
                            </div>

                            <div
                              v-if="isOptionComponent(selectedCardFieldMeta.component)"
                              class="flex items-center gap-1"
                            >
                              <ElSwitch
                                :model-value="!!selectedCardFieldProps.showAsTag"
                                size="small"
                                @update:model-value="
                                  updateSelectedFieldProp('showAsTag', !!$event)
                                "
                              />
                              <span class="text-xs">
                                {{ $t('form-manager.listDesign.showAsTag') }}
                              </span>
                            </div>

                            <template v-if="selectedCardFieldProps.showAsTag">
                              <div class="flex items-center gap-1">
                                <span class="text-muted-foreground text-xs">
                                  {{ $t('form-manager.listDesign.tagEffect') }}
                                </span>
                                <ElSelect
                                  :model-value="selectedCardFieldProps.tagEffect || 'light'"
                                  size="small"
                                  class="!w-20"
                                  @update:model-value="
                                    updateSelectedFieldProp(
                                      'tagEffect',
                                      ($event || 'light') as 'dark' | 'light' | 'plain',
                                    )
                                  "
                                >
                                  <ElOption
                                    :label="$t('form-manager.listDesign.tagEffectLight')"
                                    value="light"
                                  />
                                  <ElOption
                                    :label="$t('form-manager.listDesign.tagEffectDark')"
                                    value="dark"
                                  />
                                  <ElOption
                                    :label="$t('form-manager.listDesign.tagEffectPlain')"
                                    value="plain"
                                  />
                                </ElSelect>
                              </div>
                              <div class="flex items-center gap-1">
                                <ElSwitch
                                  :model-value="!!selectedCardFieldProps.tagRound"
                                  size="small"
                                  @update:model-value="
                                    updateSelectedFieldProp('tagRound', !!$event)
                                  "
                                />
                                <span class="text-xs">
                                  {{ $t('form-manager.listDesign.tagRound') }}
                                </span>
                              </div>
                            </template>

                            <div class="bg-border mx-1 h-4 w-px" />

                            <div class="flex items-center gap-1">
                              <span class="text-muted-foreground text-xs">
                                {{ $t('form-manager.listDesign.formatter') }}
                              </span>
                              <ElSelect
                                :model-value="selectedCardFieldProps.formatter || 'none'"
                                size="small"
                                class="!w-24"
                                clearable
                                @update:model-value="
                                  updateSelectedFieldProp(
                                    'formatter',
                                    String($event || 'none'),
                                  )
                                "
                              >
                                <ElOption
                                  :label="$t('form-manager.listDesign.none')"
                                  value="none"
                                />
                                <ElOption
                                  :label="$t('form-manager.listDesign.formatDate')"
                                  value="date"
                                />
                                <ElOption
                                  :label="$t('form-manager.listDesign.formatDateTime')"
                                  value="datetime"
                                />
                                <ElOption
                                  :label="$t('form-manager.listDesign.formatMoney')"
                                  value="money"
                                />
                                <ElOption
                                  :label="$t('form-manager.listDesign.formatNumber')"
                                  value="number"
                                />
                                <ElOption
                                  :label="$t('form-manager.listDesign.formatPercent')"
                                  value="percent"
                                />
                              </ElSelect>
                            </div>

                            <div class="flex items-center gap-1">
                              <span class="text-muted-foreground text-xs">
                                {{ $t('form-manager.listDesign.prefix') }}
                              </span>
                              <ElInput
                                :model-value="selectedCardFieldProps.prefix || ''"
                                size="small"
                                class="!w-20"
                                @update:model-value="
                                  updateSelectedFieldProp('prefix', String($event || ''))
                                "
                              />
                            </div>
                            <div class="flex items-center gap-1">
                              <span class="text-muted-foreground text-xs">
                                {{ $t('form-manager.listDesign.suffix') }}
                              </span>
                              <ElInput
                                :model-value="selectedCardFieldProps.suffix || ''"
                                size="small"
                                class="!w-20"
                                @update:model-value="
                                  updateSelectedFieldProp('suffix', String($event || ''))
                                "
                              />
                            </div>
                          </div>
                        </div>
                      </div>
                      <div
                        v-else
                        class="text-muted-foreground mb-4 rounded-lg border border-dashed px-3 py-4 text-center text-xs"
                      >
                        {{ $t('form-manager.listDesign.selectCardFieldTip') }}
                      </div>
                    </template>
                  </SharedCardBlocksDesigner>
                </section>
              </ElForm>
            </div>
          </div>
        </div>
      </ElScrollbar>
    </div>
  </div>
</template>

<style scoped>
.kanban-design-form :deep(.kanban-form-item) {
  margin-bottom: 0;
}

.kanban-design-form :deep(.kanban-form-item .el-form-item__label) {
  padding: 0;
  margin-bottom: 6px;
  line-height: 1.4;
  font-weight: 500;
  color: var(--el-text-color-primary);
}

.kanban-design-form :deep(.kanban-form-item .el-form-item__content) {
  line-height: 1.4;
}

.kanban-setting-control {
  width: 168px;
  flex-shrink: 0;
}

.kanban-setting-number {
  width: 112px;
  flex-shrink: 0;
}

.kanban-column-key,
.kanban-column-label {
  min-width: 0;
}

.kanban-preview-card {
  min-height: 220px;
}

.kanban-preview-accent {
  width: 3px;
  flex-shrink: 0;
  background: var(--el-color-primary);
}

.card-drop-area {
  position: relative;
}

.kanban-block .block-toolbar {
  opacity: 0;
  transform: translateY(-60%);
  transition: opacity 0.15s;
  pointer-events: none;
}

.kanban-block:hover .block-toolbar {
  opacity: 1;
  pointer-events: auto;
}

.card-drop-area.selected {
  border-color: var(--el-color-primary) !important;
  background-color: var(--el-color-primary-light-9) !important;
}

.card-drop-area.drag-over {
  border-color: var(--el-color-success) !important;
  background-color: var(--el-color-success-light-9) !important;
  box-shadow: 0 0 0 2px var(--el-color-success-light-7) !important;
}

[draggable='true'] {
  user-select: none;
}

[draggable='true']:active {
  opacity: 0.5;
}
</style>
