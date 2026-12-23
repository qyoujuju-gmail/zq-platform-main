<script lang="ts" setup>
/**
 * 共用卡片区块运行时渲染（列表 Grid 卡片 / 看板列内卡片）
 */
import type { FormViewCardBlock, FormViewCardFieldProps } from '#/views/online-dev/form-manager/utils/card-blocks';

import { computed } from 'vue';

import { $t } from '@vben/locales';

import { ElTag } from 'element-plus';

import UserAvatar from '#/components/user-avatar/index.vue';
import {
  buildFormFieldDisplayView,
  formatFormFieldText,
} from '#/views/online-dev/form-render/utils/form-field-display-runtime';

export interface CardFieldMeta {
  label?: string;
  component?: string;
  options?: Array<{ label: string; value: any; tagType?: string; color?: string }>;
}

const props = withDefaults(
  defineProps<{
    blocks: FormViewCardBlock[];
    row: Record<string, any>;
    titleField?: string;
    showFieldLabels?: boolean;
    showCover?: boolean;
    /** 标题为空时的占位文案 */
    untitledText?: string;
    resolveFieldProps?: (field: string) => FormViewCardFieldProps;
    resolveFieldMeta?: (field: string) => CardFieldMeta | undefined;
    isUserSelectorField?: (field: string) => boolean;
  }>(),
  {
    titleField: '',
    showFieldLabels: true,
    showCover: true,
    untitledText: '',
    resolveFieldProps: () => ({}),
    resolveFieldMeta: () => undefined,
    isUserSelectorField: (field: string) => {
      // default: check meta component if provided via resolveFieldMeta
      return false;
    },
  },
);

const AVATAR_COLORS = [
  '#4e83fd',
  '#36b37e',
  '#ff991f',
  '#f54a45',
  '#8777d9',
  '#00b8d9',
];

function getFieldProps(field?: string): FormViewCardFieldProps {
  if (!field) return {};
  return props.resolveFieldProps(field) || {};
}

function getFieldMeta(field?: string): CardFieldMeta | undefined {
  if (!field) return undefined;
  return props.resolveFieldMeta(field);
}

function isUserField(field?: string): boolean {
  if (!field) return false;
  if (props.isUserSelectorField(field)) return true;
  const component = getFieldMeta(field)?.component || '';
  return ['user-select', 'user-selector', 'UserSelector'].includes(component);
}

function formatFieldText(field?: string): string {
  if (!field) return '';
  return formatFormFieldText(
    props.row,
    field,
    getFieldProps(field),
    getFieldMeta(field)?.options,
    $t,
  );
}

const titleText = computed(() => {
  const text = formatFieldText(props.titleField);
  if (text) return text;
  return props.untitledText || $t('form-manager.views.kanbanRuntime.untitled');
});

function getAvatarColor(name: string): string {
  let hash = 0;
  for (let i = 0; i < name.length; i++) {
    hash = name.charCodeAt(i) + ((hash << 5) - hash);
  }
  return AVATAR_COLORS[Math.abs(hash) % AVATAR_COLORS.length]!;
}

function coverShowsAvatar(coverField?: string): boolean {
  if (!coverField) return false;
  const showAsAvatar = getFieldProps(coverField).showAsAvatar;
  if (showAsAvatar === undefined) {
    return isUserField(coverField);
  }
  return !!showAsAvatar;
}

function isCoverUserAvatar(coverField?: string): boolean {
  if (!coverField || !coverShowsAvatar(coverField) || !isUserField(coverField)) {
    return false;
  }
  const raw = props.row[coverField];
  return raw !== null && raw !== undefined && raw !== '';
}

function shouldShowCardCover(coverField?: string): boolean {
  return props.showCover !== false && !!formatFieldText(coverField);
}

function getCoverRawValue(coverField?: string): any {
  if (!coverField) return undefined;
  return props.row[coverField];
}

interface CardTagView {
  key: string;
  label: string;
  color?: string;
  tagType?: 'danger' | 'info' | 'primary' | 'success' | 'warning';
  asTag: boolean;
  tagEffect: 'dark' | 'light' | 'plain';
  tagRound: boolean;
}

function getCardTags(tagFields: string[]): CardTagView[] {
  const tags: CardTagView[] = [];
  for (const field of tagFields || []) {
    const view = buildFormFieldDisplayView(props.row, field, {
      fieldProps: getFieldProps(field),
      metaOptions: getFieldMeta(field)?.options,
      isUserSelector: isUserField(field),
      translate: $t,
    });
    if (!view.text) continue;
    tags.push({
      key: `${field}-${view.text}`,
      label: view.text,
      asTag: view.asTag,
      tagEffect: view.tagEffect,
      tagRound: view.tagRound,
      tagType: view.tagType,
      color: view.color,
    });
    if (tags.length >= 3) break;
  }
  return tags;
}

interface CardExtraView {
  field: string;
  label: string;
  value: string;
  asTag: boolean;
  tagType?: 'danger' | 'info' | 'primary' | 'success' | 'warning';
  color?: string;
  tagEffect: 'dark' | 'light' | 'plain';
  tagRound: boolean;
}

function getCardExtraFields(extraFields: string[]): CardExtraView[] {
  return (extraFields || [])
    .map((field) => {
      const view = buildFormFieldDisplayView(props.row, field, {
        fieldProps: getFieldProps(field),
        metaOptions: getFieldMeta(field)?.options,
        isUserSelector: isUserField(field),
        translate: $t,
      });
      if (!view.text) return null;
      return {
        field,
        label: getFieldMeta(field)?.label || field,
        value: view.text,
        asTag: view.asTag,
        tagEffect: view.tagEffect,
        tagRound: view.tagRound,
        tagType: view.tagType,
        color: view.color,
      };
    })
    .filter(Boolean) as CardExtraView[];
}
</script>

<template>
  <div class="shared-card-blocks">
    <template v-for="block in blocks" :key="block.id">
      <!-- header -->
      <div v-if="block.type === 'header'" class="card-header-row">
        <slot
          name="cover"
          :field="block.coverField"
          :row="row"
          :show-avatar="coverShowsAvatar(block.coverField)"
          :is-user-avatar="isCoverUserAvatar(block.coverField)"
          :cover-text="formatFieldText(block.coverField)"
          :raw-value="getCoverRawValue(block.coverField)"
        >
          <UserAvatar
            v-if="isCoverUserAvatar(block.coverField)"
            :user-id="String(getCoverRawValue(block.coverField))"
            :size="28"
            :font-size="12"
            :shadow="false"
            :show-popover="false"
            auto-load
            class="card-avatar-user flex-shrink-0"
          />
          <span
            v-else-if="shouldShowCardCover(block.coverField)"
            class="card-avatar"
            :class="{ 'is-square': !coverShowsAvatar(block.coverField) }"
            :style="{
              background: getAvatarColor(formatFieldText(block.coverField)),
            }"
          >
            {{ formatFieldText(block.coverField).charAt(0) }}
          </span>
        </slot>

        <div class="card-header-text min-w-0 flex-1">
          <div class="card-title-row">
            <div class="card-title min-w-0 flex-1 truncate">
              <slot name="title" :text="titleText" :row="row" :field="titleField">
                {{ titleText }}
              </slot>
            </div>
            <div v-if="$slots['header-extra']" class="card-header-extra flex-shrink-0" @click.stop>
              <slot name="header-extra" :row="row"></slot>
            </div>
          </div>
          <div
            v-if="formatFieldText(block.subtitleField)"
            class="card-subtitle"
          >
            <slot
              name="subtitle"
              :text="formatFieldText(block.subtitleField)"
              :row="row"
              :field="block.subtitleField"
            >
              {{ formatFieldText(block.subtitleField) }}
            </slot>
          </div>
        </div>
      </div>

      <!-- tags -->
      <div
        v-else-if="block.type === 'tags' && getCardTags(block.fields || []).length"
        class="card-tags"
      >
        <template
          v-for="(tag, tagIndex) in getCardTags(block.fields || [])"
          :key="`${tag.key}-${tagIndex}`"
        >
          <ElTag
            v-if="tag.asTag"
            size="small"
            :effect="tag.tagEffect"
            :round="tag.tagRound"
            :type="tag.tagType || undefined"
            :color="tag.color || undefined"
          >
            {{ tag.label }}
          </ElTag>
          <span v-else class="card-tag-text">{{ tag.label }}</span>
        </template>
      </div>

      <!-- text -->
      <div
        v-else-if="block.type === 'text' && formatFieldText(block.field)"
        class="card-description"
      >
        <slot
          name="text"
          :text="formatFieldText(block.field)"
          :row="row"
          :field="block.field"
        >
          {{ formatFieldText(block.field) }}
        </slot>
      </div>

      <!-- fields -->
      <div
        v-else-if="
          block.type === 'fields' && getCardExtraFields(block.fields || []).length
        "
        class="card-extra-fields"
      >
        <div
          v-for="item in getCardExtraFields(block.fields || [])"
          :key="item.field"
          class="card-field-row"
        >
          <span v-if="showFieldLabels" class="card-field-label">
            {{ item.label }}
          </span>
          <ElTag
            v-if="item.asTag"
            size="small"
            :effect="item.tagEffect"
            :round="item.tagRound"
            :type="item.tagType || undefined"
            :color="item.color || undefined"
          >
            {{ item.value }}
          </ElTag>
          <span v-else class="card-field-text">{{ item.value }}</span>
        </div>
      </div>

      <!-- footer -->
      <div
        v-else-if="
          block.type === 'footer' &&
          (formatFieldText(block.leftField) || formatFieldText(block.rightField))
        "
        class="card-footer"
      >
        <span class="card-footer-text">
          {{ formatFieldText(block.leftField) }}
        </span>
        <span class="card-footer-text">
          {{ formatFieldText(block.rightField) }}
        </span>
      </div>
    </template>
  </div>
</template>

<style scoped>
.shared-card-blocks {
  display: flex;
  flex-direction: column;
  gap: 0;
  min-width: 0;
}

.card-header-row {
  display: flex;
  gap: 8px;
  align-items: flex-start;
  margin-bottom: 8px;
}

.card-title-row {
  display: flex;
  gap: 8px;
  align-items: center;
  justify-content: space-between;
}

.card-avatar {
  display: inline-flex;
  flex-shrink: 0;
  align-items: center;
  justify-content: center;
  width: 28px;
  height: 28px;
  font-size: 12px;
  font-weight: 600;
  color: #fff;
  border-radius: 999px;
}

.card-avatar.is-square {
  border-radius: 8px;
}

.card-title {
  font-size: 14px;
  font-weight: 600;
  line-height: 1.35;
  color: var(--el-text-color-primary);
}

.card-subtitle {
  margin-top: 2px;
  font-size: 12px;
  line-height: 1.35;
  color: var(--el-text-color-secondary);
}

.card-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
  margin-bottom: 8px;
}

.card-tag-text {
  font-size: 12px;
  color: var(--el-text-color-regular);
}

.card-description {
  margin-bottom: 8px;
  font-size: 12px;
  line-height: 1.5;
  color: var(--el-text-color-regular);
  display: -webkit-box;
  -webkit-line-clamp: 3;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.card-extra-fields {
  display: flex;
  flex-direction: column;
  gap: 4px;
  margin-bottom: 8px;
}

.card-field-row {
  display: flex;
  gap: 8px;
  align-items: center;
  min-width: 0;
  font-size: 12px;
}

.card-field-label {
  flex-shrink: 0;
  color: var(--el-text-color-secondary);
}

.card-field-text {
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  color: var(--el-text-color-regular);
}

.card-footer {
  display: flex;
  gap: 8px;
  align-items: center;
  justify-content: space-between;
  margin-top: 4px;
}

.card-footer-text {
  font-size: 12px;
  color: var(--el-text-color-secondary);
}
</style>
