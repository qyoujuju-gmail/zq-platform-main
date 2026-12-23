<script setup lang="ts">
import { ZqDialog } from '#/components/zq-dialog';
import { $t } from '@vben/locales';
import { computed, reactive, ref, watch } from 'vue';
import { ElForm, ElMessage } from 'element-plus';

import type { NestedChildTableConfig } from '../utils/nestedChildTables';
import {
  filterNestedChildRows,
  mergeNestedChildRows,
  resolveNestedChildDialogOptions,
} from '../utils/nestedChildTables';

import PreviewItem from './PreviewItem.vue';

const props = defineProps<{
  modelValue: boolean;
  nestedConfig: NestedChildTableConfig | null;
  /** 孙表 sub-table schema（含 children 列定义） */
  childSchema: any | null;
  /** 根表单 model（含扁平孙表数组） */
  rootModel: Record<string, any>;
  parentRowKey: string;
  formCode?: string;
  editId?: string;
  formReadonly?: boolean;
  fieldPermissions?: Record<string, any>;
  previewMode?: boolean | 'mobile' | 'pc';
  isEdit?: boolean;
}>();

const emit = defineEmits<{
  'update:modelValue': [value: boolean];
  confirm: [];
}>();

const visible = computed({
  get: () => props.modelValue,
  set: (val) => emit('update:modelValue', val),
});

const formRef = ref<InstanceType<typeof ElForm>>();
const dialogModel = reactive<Record<string, any>>({});
const localSchema = ref<any | null>(null);
const confirming = ref(false);

const dialogTitle = computed(() => {
  const cfg = props.nestedConfig;
  if (cfg?.buttonText) return cfg.buttonText;
  return (
    props.childSchema?.label ||
    cfg?.childTable ||
    $t('form-design.attribute.subTable.nestedDialogTitle')
  );
});

const dialogOptions = computed(() =>
  resolveNestedChildDialogOptions(props.nestedConfig),
);

function resetDialogModel() {
  const cfg = props.nestedConfig;
  const schema = props.childSchema;
  if (!cfg?.childTable || !schema) {
    localSchema.value = null;
    Object.keys(dialogModel).forEach((k) => delete dialogModel[k]);
    return;
  }

  const allRows = props.rootModel[cfg.childTable] || [];
  const filtered = filterNestedChildRows(
    allRows,
    cfg.parentFkField,
    props.parentRowKey,
  ).map((row) => {
    const next = JSON.parse(JSON.stringify(row));
    // 可编辑时进入编辑态，便于确认前走 ElForm 校验
    if (!props.formReadonly) {
      next._isEditing = true;
    } else {
      next._isEditing = false;
    }
    return next;
  });

  Object.keys(dialogModel).forEach((k) => delete dialogModel[k]);
  dialogModel[cfg.childTable] = filtered;

  // Dialog 内隐藏指向父行的外键列（确认时统一回写）；关闭分页避免未挂载页跳过校验
  const children = (schema.children || []).filter(
    (col: any) => col?.field !== cfg.parentFkField,
  );

  localSchema.value = {
    ...JSON.parse(JSON.stringify(schema)),
    children: JSON.parse(JSON.stringify(children)),
    props: {
      ...(schema.props || {}),
      nestHostOnly: false,
      nestedChildTables: [],
      displayMode: schema.props?.displayMode || 'table',
      pagination: false,
    },
    // 隐藏子表外层标题（Dialog 已有标题）；列头/字段 label 由 PreviewItem 单独渲染
    hideLabel: true,
  };
}

watch(
  () => props.modelValue,
  (open) => {
    if (open) {
      resetDialogModel();
    }
  },
);

async function handleConfirm() {
  if (props.formReadonly) {
    visible.value = false;
    return;
  }
  const cfg = props.nestedConfig;
  if (!cfg?.childTable || !cfg.parentFkField || !props.parentRowKey) {
    visible.value = false;
    return;
  }

  confirming.value = true;
  try {
    if (formRef.value) {
      try {
        await formRef.value.validate();
      } catch {
        ElMessage.warning($t('form-manager.formRender.validateFailed'));
        return;
      }
    }

    const edited = dialogModel[cfg.childTable] || [];
    props.rootModel[cfg.childTable] = mergeNestedChildRows(
      props.rootModel[cfg.childTable],
      cfg.parentFkField,
      props.parentRowKey,
      edited,
    );
    emit('confirm');
    visible.value = false;
  } finally {
    confirming.value = false;
  }
}

function handleCancel() {
  visible.value = false;
}
</script>

<template>
  <ZqDialog
    v-model="visible"
    :title="dialogTitle"
    :width="dialogOptions.width"
    :content-height="dialogOptions.contentHeight"
    :default-fullscreen="dialogOptions.fullscreen"
    :draggable="dialogOptions.draggable"
    :close-on-click-modal="dialogOptions.closeOnClickModal"
    :close-on-press-escape="dialogOptions.closeOnPressEscape"
    :show-confirm-button="!formReadonly"
    :confirm-loading="confirming"
    :confirm-text="$t('common.confirm')"
    :cancel-text="formReadonly ? $t('common.close') : $t('common.cancel')"
    @confirm="handleConfirm"
    @cancel="handleCancel"
  >
    <div v-if="localSchema && nestedConfig" class="nested-sub-table-dialog">
      <ElForm
        ref="formRef"
        :model="dialogModel"
        label-position="top"
        :disabled="!!formReadonly"
        class="w-full"
      >
        <PreviewItem
          :item="localSchema"
          :model-value="dialogModel"
          :root-model="rootModel"
          :form-code="formCode"
          :edit-id="editId"
          :form-readonly="formReadonly"
          :field-permissions="fieldPermissions"
          :preview-mode="previewMode"
          :is-edit="isEdit"
        />
      </ElForm>
    </div>
    <div
      v-else
      class="text-muted-foreground flex h-40 items-center justify-center text-sm"
    >
      {{ $t('form-design.attribute.subTable.nestedDialogMissingSchema') }}
    </div>
  </ZqDialog>
</template>
