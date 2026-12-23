<script lang="ts" setup>
/**
 * 共用卡片区块设计器（列表 / 看板 / 数据源）
 */
import type {
  CardBlockType,
  FormViewCardBlock,
} from '#/views/online-dev/form-manager/utils/card-blocks';

import { computed, ref, watch } from 'vue';

import {
  ArrowDown,
  ArrowUp,
  CirclePlus,
  Trash2,
} from '@vben/icons';
import { $t } from '@vben/locales';

import {
  ElButton,
  ElDropdown,
  ElDropdownItem,
  ElDropdownMenu,
  ElTag,
} from 'element-plus';

import {
  CARD_BLOCK_FIELD_LIMITS,
  CARD_BLOCK_TEMPLATES,
  createCardBlock,
} from '#/views/online-dev/form-manager/utils/card-blocks';

export type CardDesignerSlot =
  | 'cover'
  | 'left'
  | 'main'
  | 'right'
  | 'subtitle'
  | 'title';

export interface CardDesignerSlotRef {
  blockId: string;
  slot: CardDesignerSlot;
}

export interface CardDesignerFieldOption {
  field: string;
  label: string;
  component?: string;
}

const cardBlocks = defineModel<FormViewCardBlock[]>('cardBlocks', {
  required: true,
});
const titleField = defineModel<string>('titleField', { default: '' });

const props = withDefaults(
  defineProps<{
    availableFields?: CardDesignerFieldOption[];
    showAccent?: boolean;
    showTemplates?: boolean;
    showFieldPool?: boolean;
    showAddBlock?: boolean;
    previewClass?: string;
  }>(),
  {
    availableFields: () => [],
    showAccent: false,
    showTemplates: true,
    showFieldPool: true,
    showAddBlock: true,
    previewClass: 'w-full xl:w-[320px]',
  },
);

const emit = defineEmits<{
  (e: 'select-slot', value: CardDesignerSlotRef | null): void;
  (e: 'select-field', field: string | null): void;
  (e: 'assign-field', payload: { field: CardDesignerFieldOption; slot: CardDesignerSlotRef }): void;
}>();

const selectedSlot = ref<CardDesignerSlotRef | null>(null);
const selectedPropField = ref<string | null>(null);
const dragOverSlot = ref<CardDesignerSlotRef | null>(null);
const draggingField = ref<CardDesignerFieldOption | null>(null);

const ADDABLE_BLOCK_TYPES: CardBlockType[] = [
  'tags',
  'text',
  'fields',
  'footer',
];

function getFieldLabel(field?: string) {
  if (!field) return '';
  return (
    props.availableFields.find((item) => item.field === field)?.label || field
  );
}

function slotEquals(a: CardDesignerSlotRef | null, b: CardDesignerSlotRef | null) {
  return !!a && !!b && a.blockId === b.blockId && a.slot === b.slot;
}

function getBlock(blockId: string) {
  return cardBlocks.value.find((item) => item.id === blockId);
}

function isSlotFilled(blockId: string, slot: CardDesignerSlot) {
  const block = getBlock(blockId);
  if (!block) return false;
  switch (slot) {
    case 'title':
      return !!titleField.value;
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

function slotClass(blockId: string, slot: CardDesignerSlot) {
  const slotRef = { blockId, slot };
  return [
    isSlotFilled(blockId, slot)
      ? 'border-primary bg-primary/10'
      : 'border-border hover:border-primary',
    slotEquals(selectedSlot.value, slotRef) ? 'selected' : '',
    slotEquals(dragOverSlot.value, slotRef) ? 'drag-over' : '',
  ];
}

function getSlotField(slotRef: CardDesignerSlotRef | null): string {
  if (!slotRef) return '';
  const block = getBlock(slotRef.blockId);
  if (!block) return '';
  switch (slotRef.slot) {
    case 'title':
      return titleField.value || '';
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

function blockTypeLabel(type: CardBlockType) {
  const map: Record<CardBlockType, string> = {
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

const activeTemplateKey = computed(() => {
  const types = cardBlocks.value.map((item) => item.type).join(',');
  return (
    CARD_BLOCK_TEMPLATES.find((tpl) => tpl.blockTypes.join(',') === types)
      ?.key || ''
  );
});

function selectSlot(blockId: string, slot: CardDesignerSlot) {
  selectedSlot.value = { blockId, slot };
  const block = getBlock(blockId);
  const isMultiFieldMain =
    slot === 'main' && (block?.type === 'tags' || block?.type === 'fields');
  if (!isMultiFieldMain) {
    const key = getSlotField(selectedSlot.value);
    selectedPropField.value = key || null;
    emit('select-field', key || null);
  }
  emit('select-slot', selectedSlot.value);
}

function selectPropField(field: string) {
  selectedPropField.value = field;
  emit('select-field', field);
}

function commitBlocks(blocks: FormViewCardBlock[]) {
  cardBlocks.value = blocks;
}

function clearSlot(blockId: string, slot: CardDesignerSlot) {
  if (slot === 'title') {
    titleField.value = '';
    selectedPropField.value = null;
    emit('select-field', null);
    return;
  }
  const clearedField = getSlotField({ blockId, slot });
  commitBlocks(
    cardBlocks.value.map((item) => {
      if (item.id !== blockId) return item;
      const next = { ...item };
      switch (slot) {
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
    }),
  );
  if (
    !clearedField ||
    selectedPropField.value === clearedField ||
    slot === 'main'
  ) {
    selectedPropField.value = null;
  }
  emit('select-field', null);
}

function removeBlockField(blockId: string, index: number) {
  const block = getBlock(blockId);
  const removed = block?.fields?.[index];
  commitBlocks(
    cardBlocks.value.map((item) => {
      if (item.id !== blockId) return item;
      const fields = [...(item.fields || [])];
      fields.splice(index, 1);
      return { ...item, fields };
    }),
  );
  if (removed && selectedPropField.value === removed) {
    selectedPropField.value = null;
    emit('select-field', null);
  }
}

function assignFieldToSlot(
  field: CardDesignerFieldOption,
  slotRef: CardDesignerSlotRef,
) {
  const key = field.field;
  if (slotRef.slot === 'title') {
    titleField.value = key;
    selectedPropField.value = key;
    emit('select-field', key);
    emit('assign-field', { field, slot: slotRef });
    return;
  }

  commitBlocks(
    cardBlocks.value.map((item) => {
      if (item.id !== slotRef.blockId) return item;
      const next = { ...item };
      switch (slotRef.slot) {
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
            const limit = CARD_BLOCK_FIELD_LIMITS[next.type];
            const current = [...(next.fields || [])];
            if (!current.includes(key) && current.length < limit) {
              next.fields = [...current, key];
            }
          }
          break;
        }
      }
      return next;
    }),
  );
  selectedPropField.value = key;
  emit('select-field', key);
  emit('assign-field', { field, slot: slotRef });
}

function findNextEmptySlot(): CardDesignerSlotRef | null {
  for (const block of cardBlocks.value) {
    switch (block.type) {
      case 'header': {
        if (!titleField.value) return { blockId: block.id, slot: 'title' };
        if (!block.subtitleField)
          return { blockId: block.id, slot: 'subtitle' };
        break;
      }
      case 'tags': {
        if ((block.fields || []).length < CARD_BLOCK_FIELD_LIMITS.tags) {
          return { blockId: block.id, slot: 'main' };
        }
        break;
      }
      case 'text': {
        if (!block.field) return { blockId: block.id, slot: 'main' };
        break;
      }
      case 'fields': {
        if ((block.fields || []).length < CARD_BLOCK_FIELD_LIMITS.fields) {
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

function handleAvailableFieldClick(field: CardDesignerFieldOption) {
  let target = selectedSlot.value;
  if (!target || !getBlock(target.blockId)) {
    target = findNextEmptySlot();
    if (!target) return;
    selectedSlot.value = target;
    emit('select-slot', target);
  }
  assignFieldToSlot(field, target);
}

function addBlock(type: CardBlockType) {
  commitBlocks([...cardBlocks.value, createCardBlock(type)]);
}

function removeBlock(blockId: string) {
  const block = getBlock(blockId);
  if (!block || block.type === 'header') return;
  commitBlocks(cardBlocks.value.filter((item) => item.id !== blockId));
  if (selectedSlot.value?.blockId === blockId) {
    selectedSlot.value = null;
    selectedPropField.value = null;
    emit('select-slot', null);
    emit('select-field', null);
  }
}

function moveBlock(blockId: string, direction: -1 | 1) {
  const blocks = [...cardBlocks.value];
  const index = blocks.findIndex((item) => item.id === blockId);
  const target = index + direction;
  if (index <= 0 || target <= 0 || target >= blocks.length) return;
  const current = blocks[index]!;
  blocks[index] = blocks[target]!;
  blocks[target] = current;
  commitBlocks(blocks);
}

function applyCardTemplate(templateKey: string) {
  const template = CARD_BLOCK_TEMPLATES.find((item) => item.key === templateKey);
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
    return createCardBlock(type, `${template.key}-${type}-${index}`);
  });
  selectedSlot.value = null;
  selectedPropField.value = null;
  commitBlocks(blocks);
  emit('select-slot', null);
  emit('select-field', null);
}

function handleDragStart(event: DragEvent, field: CardDesignerFieldOption) {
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

function handleDragEnter(blockId: string, slot: CardDesignerSlot) {
  if (draggingField.value) {
    dragOverSlot.value = { blockId, slot };
  }
}

function handleDragLeave() {
  dragOverSlot.value = null;
}

function handleDrop(
  event: DragEvent,
  blockId: string,
  slot: CardDesignerSlot,
) {
  event.preventDefault();
  if (!draggingField.value) return;
  const slotRef = { blockId, slot };
  selectedSlot.value = slotRef;
  emit('select-slot', slotRef);
  assignFieldToSlot(draggingField.value, slotRef);
  draggingField.value = null;
  dragOverSlot.value = null;
}

watch(
  () => getSlotField(selectedSlot.value),
  (field) => {
    if (selectedSlot.value?.slot !== 'main') {
      emit('select-field', field || null);
    }
  },
);

defineExpose({
  selectedSlot,
  selectedPropField,
  selectedSlotLabel,
  selectSlot,
  selectPropField,
  getSlotField,
});
</script>

<template>
  <div class="shared-card-blocks-designer">
    <div v-if="showTemplates" class="mb-4">
      <div class="text-muted-foreground mb-2 text-xs">
        {{ $t('form-manager.views.kanbanDesigner.templates.title') }}
      </div>
      <div class="flex flex-wrap gap-2">
        <button
          v-for="tpl in CARD_BLOCK_TEMPLATES"
          :key="tpl.key"
          type="button"
          class="rounded-lg border px-3 py-2 text-left transition-colors"
          :class="
            activeTemplateKey === tpl.key
              ? 'border-primary bg-primary/5'
              : 'border-border bg-card hover:border-primary'
          "
          @click="applyCardTemplate(tpl.key)"
        >
          <div class="text-foreground text-xs font-medium">
            {{ $t(tpl.labelKey) }}
          </div>
          <div class="text-muted-foreground mt-0.5 text-[11px]">
            {{ $t(tpl.descKey) }}
          </div>
        </button>
      </div>
    </div>

    <div class="flex flex-col gap-6 xl:flex-row">
      <div class="flex-shrink-0" :class="previewClass">
        <div class="text-muted-foreground mb-2 text-xs">
          {{ $t('form-manager.listDesign.cardPreview') }}
        </div>
        <div
          class="card-preview border-border bg-background flex overflow-hidden rounded-lg border shadow-sm"
        >
          <div v-if="showAccent" class="card-preview-accent" />
          <div class="min-w-0 flex-1 p-3">
            <template
              v-for="(block, blockIndex) in cardBlocks"
              :key="block.id"
            >
              <div
                v-if="block.type === 'header'"
                class="mb-2 flex items-start gap-2"
              >
                <div
                  class="card-drop-area group relative flex h-8 w-8 flex-shrink-0 cursor-pointer items-center justify-center rounded-full border-2 border-dashed transition-colors"
                  :class="slotClass(block.id, 'cover')"
                  @click="selectSlot(block.id, 'cover')"
                  @drop="handleDrop($event, block.id, 'cover')"
                  @dragover.prevent
                  @dragenter="handleDragEnter(block.id, 'cover')"
                  @dragleave="handleDragLeave"
                >
                  <span
                    v-if="block.coverField"
                    class="text-primary truncate px-0.5 text-[10px] font-medium"
                  >
                    {{ getFieldLabel(block.coverField).charAt(0) }}
                  </span>
                  <span v-else class="text-muted-foreground text-[10px]">
                    {{ $t('form-manager.listDesign.cardAreaIcon') }}
                  </span>
                  <ElButton
                    v-if="block.coverField"
                    link
                    type="danger"
                    size="small"
                    class="!absolute -right-1 -top-1 !h-4 !w-4 !min-w-0 !rounded-full !p-0 opacity-0 group-hover:opacity-100"
                    @click.stop="clearSlot(block.id, 'cover')"
                  >
                    <Trash2 class="h-3 w-3" />
                  </ElButton>
                </div>
                <div class="min-w-0 flex-1">
                  <div
                    class="card-drop-area group relative mb-1 cursor-pointer rounded border-2 border-dashed px-2 py-1 transition-colors"
                    :class="slotClass(block.id, 'title')"
                    @click="selectSlot(block.id, 'title')"
                    @drop="handleDrop($event, block.id, 'title')"
                    @dragover.prevent
                    @dragenter="handleDragEnter(block.id, 'title')"
                    @dragleave="handleDragLeave"
                  >
                    <span
                      v-if="titleField"
                      class="text-primary text-sm font-medium"
                    >
                      {{ getFieldLabel(titleField) }}
                    </span>
                    <span v-else class="text-muted-foreground text-xs">
                      {{ $t('form-manager.listDesign.cardAreaTitle') }}
                      <span class="text-destructive">*</span>
                    </span>
                    <ElButton
                      v-if="titleField"
                      link
                      type="danger"
                      size="small"
                      class="!absolute -right-1 -top-1 !h-4 !w-4 !min-w-0 !rounded-full !p-0 opacity-0 group-hover:opacity-100"
                      @click.stop="clearSlot(block.id, 'title')"
                    >
                      <Trash2 class="h-3 w-3" />
                    </ElButton>
                  </div>
                  <div
                    class="card-drop-area group relative cursor-pointer rounded border-2 border-dashed px-2 py-1 transition-colors"
                    :class="slotClass(block.id, 'subtitle')"
                    @click="selectSlot(block.id, 'subtitle')"
                    @drop="handleDrop($event, block.id, 'subtitle')"
                    @dragover.prevent
                    @dragenter="handleDragEnter(block.id, 'subtitle')"
                    @dragleave="handleDragLeave"
                  >
                    <span
                      v-if="block.subtitleField"
                      class="text-primary text-xs"
                    >
                      {{ getFieldLabel(block.subtitleField) }}
                    </span>
                    <span v-else class="text-muted-foreground text-xs">
                      {{ $t('form-manager.listDesign.cardAreaSubtitle') }}
                    </span>
                    <ElButton
                      v-if="block.subtitleField"
                      link
                      type="danger"
                      size="small"
                      class="!absolute -right-1 -top-1 !h-4 !w-4 !min-w-0 !rounded-full !p-0 opacity-0 group-hover:opacity-100"
                      @click.stop="clearSlot(block.id, 'subtitle')"
                    >
                      <Trash2 class="h-3 w-3" />
                    </ElButton>
                  </div>
                </div>
              </div>

              <div v-else class="card-block relative mb-2 last:mb-0">
                <div
                  class="block-toolbar border-border bg-card absolute right-0 top-0 z-10 flex items-center gap-0.5 rounded-md border px-1 py-0.5 shadow-sm"
                >
                  <span class="text-muted-foreground px-1 text-[10px]">
                    {{ blockTypeLabel(block.type) }}
                  </span>
                  <ElButton
                    text
                    size="small"
                    class="!h-5 !w-5 !min-w-0 !p-0"
                    :disabled="blockIndex <= 1"
                    @click.stop="moveBlock(block.id, -1)"
                  >
                    <ArrowUp class="h-3 w-3" />
                  </ElButton>
                  <ElButton
                    text
                    size="small"
                    class="!h-5 !w-5 !min-w-0 !p-0"
                    :disabled="blockIndex >= cardBlocks.length - 1"
                    @click.stop="moveBlock(block.id, 1)"
                  >
                    <ArrowDown class="h-3 w-3" />
                  </ElButton>
                  <ElButton
                    text
                    type="danger"
                    size="small"
                    class="!h-5 !w-5 !min-w-0 !p-0"
                    @click.stop="removeBlock(block.id)"
                  >
                    <Trash2 class="h-3 w-3" />
                  </ElButton>
                </div>

                <div
                  v-if="block.type === 'tags'"
                  class="card-drop-area cursor-pointer rounded border-2 border-dashed px-2 py-2 transition-colors"
                  :class="slotClass(block.id, 'main')"
                  @click="selectSlot(block.id, 'main')"
                  @drop="handleDrop($event, block.id, 'main')"
                  @dragover.prevent
                  @dragenter="handleDragEnter(block.id, 'main')"
                  @dragleave="handleDragLeave"
                >
                  <div
                    v-if="(block.fields || []).length > 0"
                    class="flex flex-wrap gap-1"
                  >
                    <ElTag
                      v-for="(field, idx) in block.fields"
                      :key="field"
                      size="small"
                      closable
                      :effect="selectedPropField === field ? 'dark' : 'light'"
                      class="cursor-pointer"
                      @click.stop="
                        selectSlot(block.id, 'main');
                        selectPropField(field);
                      "
                      @close="removeBlockField(block.id, idx)"
                    >
                      {{ getFieldLabel(field) }}
                    </ElTag>
                  </div>
                  <span v-else class="text-muted-foreground text-xs">
                    {{ $t('form-manager.listDesign.cardAreaTags') }}
                    ({{
                      $t('form-manager.listDesign.cardAreaMaxTags', {
                        count: 3,
                      })
                    }})
                  </span>
                </div>

                <div
                  v-else-if="block.type === 'text'"
                  class="card-drop-area group relative cursor-pointer rounded border-2 border-dashed px-2 py-2 transition-colors"
                  :class="slotClass(block.id, 'main')"
                  @click="selectSlot(block.id, 'main')"
                  @drop="handleDrop($event, block.id, 'main')"
                  @dragover.prevent
                  @dragenter="handleDragEnter(block.id, 'main')"
                  @dragleave="handleDragLeave"
                >
                  <span v-if="block.field" class="text-primary text-xs">
                    {{ getFieldLabel(block.field) }}
                  </span>
                  <span v-else class="text-muted-foreground text-xs">
                    {{ $t('form-manager.listDesign.cardAreaDescription') }}
                  </span>
                  <ElButton
                    v-if="block.field"
                    link
                    type="danger"
                    size="small"
                    class="!absolute -right-1 -top-1 !h-4 !w-4 !min-w-0 !rounded-full !p-0 opacity-0 group-hover:opacity-100"
                    @click.stop="clearSlot(block.id, 'main')"
                  >
                    <Trash2 class="h-3 w-3" />
                  </ElButton>
                </div>

                <div
                  v-else-if="block.type === 'fields'"
                  class="card-drop-area cursor-pointer rounded border-2 border-dashed px-2 py-2 transition-colors"
                  :class="slotClass(block.id, 'main')"
                  @click="selectSlot(block.id, 'main')"
                  @drop="handleDrop($event, block.id, 'main')"
                  @dragover.prevent
                  @dragenter="handleDragEnter(block.id, 'main')"
                  @dragleave="handleDragLeave"
                >
                  <div
                    v-if="(block.fields || []).length > 0"
                    class="flex flex-col gap-1"
                  >
                    <div
                      v-for="(field, idx) in block.fields"
                      :key="field"
                      class="flex cursor-pointer items-center justify-between gap-2 rounded px-1 py-0.5"
                      :class="
                        selectedPropField === field
                          ? 'bg-primary/10'
                          : 'hover:bg-muted/50'
                      "
                      @click.stop="
                        selectSlot(block.id, 'main');
                        selectPropField(field);
                      "
                    >
                      <span class="text-primary truncate text-xs">
                        {{ getFieldLabel(field) }}
                      </span>
                      <ElButton
                        link
                        type="danger"
                        size="small"
                        class="!h-4 !min-w-0 !p-0"
                        @click.stop="removeBlockField(block.id, idx)"
                      >
                        <Trash2 class="h-3 w-3" />
                      </ElButton>
                    </div>
                  </div>
                  <span v-else class="text-muted-foreground text-xs">
                    {{ $t('form-manager.views.kanbanDesigner.extraFields') }}
                    ({{
                      $t('form-manager.views.kanbanDesigner.extraFieldsMax', {
                        count: 5,
                      })
                    }})
                  </span>
                </div>

                <div
                  v-else-if="block.type === 'footer'"
                  class="flex items-center justify-between gap-2"
                >
                  <div
                    class="card-drop-area group relative flex-1 cursor-pointer rounded border-2 border-dashed px-2 py-1 transition-colors"
                    :class="slotClass(block.id, 'left')"
                    @click="selectSlot(block.id, 'left')"
                    @drop="handleDrop($event, block.id, 'left')"
                    @dragover.prevent
                    @dragenter="handleDragEnter(block.id, 'left')"
                    @dragleave="handleDragLeave"
                  >
                    <span v-if="block.leftField" class="text-primary text-xs">
                      {{ getFieldLabel(block.leftField) }}
                    </span>
                    <span v-else class="text-muted-foreground text-xs">
                      {{ $t('form-manager.listDesign.cardAreaFooterLeft') }}
                    </span>
                    <ElButton
                      v-if="block.leftField"
                      link
                      type="danger"
                      size="small"
                      class="!absolute -right-1 -top-1 !h-4 !w-4 !min-w-0 !rounded-full !p-0 opacity-0 group-hover:opacity-100"
                      @click.stop="clearSlot(block.id, 'left')"
                    >
                      <Trash2 class="h-3 w-3" />
                    </ElButton>
                  </div>
                  <div
                    class="card-drop-area group relative flex-1 cursor-pointer rounded border-2 border-dashed px-2 py-1 text-right transition-colors"
                    :class="slotClass(block.id, 'right')"
                    @click="selectSlot(block.id, 'right')"
                    @drop="handleDrop($event, block.id, 'right')"
                    @dragover.prevent
                    @dragenter="handleDragEnter(block.id, 'right')"
                    @dragleave="handleDragLeave"
                  >
                    <span v-if="block.rightField" class="text-primary text-xs">
                      {{ getFieldLabel(block.rightField) }}
                    </span>
                    <span v-else class="text-muted-foreground text-xs">
                      {{ $t('form-manager.listDesign.cardAreaFooterRight') }}
                    </span>
                    <ElButton
                      v-if="block.rightField"
                      link
                      type="danger"
                      size="small"
                      class="!absolute -right-1 -top-1 !h-4 !w-4 !min-w-0 !rounded-full !p-0 opacity-0 group-hover:opacity-100"
                      @click.stop="clearSlot(block.id, 'right')"
                    >
                      <Trash2 class="h-3 w-3" />
                    </ElButton>
                  </div>
                </div>
              </div>
            </template>
          </div>
        </div>

        <ElDropdown
          v-if="showAddBlock"
          trigger="click"
          class="mt-2 w-full"
          @command="addBlock"
        >
          <ElButton size="small" :icon="CirclePlus" class="w-full">
            {{ $t('form-manager.views.kanbanDesigner.blocks.add') }}
          </ElButton>
          <template #dropdown>
            <ElDropdownMenu>
              <ElDropdownItem
                v-for="type in ADDABLE_BLOCK_TYPES"
                :key="type"
                :command="type"
              >
                {{ blockTypeLabel(type) }}
              </ElDropdownItem>
            </ElDropdownMenu>
          </template>
        </ElDropdown>

        <div class="text-muted-foreground mt-2 text-xs">
          {{ $t('form-manager.listDesign.cardFieldsTip') }}
        </div>
      </div>

      <div v-if="showFieldPool || $slots.side" class="min-w-0 flex-1">
        <slot name="side"></slot>

        <div v-if="showFieldPool">
          <div
            class="text-muted-foreground mb-2 flex items-center justify-between text-xs"
          >
            <span>{{ $t('form-manager.listDesign.listSelectionTip') }}</span>
            <span v-if="selectedSlotLabel" class="text-primary">
              {{ $t('form-manager.views.kanbanDesigner.selectedArea') }}:
              {{ selectedSlotLabel }}
            </span>
          </div>
          <div
            class="border-border bg-background max-h-[280px] overflow-auto rounded-lg border p-2"
          >
            <div
              v-if="availableFields.length === 0"
              class="text-muted-foreground py-8 text-center text-xs"
            >
              {{ $t('form-manager.listDesign.noAvailableFields') }}
            </div>
            <div
              v-for="field in availableFields"
              :key="field.field"
              class="border-border hover:border-primary mb-2 cursor-grab rounded border px-3 py-2 last:mb-0 active:cursor-grabbing"
              draggable="true"
              @dragstart="handleDragStart($event, field)"
              @dragend="handleDragEnd"
              @click="handleAvailableFieldClick(field)"
            >
              <div class="text-foreground text-sm font-medium">
                {{ field.label }}
              </div>
              <div class="text-muted-foreground text-xs">
                {{ field.field }}
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.card-preview {
  min-height: 220px;
}

.card-preview-accent {
  width: 3px;
  flex-shrink: 0;
  background: #bbbfc4;
}

.card-drop-area.selected {
  border-color: var(--el-color-primary);
  box-shadow: 0 0 0 1px var(--el-color-primary);
}

.card-drop-area.drag-over {
  border-color: var(--el-color-primary);
  background: color-mix(in srgb, var(--el-color-primary) 12%, transparent);
}

.card-block:hover .block-toolbar {
  opacity: 1;
}

.block-toolbar {
  opacity: 0;
  transition: opacity 0.15s ease;
}
</style>
