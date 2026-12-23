<script lang="ts" setup>
import { ZqDialog } from '#/components/zq-dialog';
import type { CodeSegment } from '#/components/zq-form/code-generator/types';

import { computed, ref, watch } from 'vue';

import { Minus, Plus } from '@vben/icons';
import { $t } from '@vben/locales';

import { ElButton, ElInput, ElMessage, ElTable, ElTableColumn } from 'element-plus';


import {
  findFormItemByField,
  loadFieldOptionsForAlias,
} from '../utils/codeCompositionHelpers';
import type { FormItemSchema } from '../store/formDesignStore';

interface AliasRow {
  id: string;
  key: string;
  label: string;
  alias: string;
  isCustom: boolean;
}

const visible = defineModel<boolean>('visible', { default: false });

const props = defineProps<{
  segment: CodeSegment | null;
  formItems: FormItemSchema[];
}>();

const emit = defineEmits<{
  confirm: [Record<string, string>];
}>();

const aliasRows = ref<AliasRow[]>([]);
const loading = ref(false);

const sourceItem = computed(() => {
  if (!props.segment?.sourceField) return null;
  return findFormItemByField(props.formItems, props.segment.sourceField);
});

function createRowId() {
  return `alias-${Date.now()}-${Math.random().toString(36).slice(2, 6)}`;
}

function buildRowsFromOptions(
  options: { key: string; label: string }[],
  aliasMap: Record<string, string>,
): AliasRow[] {
  const rows: AliasRow[] = options.map((opt) => ({
    id: createRowId(),
    key: opt.key,
    label: opt.label,
    alias: aliasMap[opt.key] || aliasMap[opt.label] || '',
    isCustom: false,
  }));

  const covered = new Set<string>();
  for (const row of rows) {
    covered.add(row.key);
    if (row.label) covered.add(row.label);
  }

  for (const [key, alias] of Object.entries(aliasMap)) {
    if (covered.has(key)) continue;
    rows.push({
      id: createRowId(),
      key,
      label: key,
      alias,
      isCustom: true,
    });
    covered.add(key);
  }

  return rows;
}

watch(visible, async (open) => {
  if (!open || !props.segment) return;

  loading.value = true;
  try {
    const item = sourceItem.value;
    const options = await loadFieldOptionsForAlias(item);
    const aliasMap = props.segment.aliasMap || {};

    aliasRows.value =
      options.length > 0
        ? buildRowsFromOptions(options, aliasMap)
        : Object.entries(aliasMap).map(([key, alias]) => ({
            id: createRowId(),
            key,
            label: key,
            alias,
            isCustom: true,
          }));

    if (aliasRows.value.length === 0) {
      aliasRows.value = [
        { id: createRowId(), key: '', label: '', alias: '', isCustom: true },
      ];
    }
  } finally {
    loading.value = false;
  }
});

function addCustomRow() {
  aliasRows.value.push({
    id: createRowId(),
    key: '',
    label: '',
    alias: '',
    isCustom: true,
  });
}

function removeCustomRow(row: AliasRow) {
  aliasRows.value = aliasRows.value.filter((item) => item.id !== row.id);
  if (aliasRows.value.length === 0) {
    addCustomRow();
  }
}

function handleConfirm() {
  const aliasMap: Record<string, string> = {};
  const seenKeys = new Set<string>();

  for (const row of aliasRows.value) {
    const mapKey = (row.isCustom ? row.key : row.key || row.label).trim();
    const alias = row.alias.trim();
    if (!mapKey || !alias) continue;

    if (seenKeys.has(mapKey)) {
      ElMessage.warning($t('form-design.codeComposition.aliasDuplicateKey'));
      return;
    }
    seenKeys.add(mapKey);
    aliasMap[mapKey] = alias;

    if (!row.isCustom && row.label && row.label !== mapKey) {
      aliasMap[row.label] = alias;
    }
  }

  emit('confirm', aliasMap);
  visible.value = false;
}
</script>

<template>
  <ZqDialog
    v-model="visible"
    :title="$t('form-design.codeComposition.aliasSettings')"
    width="640px"
    destroy-on-close
    :confirm-loading="loading"
    @confirm="handleConfirm"
  >
    <div class="mb-3 text-sm text-[var(--el-text-color-secondary)]">
      {{ $t('form-design.codeComposition.aliasSettingsTip') }}
    </div>

    <div class="mb-2 flex justify-end">
      <ElButton size="small" @click="addCustomRow">
        <Plus class="mr-1 size-4" />
        {{ $t('form-design.codeComposition.aliasAddCustom') }}
      </ElButton>
    </div>

    <ElTable v-loading="loading" :data="aliasRows" border size="small" max-height="360">
      <ElTableColumn
        :label="$t('form-design.codeComposition.aliasOptionValue')"
        min-width="200"
      >
        <template #default="{ row }">
          <span v-if="!row.isCustom" class="text-sm">{{ row.label || row.key }}</span>
          <ElInput
            v-else
            v-model="row.key"
            size="small"
            clearable
            :placeholder="$t('form-design.codeComposition.aliasCustomKeyPlaceholder')"
          />
        </template>
      </ElTableColumn>
      <ElTableColumn
        :label="$t('form-design.codeComposition.aliasCode')"
        min-width="160"
      >
        <template #default="{ row }">
          <ElInput
            v-model="row.alias"
            size="small"
            clearable
            :placeholder="$t('form-design.codeComposition.aliasCodePlaceholder')"
          />
        </template>
      </ElTableColumn>
      <ElTableColumn :label="$t('common.action')" width="72" align="center">
        <template #default="{ row }">
          <ElButton
            v-if="row.isCustom"
            link
            type="danger"
            size="small"
            @click="removeCustomRow(row)"
          >
            <Minus class="size-4" />
          </ElButton>
        </template>
      </ElTableColumn>
    </ElTable>
  </ZqDialog>
</template>
