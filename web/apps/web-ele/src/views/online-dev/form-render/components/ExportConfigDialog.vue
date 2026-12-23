<script setup lang="ts">
import { ZqDialog } from '#/components/zq-dialog';
import { computed, ref, watch } from 'vue';

import { useI18n } from '@vben/locales';

import { ElAlert, ElCheckbox, ElCheckboxGroup, ElMessage } from 'element-plus';


interface Column {
  field: string;
  label: string;
}

interface Props {
  modelValue: boolean;
  columns: Column[];
  hasSubTables?: boolean;
  imageFields?: string[];
}

interface Emits {
  (e: 'update:modelValue', value: boolean): void;
  (
    e: 'confirm',
    config: {
      includeImages: boolean;
      exportAsZip: boolean;
      includeSubTables: boolean;
      selectedFields: string[];
    },
  ): void;
}

const props = withDefaults(defineProps<Props>(), {
  hasSubTables: false,
  imageFields: () => [],
});

const emit = defineEmits<Emits>();
const { t } = useI18n();

const visible = computed({
  get: () => props.modelValue,
  set: (value) => emit('update:modelValue', value),
});

const loading = ref(false);
const selectedFields = ref<string[]>([]);
const includeSubTables = ref(false);
const exportAsZip = ref(false);
// 导出图片文件（默认关）——本地补丁 §072
const includeImages = ref(false);

const imageFieldSet = computed(() => new Set(props.imageFields));

// 可用的列（排除内部字段，保留系统字段）
const availableColumns = computed(() => {
  return props.columns.filter((col) => {
    // 只排除内部字段，不排除系统字段
    const internalFields = ['is_deleted', 'sort'];
    if (internalFields.includes(col.field)) return false;
    return includeImages.value || !imageFieldSet.value.has(col.field);
  });
});

// 全选状态
const selectAll = computed({
  get: () => {
    const availableCount = availableColumns.value.length;
    const selectedCount = selectedFields.value.length;
    return availableCount > 0 && selectedCount === availableCount;
  },
  set: () => {},
});

// 半选状态
const indeterminate = computed(() => {
  const len = selectedFields.value.length;
  return len > 0 && len < availableColumns.value.length;
});

// 全选/取消全选
function handleSelectAll(checked: boolean) {
  selectedFields.value = checked
    ? availableColumns.value.map((col) => col.field)
    : [];
}

// 初始化时默认全选（包括子表）；ZIP 默认不勾选
watch(visible, (newVal) => {
  if (newVal) {
    includeImages.value = false;
    selectedFields.value = availableColumns.value.map((col) => col.field);
    includeSubTables.value = props.hasSubTables;
    exportAsZip.value = false;
  }
});

// 勾/不勾「导出图片文件」时同步字段勾选（本地补丁 §072）
watch(includeImages, (val) => {
  if (val) {
    // 图片导出与附件 ZIP 导出不能同时使用
    exportAsZip.value = false;
    const missing = availableColumns.value
      .map((col) => col.field)
      .filter((f) => !selectedFields.value.includes(f));
    selectedFields.value = [...selectedFields.value, ...missing];
  } else {
    selectedFields.value = selectedFields.value.filter(
      (f) => !imageFieldSet.value.has(f),
    );
  }
});

// 确认导出
function handleConfirm() {
  if (selectedFields.value.length === 0) {
    ElMessage.warning(t('form-manager.formData.export.selectFieldRequired'));
    return;
  }

  emit('confirm', {
    selectedFields: selectedFields.value,
    includeSubTables: includeSubTables.value,
    includeImages: includeImages.value,
    exportAsZip: exportAsZip.value,
  });
  visible.value = false;
}
</script>

<template>
  <ZqDialog
    v-model="visible"
    :title="t('form-manager.formData.export.title')"
    width="600px"
    :confirm-loading="loading"
    @confirm="handleConfirm"
  >
    <div class="export-config">
      <!-- 字段选择 -->
      <div class="config-section">
        <div class="section-header">
          <span class="section-title">{{
            t('form-manager.formData.export.selectFields')
          }}</span>
          <ElCheckbox
            v-model="selectAll"
            :indeterminate="indeterminate"
            @change="handleSelectAll"
          >
            {{ t('form-manager.formData.export.selectAll') }}
          </ElCheckbox>
        </div>
        <ElCheckboxGroup v-model="selectedFields" class="field-list">
          <ElCheckbox
            v-for="column in availableColumns"
            :key="column.field"
            :label="column.field"
          >
            {{ column.label }}
          </ElCheckbox>
        </ElCheckboxGroup>
      </div>

      <!-- 子表选项 -->
      <div v-if="hasSubTables" class="config-section">
        <div class="section-header">
          <span class="section-title">{{
            t('form-manager.formData.export.subTableOptions')
          }}</span>
        </div>
        <ElCheckbox v-model="includeSubTables">
          {{ t('form-manager.formData.export.includeSubTables') }}
        </ElCheckbox>
        <div v-if="includeSubTables" class="sub-table-tip">
          <ElAlert type="info" :closable="false" show-icon>
            <template #title>
              {{ t('form-manager.formData.export.subTableTip') }}
            </template>
          </ElAlert>
        </div>
      </div>

      <!-- 图片选项 -->
      <div class="config-section">
        <div class="section-header">
          <span class="section-title">图片选项</span>
        </div>
        <ElCheckbox v-model="includeImages"> 导出图片文件 </ElCheckbox>
        <div class="sub-table-tip">
          <ElAlert
            :type="includeImages ? 'warning' : 'info'"
            :closable="false"
            show-icon
          >
            <template #title>
              {{
                includeImages
                  ? '导出的是压缩包（Excel + 图片文件夹），单元格里存图片文件夹的相对路径；图片多时会自动分成多个压缩包'
                  : '不导出图片文件时，Excel 里不含图片列'
              }}
            </template>
          </ElAlert>
        </div>
      </div>

      <!-- ZIP 导出选项 -->
      <div class="config-section">
        <div class="section-header">
          <span class="section-title">{{
            t('form-manager.formData.export.formatOptions')
          }}</span>
        </div>
        <ElCheckbox v-model="exportAsZip" :disabled="includeImages">
          {{ t('form-manager.formData.export.exportAsZip') }}
        </ElCheckbox>
        <div v-if="exportAsZip" class="zip-export-tip">
          <ElAlert type="info" :closable="false" show-icon>
            <template #title>
              {{ t('form-manager.formData.export.exportAsZipTip') }}
            </template>
          </ElAlert>
        </div>
      </div>
    </div>
  </ZqDialog>
</template>

<style scoped lang="scss">
.export-config {
  .config-section {
    margin-bottom: 24px;

    &:last-child {
      margin-bottom: 0;
    }

    .section-header {
      display: flex;
      align-items: center;
      justify-content: space-between;
      margin-bottom: 12px;

      .section-title {
        font-size: 14px;
        font-weight: 500;
        color: var(--el-text-color-primary);
      }
    }

    .field-list {
      display: grid;
      grid-template-columns: repeat(2, 1fr);
      gap: 12px;
      max-height: 300px;
      overflow-y: auto;
      padding: 12px;
      background: var(--el-fill-color-lighter);
      border-radius: 4px;

      :deep(.el-checkbox) {
        margin-right: 0;
      }
    }

    .export-tip {
      margin-top: 12px;
    }

    .sub-table-tip,
    .zip-export-tip {
      margin-top: 12px;
    }
  }
}
</style>
