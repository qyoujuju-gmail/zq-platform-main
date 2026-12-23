<script lang="ts" setup>
import { ZqDialog } from '#/components/zq-dialog';
import type {
  CodeSegment,
  CodeSegmentType,
  FormFieldOption,
} from '#/components/zq-form/code-generator/types';

import { computed, ref, watch } from 'vue';

import { GripHorizontal, Minus, Plus } from '@vben/icons';
import { $t } from '@vben/locales';

import {
  ElButton,
  ElCheckbox,
  ElInput,
  ElInputNumber,
  ElOption,
  ElSelect,
  ElTable,
  ElTableColumn,
} from 'element-plus';
import draggable from 'vuedraggable';

import { previewCodeApi } from '#/api/core/code-generator';

import {
  createDefaultSegment,
  DEFAULT_V2_SEGMENTS,
} from '#/components/zq-form/code-generator/types';

import CodeAliasDialog from './CodeAliasDialog.vue';
import type { FormItemSchema } from '../store/formDesignStore';
import {
  filterFieldsForSegmentType,
  getSegmentPreviewValue,
  getSegmentTypeLabel,
} from '../utils/codeCompositionHelpers';

const visible = defineModel<boolean>('visible', { default: false });

const props = defineProps<{
  segments: CodeSegment[];
  separator?: string;
  formItems?: FormItemSchema[];
  availableFields?: FormFieldOption[];
}>();

const emit = defineEmits<{
  confirm: [CodeSegment[], string];
}>();

const localSegments = ref<CodeSegment[]>([]);
const localSeparator = ref('');
const selectedIds = ref<string[]>([]);
const addTypeVisible = ref(false);
const addType = ref<CodeSegmentType>('string');
const aliasVisible = ref(false);
const aliasSegment = ref<CodeSegment | null>(null);
const previewValues = ref<string[]>([]);
const previewCode = ref('');
let previewTimer: ReturnType<typeof setTimeout> | undefined;

const fieldOptions = computed(() => props.availableFields || []);
const fieldSegmentFields = computed(() =>
  filterFieldsForSegmentType(fieldOptions.value, 'field'),
);
const browseSegmentFields = computed(() =>
  filterFieldsForSegmentType(fieldOptions.value, 'browse'),
);

const hasSerial = computed(() =>
  localSegments.value.some((s) => s.type === 'serial'),
);

const segmentTypeOptions = computed(() => {
  const options: { label: string; value: CodeSegmentType }[] = [
    { label: $t('form-design.codeComposition.segmentTypes.string'), value: 'string' },
    { label: $t('form-design.codeComposition.segmentTypes.year'), value: 'year' },
    { label: $t('form-design.codeComposition.segmentTypes.month'), value: 'month' },
    { label: $t('form-design.codeComposition.segmentTypes.day'), value: 'day' },
    { label: $t('form-design.codeComposition.segmentTypes.field'), value: 'field' },
    // 浏览按钮段暂不支持，待运行时取值完善后再开放
    // { label: $t('form-design.codeComposition.segmentTypes.browse'), value: 'browse' },
  ];
  if (!hasSerial.value) {
    options.push({
      label: $t('form-design.codeComposition.segmentTypes.serial'),
      value: 'serial',
    });
  }
  return options;
});

const allSelected = computed({
  get: () =>
    localSegments.value.length > 0 &&
    selectedIds.value.length === localSegments.value.length,
  set: (val: boolean) => {
    selectedIds.value = val ? localSegments.value.map((s) => s.id) : [];
  },
});

watch(visible, (open) => {
  if (open) {
    localSegments.value = JSON.parse(
      JSON.stringify(props.segments?.length ? props.segments : DEFAULT_V2_SEGMENTS),
    );
    localSeparator.value = props.separator ?? '';
    selectedIds.value = [];
    refreshPreview();
  }
});

async function refreshPreview() {
  try {
    const res = await previewCodeApi({
      segments: localSegments.value,
      separator: localSeparator.value,
      form_context: {},
    });
    previewCode.value = res.code || '';
    previewValues.value = res.segment_values || [];
  } catch {
    previewValues.value = localSegments.value.map((seg) =>
      getSegmentPreviewValue(seg, {}, $t),
    );
    previewCode.value = previewValues.value.join(localSeparator.value);
  }
}

watch(localSegments, () => {
  if (previewTimer) clearTimeout(previewTimer);
  previewTimer = setTimeout(refreshPreview, 300);
}, { deep: true });
watch(localSeparator, () => {
  if (previewTimer) clearTimeout(previewTimer);
  previewTimer = setTimeout(refreshPreview, 300);
});

function toggleSelect(id: string, checked: boolean) {
  if (checked) {
    if (!selectedIds.value.includes(id)) selectedIds.value.push(id);
  } else {
    selectedIds.value = selectedIds.value.filter((x) => x !== id);
  }
}

function openAddDialog() {
  addType.value = 'string';
  addTypeVisible.value = true;
}

function confirmAddSegment() {
  if (addType.value === 'serial' && hasSerial.value) return;
  localSegments.value.push(createDefaultSegment(addType.value));
  addTypeVisible.value = false;
}

function removeSelected() {
  if (selectedIds.value.length === 0) return;
  localSegments.value = localSegments.value.filter(
    (s) => !selectedIds.value.includes(s.id),
  );
  selectedIds.value = [];
}

function openAliasSettings(segment: CodeSegment) {
  aliasSegment.value = segment;
  aliasVisible.value = true;
}

function handleAliasConfirm(aliasMap: Record<string, string>) {
  if (!aliasSegment.value) return;
  aliasSegment.value.aliasMap = aliasMap;
  aliasSegment.value.valueSource = 'alias';
}

function getFieldLabel(field?: string) {
  if (!field) return '';
  return fieldOptions.value.find((f) => f.field === field)?.label || field;
}

function handleConfirm() {
  if (!hasSerial.value) {
    localSegments.value.push(createDefaultSegment('serial'));
  }
  emit('confirm', JSON.parse(JSON.stringify(localSegments.value)), localSeparator.value);
  visible.value = false;
}
</script>

<template>
  <ZqDialog
    v-model="visible"
    :title="$t('form-design.codeComposition.title')"
    width="860px"
    destroy-on-close
    @confirm="handleConfirm"
  >
    <div class="mb-3 flex flex-wrap items-center gap-x-4 gap-y-2">
      <ElCheckbox v-model="allSelected">
        {{ $t('form-design.codeComposition.selectAll') }}
      </ElCheckbox>
      <div class="flex items-center gap-2">
        <span class="shrink-0 text-sm text-[var(--el-text-color-regular)]">
          {{ $t('form-design.attribute.codeGenerator.separator') }}
        </span>
        <ElInput
          v-model="localSeparator"
          size="small"
          class="w-32"
          :placeholder="$t('form-design.attribute.codeGenerator.separatorPlaceholder')"
        />
      </div>
      <div class="ml-auto flex gap-2">
        <ElButton type="primary" size="small" @click="openAddDialog">
          <Plus class="mr-1 size-4" />
          {{ $t('form-design.codeComposition.add') }}
        </ElButton>
        <ElButton
          size="small"
          :disabled="selectedIds.length === 0"
          @click="removeSelected"
        >
          <Minus class="mr-1 size-4" />
          {{ $t('form-design.codeComposition.remove') }}
        </ElButton>
      </div>
    </div>

    <div
      class="mb-1 grid grid-cols-[auto_auto_7rem_minmax(0,1fr)] items-center gap-x-2 gap-y-1 px-1 text-xs text-[var(--el-text-color-secondary)]"
    >
      <span />
      <span />
      <span>{{ $t('form-design.codeComposition.segmentType') }}</span>
      <span>{{ $t('form-design.codeComposition.segmentConfig') }}</span>
    </div>

    <draggable
      v-model="localSegments"
      item-key="id"
      handle=".drag-handle"
      class="space-y-2"
    >
      <template #item="{ element: segment }">
        <div
          class="grid grid-cols-[auto_auto_7rem_minmax(0,1fr)] items-center gap-x-2 rounded border border-[var(--el-border-color)] p-2"
        >
          <ElCheckbox
            :model-value="selectedIds.includes(segment.id)"
            @update:model-value="(val) => toggleSelect(segment.id, !!val)"
          />
          <GripHorizontal class="drag-handle size-4 cursor-move text-[var(--el-text-color-placeholder)]" />
          <span class="whitespace-nowrap text-sm font-medium leading-5">
            {{ getSegmentTypeLabel(segment.type, $t) }}
          </span>

          <div class="min-w-0">
            <ElInput
              v-if="segment.type === 'string'"
              v-model="segment.value"
              size="small"
              :placeholder="$t('form-design.codeComposition.stringPlaceholder')"
            />
            <ElSelect
              v-else-if="segment.type === 'year'"
              v-model="segment.yearFormat"
              size="small"
              class="w-full"
            >
              <ElOption value="YYYY" label="YYYY" />
              <ElOption value="YY" label="YY" />
            </ElSelect>
            <template v-else-if="segment.type === 'month' || segment.type === 'day'">
              <span class="text-sm text-[var(--el-text-color-secondary)]">
                {{ $t('form-design.codeComposition.currentDatePart') }}
              </span>
            </template>
            <div v-else-if="segment.type === 'field'" class="flex items-center gap-2">
              <ElSelect
                v-model="segment.sourceField"
                size="small"
                class="flex-1"
                filterable
                :placeholder="$t('form-design.codeComposition.selectField')"
              >
                <ElOption
                  v-for="f in fieldSegmentFields"
                  :key="f.field"
                  :value="f.field"
                  :label="f.label"
                />
              </ElSelect>
              <ElButton
                v-if="segment.sourceField"
                link
                type="primary"
                size="small"
                @click="openAliasSettings(segment)"
              >
                {{ $t('form-design.codeComposition.aliasSettings') }}
              </ElButton>
            </div>
            <div v-else-if="segment.type === 'browse'" class="flex items-center gap-2">
              <ElSelect
                v-model="segment.sourceField"
                size="small"
                class="flex-1"
                filterable
                :placeholder="$t('form-design.codeComposition.selectBrowseField')"
              >
                <ElOption
                  v-for="f in browseSegmentFields"
                  :key="f.field"
                  :value="f.field"
                  :label="f.label"
                />
              </ElSelect>
              <ElInput
                v-model="segment.browseCodeField"
                size="small"
                class="w-28"
                :placeholder="$t('form-design.codeComposition.browseCodeField')"
              />
            </div>
            <div v-else-if="segment.type === 'serial'" class="flex flex-wrap items-center gap-2">
              <ElInputNumber
                v-model="segment.seqLength"
                :min="1"
                :max="10"
                size="small"
                controls-position="right"
                class="!w-24"
              />
              <ElSelect v-model="segment.seqResetRule" size="small" class="min-w-[8.5rem]">
                <ElOption
                  value="by_composition"
                  :label="$t('form-design.codeComposition.resetByComposition')"
                />
                <ElOption
                  value="daily"
                  :label="$t('form-design.attribute.codeGenerator.resetRules.daily')"
                />
                <ElOption
                  value="monthly"
                  :label="$t('form-design.attribute.codeGenerator.resetRules.monthly')"
                />
                <ElOption
                  value="yearly"
                  :label="$t('form-design.attribute.codeGenerator.resetRules.yearly')"
                />
                <ElOption
                  value="never"
                  :label="$t('form-design.attribute.codeGenerator.resetRules.never')"
                />
              </ElSelect>
            </div>
          </div>
        </div>
      </template>
    </draggable>

    <div class="mt-4">
      <div class="mb-2 text-sm font-medium">
        {{ $t('form-design.codeComposition.preview') }}
      </div>
      <ElTable :data="[{}]" border size="small">
        <ElTableColumn
          v-for="(segment, index) in localSegments"
          :key="segment.id"
          :label="getSegmentTypeLabel(segment.type, $t)"
          min-width="120"
          show-overflow-tooltip
        >
          <template #default>
            <span class="text-[var(--el-color-warning)]">
              {{
                previewValues[index] ||
                (segment.type === 'field' || segment.type === 'browse'
                  ? getFieldLabel(segment.sourceField)
                  : getSegmentPreviewValue(segment, {}, $t))
              }}
            </span>
          </template>
        </ElTableColumn>
      </ElTable>
      <div
        v-if="previewCode"
        class="mt-2 text-sm text-[var(--el-text-color-secondary)]"
      >
        {{ $t('form-design.codeComposition.previewResult') }}: {{ previewCode }}
      </div>
    </div>

    <ZqDialog
      v-model="addTypeVisible"
      :title="$t('form-design.codeComposition.addField')"
      width="420px"
      append-to-body
      @confirm="confirmAddSegment"
    >
      <ElForm label-width="100px">
        <ElFormItem :label="$t('form-design.codeComposition.representation')">
          <ElSelect v-model="addType" class="w-full">
            <ElOption
              v-for="opt in segmentTypeOptions"
              :key="opt.value"
              :value="opt.value"
              :label="opt.label"
            />
          </ElSelect>
        </ElFormItem>
      </ElForm>
    </ZqDialog>

    <CodeAliasDialog
      v-model:visible="aliasVisible"
      :segment="aliasSegment"
      :form-items="formItems || []"
      @confirm="handleAliasConfirm"
    />
  </ZqDialog>
</template>
