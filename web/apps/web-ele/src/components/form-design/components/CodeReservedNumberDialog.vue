<script lang="ts" setup>
import { ZqDialog } from '#/components/zq-dialog';
import type { CodeSegment } from '#/components/zq-form/code-generator/types';

import { computed, ref, watch } from 'vue';

import { Edit, Plus, Trash2 } from '@vben/icons';
import { $t } from '@vben/locales';

import {
  ElButton,
  ElForm,
  ElFormItem,
  ElInput,
  ElMessage,
  ElOption,
  ElSelect,
  ElTable,
  ElTableColumn,
} from 'element-plus';

import {
  createCodeReservedApi,
  deleteCodeReservedApi,
  getCurrentSeqApi,
  listCodeReservedApi,
  type CodeReservedItem,
  updateCodeReservedApi,
} from '#/api/core/code-generator';

import type { FormItemSchema } from '#/components/form-design/store/formDesignStore';

import {
  findFormItemByField,
  getFieldSegmentValueOptions,
  getSegmentTypeLabel,
  validateReservedNumbersFormat,
} from '../utils/codeCompositionHelpers';

const visible = defineModel<boolean>('visible', { default: false });

const props = defineProps<{
  formCode?: string;
  fieldCode?: string;
  segments?: CodeSegment[];
  separator?: string;
  formItems?: FormItemSchema[];
}>();

const compositionContext = ref<Record<string, string>>({});
const currentSeq = ref<number | null>(null);
const nextSeq = ref<number | null>(null);
const compositionKey = ref('');
const compositionIncomplete = ref(true);
const reservedInput = ref('');
const descriptionInput = ref('');
const reservedList = ref<CodeReservedItem[]>([]);
const loading = ref(false);
const editId = ref<string | null>(null);

const nonSerialSegments = computed(() =>
  (props.segments || []).filter((s) => s.type !== 'serial'),
);

const editableSegments = computed(() =>
  nonSerialSegments.value.filter(
    (seg) =>
      (seg.type === 'field' || seg.type === 'browse') && !!seg.sourceField,
  ),
);

/** 是否存在需要用户选择值的动态段（选择框 / 浏览字段） */
const needsCompositionInput = computed(() => editableSegments.value.length > 0);

const formContext = computed(() => {
  const ctx: Record<string, any> = {};
  for (const seg of nonSerialSegments.value) {
    if (seg.type === 'field' || seg.type === 'browse') {
      if (seg.sourceField) {
        ctx[seg.sourceField] = compositionContext.value[seg.sourceField] ?? '';
      }
    }
  }
  return ctx;
});

function getSegmentLabel(segment: CodeSegment) {
  if (segment.type === 'field' || segment.type === 'browse') {
    const item = findFormItemByField(props.formItems || [], segment.sourceField || '');
    return item?.label || segment.sourceField || getSegmentTypeLabel(segment.type, $t);
  }
  return getSegmentTypeLabel(segment.type, $t);
}

function getFieldOptions(segment: CodeSegment) {
  return getFieldSegmentValueOptions(props.formItems || [], segment.sourceField);
}

watch(visible, async (open) => {
  if (!open) return;
  compositionContext.value = {};
  reservedInput.value = '';
  descriptionInput.value = '';
  editId.value = null;
  currentSeq.value = null;
  nextSeq.value = null;
  await loadReservedList();
});

watch(
  [compositionContext, () => props.segments, () => props.separator],
  async () => {
    await refreshCurrentSeq();
    await loadReservedList();
  },
  { deep: true },
);

async function refreshCurrentSeq() {
  if (!props.formCode || !props.fieldCode || !props.segments?.length) return;

  const pendingField = editableSegments.value.some(
    (seg) =>
      seg.sourceField && !compositionContext.value[seg.sourceField],
  );
  if (pendingField) {
    compositionIncomplete.value = true;
    compositionKey.value = '';
    currentSeq.value = null;
    nextSeq.value = null;
    return;
  }

  try {
    const res = await getCurrentSeqApi({
      segments: props.segments,
      form_code: props.formCode,
      field_code: props.fieldCode,
      separator: props.separator || '',
      form_context: formContext.value,
    });
    compositionIncomplete.value = !!res.incomplete;
    compositionKey.value = res.composition_key || '';
    currentSeq.value = res.current_seq ?? null;
    nextSeq.value = res.next_seq ?? null;
  } catch {
    compositionIncomplete.value = true;
  }
}

async function loadReservedList() {
  if (!props.formCode || !props.fieldCode) return;
  loading.value = true;
  try {
    reservedList.value = await listCodeReservedApi({
      form_code: props.formCode,
      field_code: props.fieldCode,
      composition_key: compositionKey.value || undefined,
    });
  } finally {
    loading.value = false;
  }
}

async function handleSave() {
  if (!props.formCode || !props.fieldCode) return;
  if (compositionIncomplete.value) {
    ElMessage.warning($t('form-design.codeReserved.completeCompositionFirst'));
    return;
  }
  if (!validateReservedNumbersFormat(reservedInput.value)) {
    ElMessage.warning($t('form-design.codeReserved.invalidFormat'));
    return;
  }

  try {
    if (editId.value) {
      await updateCodeReservedApi(editId.value, {
        reserved_numbers: reservedInput.value.trim(),
        description: descriptionInput.value,
      });
    } else {
      await createCodeReservedApi({
        form_code: props.formCode,
        field_code: props.fieldCode,
        composition_key: compositionKey.value,
        reserved_numbers: reservedInput.value.trim(),
        description: descriptionInput.value,
      });
    }
    ElMessage.success($t('form-design.message.saveSuccess'));
    reservedInput.value = '';
    descriptionInput.value = '';
    editId.value = null;
    await loadReservedList();
  } catch {
    ElMessage.error($t('form-design.codeReserved.saveFailed'));
  }
}

function handleEdit(row: CodeReservedItem) {
  editId.value = row.id;
  reservedInput.value = row.reserved_numbers;
  descriptionInput.value = row.description || '';
}

async function handleDelete(row: CodeReservedItem) {
  try {
    await deleteCodeReservedApi(row.id);
    ElMessage.success($t('form-design.codeReserved.deleteSuccess'));
    if (editId.value === row.id) resetForm();
    await loadReservedList();
  } catch {
    ElMessage.error($t('form-design.codeReserved.deleteFailed'));
  }
}

function resetForm() {
  editId.value = null;
  reservedInput.value = '';
  descriptionInput.value = '';
}
</script>

<template>
  <ZqDialog
    v-model="visible"
    :title="$t('form-design.codeReserved.title')"
    width="720px"
    destroy-on-close
    :show-footer="false"
  >
    <ElForm label-width="120px" size="small">
      <ElFormItem
        v-for="segment in editableSegments"
        :key="segment.id"
        :label="getSegmentLabel(segment)"
      >
        <ElSelect
          v-if="segment.type === 'field' && getFieldOptions(segment).length > 0"
          v-model="compositionContext[segment.sourceField || '']"
          class="max-w-md"
          filterable
          clearable
          :placeholder="$t('form-design.codeReserved.selectFieldValue')"
        >
          <ElOption
            v-for="opt in getFieldOptions(segment)"
            :key="opt.value"
            :value="opt.value"
            :label="opt.label"
          />
        </ElSelect>
        <ElInput
          v-else
          v-model="compositionContext[segment.sourceField || '']"
          class="max-w-md"
          :placeholder="segment.sourceField"
        />
      </ElFormItem>

      <ElFormItem :label="$t('form-design.codeReserved.compositionKey')">
        <ElInput
          :model-value="compositionKey"
          disabled
          class="max-w-md"
          :placeholder="
            needsCompositionInput && compositionIncomplete
              ? $t('form-design.codeReserved.completeCompositionTip')
              : ''
          "
        />
      </ElFormItem>

      <ElFormItem :label="$t('form-design.codeReserved.currentSeq')">
        <ElInput
          :model-value="compositionIncomplete ? '' : String(currentSeq ?? '')"
          disabled
          class="max-w-md"
        />
      </ElFormItem>
      <ElFormItem :label="$t('form-design.codeReserved.nextSeq')">
        <ElInput
          :model-value="compositionIncomplete ? '' : String(nextSeq ?? '')"
          disabled
          class="max-w-md"
        />
      </ElFormItem>
      <ElFormItem :label="$t('form-design.codeReserved.reservedNumbers')" required>
        <ElInput
          v-model="reservedInput"
          :placeholder="$t('form-design.codeReserved.formatPlaceholder')"
        />
      </ElFormItem>
      <ElFormItem :label="$t('form-design.codeReserved.description')">
        <ElInput v-model="descriptionInput" type="textarea" :rows="2" />
      </ElFormItem>
      <ElFormItem>
        <ElButton type="primary" @click="handleSave">
          <Plus v-if="!editId" class="mr-1 size-4" />
          <Edit v-else class="mr-1 size-4" />
          {{ editId ? $t('common.save') : $t('common.add') }}
        </ElButton>
        <ElButton v-if="editId" @click="resetForm">
          {{ $t('common.cancel') }}
        </ElButton>
      </ElFormItem>
    </ElForm>

    <div class="mt-4">
      <div class="mb-2 text-sm font-medium">
        {{ $t('form-design.codeReserved.listTitle') }}
      </div>
      <ElTable v-loading="loading" :data="reservedList" border size="small">
        <ElTableColumn
          prop="composition_key"
          :label="$t('form-design.codeReserved.compositionKey')"
          min-width="160"
          show-overflow-tooltip
        />
        <ElTableColumn
          prop="reserved_numbers"
          :label="$t('form-design.codeReserved.reservedNumbers')"
          min-width="140"
        />
        <ElTableColumn
          prop="description"
          :label="$t('form-design.codeReserved.description')"
          min-width="120"
          show-overflow-tooltip
        />
        <ElTableColumn :label="$t('common.action')" width="120" fixed="right">
          <template #default="{ row }">
            <ElButton link type="primary" size="small" @click="handleEdit(row)">
              <Edit class="size-4" />
            </ElButton>
            <ElButton link type="danger" size="small" @click="handleDelete(row)">
              <Trash2 class="size-4" />
            </ElButton>
          </template>
        </ElTableColumn>
      </ElTable>
    </div>
  </ZqDialog>
</template>
