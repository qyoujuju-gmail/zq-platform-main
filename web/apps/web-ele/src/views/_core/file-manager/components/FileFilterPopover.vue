<script setup lang="ts">
import { computed, ref, watch } from 'vue';

import { ListFilter } from '@vben/icons';
import { $t } from '@vben/locales';

import {
  ElButton,
  ElCheckbox,
  ElCheckboxGroup,
  ElPopover,
} from 'element-plus';

import {
  BROWSE_FILE_KINDS,
  type BrowseFileKind,
} from '../composables/browseQuery';

const props = defineProps<{
  modelValue: BrowseFileKind[];
  /** 高亮表示已启用非默认筛选 */
  active?: boolean;
}>();

const emit = defineEmits<{
  'update:modelValue': [value: BrowseFileKind[]];
  confirm: [value: BrowseFileKind[]];
}>();

const visible = ref(false);
const draft = ref<BrowseFileKind[]>([]);
const allChecked = ref(true);

const kindOptions = computed(() =>
  BROWSE_FILE_KINDS.map((kind) => ({
    value: kind,
    label: $t(`file-manager.filterKind.${kind}`),
  })),
);

const syncFromModel = () => {
  const kinds = [...(props.modelValue || [])];
  if (kinds.length === 0) {
    allChecked.value = true;
    draft.value = [];
  } else {
    allChecked.value = false;
    draft.value = kinds;
  }
};

watch(visible, (val) => {
  if (val) syncFromModel();
});

const handleAllChange = (checked: boolean | string | number) => {
  if (checked) {
    allChecked.value = true;
    draft.value = [];
  } else {
    // 取消「全部」后需勾选具体类型；若确认时仍为空则视为全部
    allChecked.value = false;
  }
};

const handleKindsChange = (val: Array<string | number | boolean>) => {
  const next = val.map(String) as BrowseFileKind[];
  draft.value = next;
  if (next.length === 0 || next.length >= BROWSE_FILE_KINDS.length) {
    allChecked.value = true;
    draft.value = [];
  } else {
    allChecked.value = false;
  }
};

const handleReset = () => {
  allChecked.value = true;
  draft.value = [];
};

const handleCancel = () => {
  visible.value = false;
};

const handleConfirm = () => {
  // 空选 / 全选具体类型 → 等价于「全部」（不传 fileKinds）
  let next = allChecked.value ? [] : [...draft.value];
  if (next.length === 0 || next.length >= BROWSE_FILE_KINDS.length) {
    next = [];
  }
  emit('update:modelValue', next);
  emit('confirm', next);
  visible.value = false;
};
</script>

<template>
  <ElPopover
    v-model:visible="visible"
    placement="bottom-end"
    :width="320"
    trigger="click"
    :show-arrow="false"
    teleported
    popper-class="file-filter-popper"
  >
    <template #reference>
      <ElButton
        circle
        size="default"
        :type="active || visible ? 'primary' : 'default'"
        :title="$t('file-manager.filter')"
      >
        <template #icon>
          <ListFilter class="size-4" />
        </template>
      </ElButton>
    </template>

    <div class="px-1 py-1">
      <div class="text-foreground mb-3 text-sm font-semibold">
        {{ $t('file-manager.filterTitle') }}
      </div>
      <div class="text-muted-foreground mb-2 text-xs">
        {{ $t('file-manager.filterFileType') }}
      </div>
      <div class="mb-4">
        <ElCheckbox
          :model-value="allChecked"
          class="mb-2"
          @change="handleAllChange"
        >
          {{ $t('file-manager.filterKind.all') }}
        </ElCheckbox>
        <ElCheckboxGroup
          :model-value="draft"
          class="grid grid-cols-2 gap-x-2 gap-y-1"
          @update:model-value="handleKindsChange"
        >
          <ElCheckbox
            v-for="opt in kindOptions"
            :key="opt.value"
            :label="opt.value"
          >
            {{ opt.label }}
          </ElCheckbox>
        </ElCheckboxGroup>
      </div>
      <div class="flex items-center justify-between gap-2">
        <ElButton @click="handleReset">
          {{ $t('common.reset') }}
        </ElButton>
        <div class="flex gap-2">
          <ElButton @click="handleCancel">
            {{ $t('file-manager.cancel') }}
          </ElButton>
          <ElButton type="primary" @click="handleConfirm">
            {{ $t('file-manager.confirm') }}
          </ElButton>
        </div>
      </div>
    </div>
  </ElPopover>
</template>

<style>
.file-filter-popper.el-popper {
  padding: 12px 14px !important;
  border-radius: 12px !important;
  border: 1px solid var(--el-border-color-lighter) !important;
  box-shadow: var(--el-box-shadow-dark) !important;
}
</style>
