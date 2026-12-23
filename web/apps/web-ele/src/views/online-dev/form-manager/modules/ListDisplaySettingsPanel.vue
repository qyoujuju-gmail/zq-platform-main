<script lang="ts" setup>
/**
 * 列表展示形态属性：table / card / split（list 与 dataSource 共用）
 */
import { computed } from 'vue';

import { $t } from '@vben/locales';

import {
  ElForm,
  ElFormItem,
  ElInput,
  ElInputNumber,
  ElOption,
  ElRadio,
  ElRadioGroup,
  ElSelect,
  ElSwitch,
} from 'element-plus';

import ListTypePicker from './ListTypePicker.vue';
import { ZqCollapsePanel } from '@zq/ui';

export interface ListDisplaySettingsModel {
  listType: 'card' | 'split' | 'table';
  split: {
    rightListType: 'card' | 'table';
    width: number;
    minWidth: number;
    maxWidth: number;
    collapsible: boolean;
    defaultCollapsed: boolean;
    submitMode: 'auto' | 'manual';
    showReset: boolean;
    showRightSearch: boolean;
    title: string;
  };
  table: {
    showPagination: boolean;
    useCursorPagination?: boolean;
    pageSize: number;
    showIndex: boolean;
    showSelection: boolean;
    stripe: boolean;
    border: boolean;
    size: 'default' | 'large' | 'small';
    height?: string;
    showSummary?: boolean;
    summaryType?: string;
    summaryPrecision?: number;
  };
  card: {
    columns: number;
    gap: number;
    shadow: 'always' | 'hover' | 'never';
    pageSize: number;
    showPagination: boolean;
    useCursorPagination?: boolean;
  };
  tree?: {
    enabled: boolean;
    parentField: string;
    lazy: boolean;
    defaultExpandAll: boolean;
    indent: number;
    checkStrictly: boolean;
  };
}

const settings = defineModel<ListDisplaySettingsModel>({ required: true });

const props = withDefaults(
  defineProps<{
    /** 树形父字段候选 */
    treeFieldOptions?: Array<{ field: string; label: string }>;
    showTree?: boolean;
    showSummary?: boolean;
    /** 显示游标分页开关（list 视图） */
    showCursorPagination?: boolean;
    /** 显示树形懒加载配置（list 视图） */
    showTreeLazy?: boolean;
  }>(),
  {
    treeFieldOptions: () => [],
    showTree: true,
    showSummary: true,
    showCursorPagination: false,
    showTreeLazy: false,
  },
);

const isTableMode = computed(
  () =>
    settings.value.listType === 'table' ||
    (settings.value.listType === 'split' &&
      settings.value.split.rightListType === 'table'),
);

const isCardMode = computed(
  () =>
    settings.value.listType === 'card' ||
    (settings.value.listType === 'split' &&
      settings.value.split.rightListType === 'card'),
);

function patchListType(value: ListDisplaySettingsModel['listType']) {
  settings.value = { ...settings.value, listType: value };
}

function patchSplit(partial: Partial<ListDisplaySettingsModel['split']>) {
  settings.value = {
    ...settings.value,
    split: { ...settings.value.split, ...partial },
  };
}

function patchTable(partial: Partial<ListDisplaySettingsModel['table']>) {
  settings.value = {
    ...settings.value,
    table: { ...settings.value.table, ...partial },
  };
}

function patchCard(partial: Partial<ListDisplaySettingsModel['card']>) {
  settings.value = {
    ...settings.value,
    card: { ...settings.value.card, ...partial },
  };
}

function patchTree(
  partial: Partial<NonNullable<ListDisplaySettingsModel['tree']>>,
) {
  if (!settings.value.tree) return;
  settings.value = {
    ...settings.value,
    tree: { ...settings.value.tree, ...partial },
  };
}
</script>

<template>
  <div class="list-display-settings flex flex-col mt-3  gap-3">
    <ZqCollapsePanel
      :title="$t('form-manager.listDesign.listType')"
      :default-expanded="true"
    >
      <ListTypePicker
        :model-value="settings.listType"
        @update:model-value="patchListType"
      />
    </ZqCollapsePanel>

    <ZqCollapsePanel
      v-if="settings.listType === 'split'"
      :title="$t('form-manager.listDesign.splitProperties')"
      :default-expanded="true"
    >
      <ElForm label-position="top" size="small">
        <ElFormItem :label="$t('form-manager.listDesign.rightListType')">
          <ElRadioGroup
            :model-value="settings.split.rightListType"
            @update:model-value="
              patchSplit({ rightListType: $event as 'card' | 'table' })
            "
          >
            <ElRadio value="table">Table</ElRadio>
            <ElRadio value="card">Card</ElRadio>
          </ElRadioGroup>
        </ElFormItem>
        <ElFormItem :label="$t('form-manager.listDesign.sidebarWidth')">
          <ElInputNumber
            :model-value="settings.split.width"
            :min="160"
            :max="600"
            @update:model-value="patchSplit({ width: $event ?? settings.split.width })"
          />
        </ElFormItem>
        <ElFormItem :label="$t('form-manager.listDesign.sidebarMinWidth')">
          <ElInputNumber
            :model-value="settings.split.minWidth"
            :min="120"
            :max="500"
            @update:model-value="
              patchSplit({ minWidth: $event ?? settings.split.minWidth })
            "
          />
        </ElFormItem>
        <ElFormItem :label="$t('form-manager.listDesign.sidebarMaxWidth')">
          <ElInputNumber
            :model-value="settings.split.maxWidth"
            :min="200"
            :max="800"
            @update:model-value="
              patchSplit({ maxWidth: $event ?? settings.split.maxWidth })
            "
          />
        </ElFormItem>
        <ElFormItem :label="$t('form-manager.listDesign.sidebarTitle')">
          <ElInput
            :model-value="settings.split.title"
            clearable
            :placeholder="$t('form-manager.listDesign.sidebarTitlePlaceholder')"
            @update:model-value="patchSplit({ title: $event })"
          />
        </ElFormItem>
        <div class="flex flex-wrap gap-4">
          <div class="flex items-center gap-1">
            <ElSwitch
              :model-value="settings.split.collapsible"
              size="small"
              @update:model-value="patchSplit({ collapsible: !!$event })"
            />
            <span class="text-xs">{{
              $t('form-manager.listDesign.sidebarCollapsible')
            }}</span>
          </div>
          <div class="flex items-center gap-1">
            <ElSwitch
              :model-value="settings.split.defaultCollapsed"
              size="small"
              @update:model-value="patchSplit({ defaultCollapsed: !!$event })"
            />
            <span class="text-xs">{{
              $t('form-manager.listDesign.sidebarDefaultCollapsed')
            }}</span>
          </div>
          <div class="flex items-center gap-1">
            <ElSwitch
              :model-value="settings.split.showReset"
              size="small"
              @update:model-value="patchSplit({ showReset: !!$event })"
            />
            <span class="text-xs">{{
              $t('form-manager.listDesign.showReset')
            }}</span>
          </div>
          <div class="flex items-center gap-1">
            <ElSwitch
              :model-value="settings.split.showRightSearch"
              size="small"
              @update:model-value="patchSplit({ showRightSearch: !!$event })"
            />
            <span class="text-xs">{{
              $t('form-manager.listDesign.showRightSearch')
            }}</span>
          </div>
        </div>
        <ElFormItem
          class="mt-2"
          :label="$t('form-manager.listDesign.submitMode')"
        >
          <ElRadioGroup
            :model-value="settings.split.submitMode"
            @update:model-value="
              patchSplit({ submitMode: $event as 'auto' | 'manual' })
            "
          >
            <ElRadio value="auto">{{
              $t('form-manager.listDesign.submitModeAuto')
            }}</ElRadio>
            <ElRadio value="manual">{{
              $t('form-manager.listDesign.submitModeManual')
            }}</ElRadio>
          </ElRadioGroup>
        </ElFormItem>
      </ElForm>
    </ZqCollapsePanel>

    <ZqCollapsePanel
      v-if="isTableMode"
      :title="$t('form-manager.listDesign.tableProperties')"
      :default-expanded="true"
    >
      <ElForm label-position="top" size="small">
        <div class="flex flex-wrap gap-4">
          <div class="flex items-center gap-1">
            <ElSwitch
              :model-value="settings.table.showPagination"
              size="small"
              @update:model-value="patchTable({ showPagination: !!$event })"
            />
            <span class="text-xs">{{
              $t('form-manager.listDesign.showPagination')
            }}</span>
          </div>
          <div class="flex items-center gap-1">
            <ElSwitch
              :model-value="settings.table.showIndex"
              size="small"
              @update:model-value="patchTable({ showIndex: !!$event })"
            />
            <span class="text-xs">{{
              $t('form-manager.listDesign.showIndex')
            }}</span>
          </div>
          <div class="flex items-center gap-1">
            <ElSwitch
              :model-value="settings.table.showSelection"
              size="small"
              @update:model-value="patchTable({ showSelection: !!$event })"
            />
            <span class="text-xs">{{
              $t('form-manager.listDesign.showSelection')
            }}</span>
          </div>
          <div class="flex items-center gap-1">
            <ElSwitch
              :model-value="settings.table.stripe"
              size="small"
              @update:model-value="patchTable({ stripe: !!$event })"
            />
            <span class="text-xs">{{
              $t('form-manager.listDesign.stripe')
            }}</span>
          </div>
          <div class="flex items-center gap-1">
            <ElSwitch
              :model-value="settings.table.border"
              size="small"
              @update:model-value="patchTable({ border: !!$event })"
            />
            <span class="text-xs">{{
              $t('form-manager.listDesign.border')
            }}</span>
          </div>
        </div>
        <div
          v-if="props.showCursorPagination && settings.table.showPagination"
          class="mt-2 flex items-center gap-1"
        >
          <ElSwitch
            :model-value="settings.table.useCursorPagination"
            size="small"
            @update:model-value="patchTable({ useCursorPagination: !!$event })"
          />
          <span class="text-xs">{{
            $t('form-manager.listDesign.useCursorPagination')
          }}</span>
        </div>
        <ElFormItem class="mt-2" :label="$t('form-manager.listDesign.pageSize')">
          <ElInputNumber
            :model-value="settings.table.pageSize"
            :min="1"
            :max="500"
            @update:model-value="patchTable({ pageSize: $event ?? settings.table.pageSize })"
          />
        </ElFormItem>
        <ElFormItem :label="$t('form-manager.listDesign.size')">
          <ElSelect
            :model-value="settings.table.size"
            class="w-full"
            @update:model-value="
              patchTable({ size: $event as 'default' | 'large' | 'small' })
            "
          >
            <ElOption
              :label="$t('form-manager.listDesign.sizeDefault')"
              value="default"
            />
            <ElOption
              :label="$t('form-manager.listDesign.sizeSmall')"
              value="small"
            />
            <ElOption
              :label="$t('form-manager.listDesign.sizeLarge')"
              value="large"
            />
          </ElSelect>
        </ElFormItem>
        <ElFormItem :label="$t('form-manager.listDesign.tableHeight')">
          <ElInput
            :model-value="settings.table.height"
            placeholder="auto"
            @update:model-value="patchTable({ height: $event })"
          />
        </ElFormItem>
        <template v-if="props.showSummary">
          <div class="mt-2 flex items-center gap-1">
            <ElSwitch
              :model-value="settings.table.showSummary"
              size="small"
              @update:model-value="patchTable({ showSummary: !!$event })"
            />
            <span class="text-xs">{{
              $t('form-manager.listDesign.showSummary')
            }}</span>
          </div>
          <template v-if="settings.table.showSummary">
            <ElFormItem :label="$t('form-manager.listDesign.summaryType')">
              <ElSelect
                :model-value="settings.table.summaryType"
                class="w-full"
                @update:model-value="patchTable({ summaryType: $event })"
              >
                <ElOption label="sum" value="sum" />
                <ElOption label="avg" value="avg" />
                <ElOption label="count" value="count" />
                <ElOption label="max" value="max" />
                <ElOption label="min" value="min" />
              </ElSelect>
            </ElFormItem>
            <ElFormItem :label="$t('form-manager.listDesign.summaryPrecision')">
              <ElInputNumber
                :model-value="settings.table.summaryPrecision"
                :min="0"
                :max="8"
                @update:model-value="
                  patchTable({
                    summaryPrecision: $event ?? settings.table.summaryPrecision,
                  })
                "
              />
            </ElFormItem>
          </template>
        </template>
        <template v-if="props.showTree && settings.tree">
          <div class="border-border pt-3">
            <div class="mb-2 flex items-center gap-2">
              <ElSwitch
                :model-value="settings.tree.enabled"
                size="small"
                @update:model-value="patchTree({ enabled: !!$event })"
              />
              <span class="text-xs">{{
                $t('form-manager.listDesign.treeConfig')
              }}</span>
            </div>
            <template v-if="settings.tree.enabled">
              <ElFormItem :label="$t('form-manager.listDesign.parentField')">
                <ElSelect
                  :model-value="settings.tree.parentField"
                  filterable
                  allow-create
                  class="w-full"
                  @update:model-value="patchTree({ parentField: $event })"
                >
                  <ElOption
                    v-for="f in props.treeFieldOptions"
                    :key="f.field"
                    :label="f.label"
                    :value="f.field"
                  />
                </ElSelect>
              </ElFormItem>
              <div class="flex flex-wrap gap-4">
                <div v-if="props.showTreeLazy" class="flex items-center gap-1">
                  <ElSwitch
                    :model-value="settings.tree.lazy"
                    size="small"
                    @update:model-value="patchTree({ lazy: !!$event })"
                  />
                  <span class="text-xs">{{
                    $t('form-manager.listDesign.lazyLoad')
                  }}</span>
                </div>
                <div
                  v-if="!props.showTreeLazy || !settings.tree.lazy"
                  class="flex items-center gap-1"
                >
                  <ElSwitch
                    :model-value="settings.tree.defaultExpandAll"
                    size="small"
                    @update:model-value="patchTree({ defaultExpandAll: !!$event })"
                  />
                  <span class="text-xs">{{
                    $t('form-manager.listDesign.defaultExpandAll')
                  }}</span>
                </div>
                <div class="flex items-center gap-1">
                  <ElSwitch
                    :model-value="settings.tree.checkStrictly"
                    size="small"
                    @update:model-value="patchTree({ checkStrictly: !!$event })"
                  />
                  <span class="text-xs">{{
                    $t('form-manager.listDesign.checkStrictly')
                  }}</span>
                </div>
              </div>
              <ElFormItem :label="$t('form-manager.listDesign.indent')">
                <ElInputNumber
                  :model-value="settings.tree.indent"
                  :min="8"
                  :max="48"
                  @update:model-value="
                    patchTree({ indent: $event ?? settings.tree!.indent })
                  "
                />
              </ElFormItem>
            </template>
          </div>
        </template>
      </ElForm>
    </ZqCollapsePanel>

    <ZqCollapsePanel
      v-if="isCardMode"
      :title="$t('form-manager.listDesign.cardProperties')"
      :default-expanded="true"
    >
      <ElForm label-position="top" size="small">
        <ElFormItem :label="$t('form-manager.listDesign.cardColumns')">
          <ElInputNumber
            :model-value="settings.card.columns"
            :min="1"
            :max="6"
            @update:model-value="patchCard({ columns: $event ?? settings.card.columns })"
          />
        </ElFormItem>
        <ElFormItem :label="$t('form-manager.listDesign.cardGap')">
          <ElInputNumber
            :model-value="settings.card.gap"
            :min="0"
            :max="48"
            @update:model-value="patchCard({ gap: $event ?? settings.card.gap })"
          />
        </ElFormItem>
        <ElFormItem :label="$t('form-manager.listDesign.cardShadow')">
          <ElSelect
            :model-value="settings.card.shadow"
            class="w-full"
            @update:model-value="
              patchCard({ shadow: $event as 'always' | 'hover' | 'never' })
            "
          >
            <ElOption label="hover" value="hover" />
            <ElOption label="always" value="always" />
            <ElOption label="never" value="never" />
          </ElSelect>
        </ElFormItem>
        <ElFormItem :label="$t('form-manager.listDesign.pageSize')">
          <ElInputNumber
            :model-value="settings.card.pageSize"
            :min="1"
            :max="200"
            @update:model-value="patchCard({ pageSize: $event ?? settings.card.pageSize })"
          />
        </ElFormItem>
        <div class="flex items-center gap-1">
          <ElSwitch
            :model-value="settings.card.showPagination"
            size="small"
            @update:model-value="patchCard({ showPagination: !!$event })"
          />
          <span class="text-xs">{{
            $t('form-manager.listDesign.showPagination')
          }}</span>
        </div>
        <div
          v-if="props.showCursorPagination && settings.card.showPagination"
          class="mt-2 flex items-center gap-1"
        >
          <ElSwitch
            :model-value="settings.card.useCursorPagination"
            size="small"
            @update:model-value="patchCard({ useCursorPagination: !!$event })"
          />
          <span class="text-xs">{{
            $t('form-manager.listDesign.useCursorPagination')
          }}</span>
        </div>
      </ElForm>
    </ZqCollapsePanel>
  </div>
</template>
