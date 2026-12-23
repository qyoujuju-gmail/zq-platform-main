<script setup lang="ts">
import { ZqDialog } from '#/components/zq-dialog';
import { $t } from '@vben/locales';
import { computed, provide, reactive, ref, watch } from 'vue';

import { ElForm, ElMessage } from 'element-plus';


import { resolveFormContainerStyle } from '#/utils/form-container-style';
import { applyItemDefaultValue } from '../utils/defaultValueResolver';
import { ensureSubmitCodeGenerators } from '../utils/ensureSubmitCodeGenerators';
import {
  ensureSubTableRowAutoUuid,
  normalizeNestedChildTables,
  resolveSubTablePkField,
} from '../utils/nestedChildTables';
import { getSubTableInitialRowCount } from '../utils/subTableHelpers';
import PreviewItem from './PreviewItem.vue';

const props = defineProps<{
  conf: any;
  formCode?: string;
}>();

const visible = ref(false);
const formData = reactive<any>({});
const formRef = ref();

const formItems = computed(() => props.conf?.items || []);

const formContainerStyle = computed(() =>
  resolveFormContainerStyle(props.conf || {}, {
    defaultPadding: 20,
    defaultMaxWidth: false,
    defaultBackground: 'transparent',
  }),
);

provide(
  'codeGeneratorFormItems',
  computed(() => formItems.value),
);
provide(
  'formDesignTableConfigs',
  computed(() => props.conf?.tableConfigs || []),
);

// 递归初始化数据
function initFormData(items: any[]) {
  items.forEach((item: any) => {
    if (item.type === 'grid') {
      item.columns.forEach((col: any) => {
        initFormData(col.children);
      });
    } else if (item.field) {
      if (applyItemDefaultValue(formData, item, item.options)) {
        // 已应用配置的默认值
      } else if (item.type === 'checkbox' || item.type === 'transfer') {
        formData[item.field] = [];
      } else if (['input-number', 'rate', 'slider'].includes(item.type)) {
        formData[item.field] = 0;
      } else if (item.type === 'switch') {
        formData[item.field] = false;
      } else if (item.type === 'code-editor' || item.type === 'zq-mark') {
        formData[item.field] = '';
      } else if (item.type === 'json-visual-editor') {
        formData[item.field] =
          item.props?.rootAsObject === false ? null : {};
      } else if (item.type === 'sub-table') {
        formData[item.field] = [];
        const min = getSubTableInitialRowCount(item.props);
        const hasNestedChildren =
          normalizeNestedChildTables(item.props?.nestedChildTables).length > 0;
        const pkField = resolveSubTablePkField(
          item,
          props.conf?.tableConfigs,
          'id',
        );
        for (let i = 0; i < min; i++) {
          const newRow: any = { _id: `${Date.now()}_${Math.random()}` };
          if (item.children) {
            item.children.forEach((col: any) => {
              const colDefaults: Record<string, any> = {};
              if (applyItemDefaultValue(colDefaults, col, col.options)) {
                newRow[col.field] = colDefaults[col.field];
              } else if (col.type === 'code-editor' || col.type === 'zq-mark') {
                newRow[col.field] = '';
              } else if (col.type === 'json-visual-editor') {
                newRow[col.field] =
                  col.props?.rootAsObject === false ? null : {};
              } else {
                newRow[col.field] = null;
              }
            });
          }
          if (hasNestedChildren) {
            ensureSubTableRowAutoUuid(newRow, pkField);
          }
          formData[item.field].push(newRow);
        }
      } else {
        formData[item.field] = null;
      }
    }
  });
}

// 初始化数据
watch(
  () => props.conf,
  (newConf) => {
    if (!newConf || !newConf.items) return;

    // 重置
    for (const key in formData) delete formData[key];

    initFormData(newConf.items);
  },
  { deep: true },
);

const open = () => {
  visible.value = true;
};

const handleSubmit = async () => {
  if (!formRef.value) return;
  try {
    await formRef.value.validate();
    if (props.formCode && props.conf?.items) {
      await ensureSubmitCodeGenerators(
        props.conf.items,
        formData,
        props.formCode,
      );
    }
    ElMessage.success($t('form-design.message.validateSuccess'));
    console.log($t('form-design.preview.submitData'), formData);
  } catch {
    ElMessage.error($t('form-design.message.validateError'));
  }
};

defineExpose({ open });
</script>

<template>
  <ZqDialog
    v-model="visible"
    :title="$t('form-design.previewLabel')"
    width="800px"
    max-height="60vh"
    :confirm-text="$t('form-design.preview.submit')"
    @confirm="handleSubmit"
  >
    <div :style="formContainerStyle">
      <ElForm
        ref="formRef"
        :model="formData"
        :label-width="`${conf.labelWidth}px`"
        :label-position="conf.labelPosition"
        :size="conf.size"
        :disabled="conf.disabled || false"
        :style="{
          '--el-form-item-margin-bottom': `${conf.itemSpacing || 18}px`,
        }"
      >
        <PreviewItem
          v-for="item in conf.items"
          :key="item.id"
          :item="item"
          :model-value="formData"
          :form-code="formCode"
          preview-mode
        />
      </ElForm>
    </div>

    <div class="bg-accent mt-4 rounded p-4">
      <div class="text-muted-foreground mb-2 text-sm font-bold">
        {{ $t('form-design.preview.formData') }} (v-model):
      </div>
      <pre class="text-muted-foreground overflow-auto text-xs">{{
        formData
      }}</pre>
    </div>
  </ZqDialog>
</template>
