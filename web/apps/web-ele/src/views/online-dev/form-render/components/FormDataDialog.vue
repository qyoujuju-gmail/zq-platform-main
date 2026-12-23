<script lang="ts" setup>
import { ZqDialog } from '#/components/zq-dialog';
import type { FieldPermissions, FormPermissions } from '#/api/online-dev/form-data-api';
import type { WorkflowListItem } from '#/api/online-dev/workflow';

import { computed, nextTick, onUnmounted, provide, reactive, ref, watch } from 'vue';

import { $t } from '@vben/locales';

import { ElButton, ElForm, ElInput, ElMessage } from 'element-plus';

import {
  createFormDataApi,
  getFieldPermissionsApi,
  getFormDataDetailApi,
  getFormPermissionsApi,
  updateFormDataApi,
} from '#/api/online-dev/form-data-api';
import { startWorkflowApi } from '#/api/online-dev/workflow';
import {
  subscribeAssistantClientActions,
  consumePendingFormFill,
  type ProposeFormFillAction,
} from '#/components/global-ai-assistant/composables/assistantClientActions';
import { confirmAssistantFormFill } from '#/components/global-ai-assistant/composables/confirmAssistantFormFill';
import { useFormRuntimeContext } from '#/components/global-ai-assistant/composables/useFormRuntimeContext';
import PreviewItem from '#/components/form-design/components/PreviewItem.vue';
import { ensureSubmitCodeGenerators } from '#/components/form-design/utils/ensureSubmitCodeGenerators';

import { ZqDrawer } from '#/components/zq-drawer';
import { executeFormLifecycleHooks, runFormLoadPipeline } from '#/utils/form-lifecycle-hooks';
import { getRowPk, getRowUiKey, resolveSubTablePkField } from '#/views/online-dev/form-render/utils/form-pk';
import { resolveFormContainerStyle } from '#/utils/form-container-style';
import { useFormData, normalizeMultipleFieldsInFormData } from '#/views/online-dev/form-manager/composables/useFormData';

interface DialogConfig {
  width?: string;
  fullscreen?: boolean;
  draggable?: boolean;
  closeOnClickModal?: boolean;
  closeOnPressEscape?: boolean;
}

interface DrawerConfig {
  size?: string;
  direction?: 'btt' | 'ltr' | 'rtl' | 'ttb';
  withHeader?: boolean;
  closeOnClickModal?: boolean;
  closeOnPressEscape?: boolean;
}

interface Props {
  modelValue: boolean;
  mode: 'add' | 'edit' | 'view';
  formCode: string;
  formConfig: any;
  editId?: null | string;
  containerType?: 'dialog' | 'drawer';
  dialogConfig?: DialogConfig;
  drawerConfig?: DrawerConfig;
  // 确认按钮显示
  showConfirmButton?: boolean;
  // 保存后行为：close-关闭返回列表, editMode-切换编辑模式, continueAdd-清空继续新增
  afterSaveAction?: 'close' | 'continueAdd' | 'editMode';
  // 发起流程相关
  formType?: 'normal' | 'workflow';
  enableStartWorkflowOnAdd?: boolean;
  boundWorkflows?: WorkflowListItem[];
  // 新增时的默认数据（用于子表单自动填充外键）
  defaultFormData?: Record<string, any>;
  /** 主表主键字段名，默认从 formConfig.tableConfigs 解析或 id */
  pkField?: string;
  /** 当前 list View id（助手上下文） */
  viewId?: string;
}

const props = withDefaults(defineProps<Props>(), {
  pkField: undefined,
});

const emit = defineEmits<{
  saved: [];
  'update:modelValue': [value: boolean];
}>();

const dialogVisible = computed({
  get: () => props.modelValue,
  set: (val) => emit('update:modelValue', val),
});

const loading = ref(false);
// 供 PreviewItem 判断「详情回填期间」：此时日期等依赖字段从空变成记录值，不能按用户手改来清空已选值。
// 要等到 watcher flush 完成（nextTick）后才解除，否则 loading=false 先于 watcher 执行会拦不住。
const formDialogHydrating = ref(false);
provide('formDataDialogHydrating', formDialogHydrating);
const formRef = ref();
const formData = reactive<Record<string, any>>({});
const fieldPermissions = ref<FieldPermissions>({});
const formPermissions = ref<FormPermissions>({
  view: false,
  add: false,
  edit: false,
  delete: false,
  export: false,
  import: false,
});
// 保存后不关闭时，新增切编辑用的内部状态
const currentEditId = ref<null | string>(null);
const currentMode = ref<'add' | 'edit' | 'view'>('add');

const resolvedPkField = computed(() => {
  if (props.pkField) return props.pkField;
  const configs = props.formConfig?.tableConfigs || [];
  const main = configs.find((t: any) => t.type === 'main') || configs[0];
  if (main?.fields) {
    const pks = main.fields
      .filter((f: any) => f.isPrimaryKey)
      .map((f: any) => f.name)
      .filter(Boolean);
    if (pks.length === 1) return pks[0];
  }
  return 'id';
});

/** 有效模式：保存后切编辑时用 currentMode */
const effectiveMode = computed(() =>
  props.mode === 'add' && currentMode.value === 'edit'
    ? 'edit'
    : props.mode,
);

const effectiveEditId = computed(
  () => props.editId || currentEditId.value || undefined,
);

const { initFormData, extractMainData, extractSubTables, resetFormData } =
  useFormData(formData);

const { patchContext: patchFormRuntimeContext, getContext: getFormRuntimeContext } =
  useFormRuntimeContext();

function syncDialogAssistantContext(visible: boolean) {
  if (!props.formCode) return;
  if (visible) {
    patchFormRuntimeContext({
      form_code: props.formCode,
      view_id: props.viewId,
      view_type: 'list',
      mode: effectiveMode.value,
      record_id: effectiveEditId.value,
      permissions: { ...formPermissions.value },
    });
    return;
  }
  // 仅当上下文仍是本弹窗写入的增改态时才恢复列表，避免误覆盖其它 Tab/页面
  const runtime = getFormRuntimeContext();
  if (
    !runtime ||
    runtime.form_code !== props.formCode ||
    (props.viewId && runtime.view_id && runtime.view_id !== props.viewId) ||
    (runtime.mode !== 'add' && runtime.mode !== 'edit')
  ) {
    return;
  }
  patchFormRuntimeContext({
    form_code: props.formCode,
    view_id: props.viewId,
    view_type: 'list',
    mode: 'list',
    record_id: undefined,
  });
}

function filterWritableFillValues(
  values: Record<string, unknown>,
): Record<string, unknown> {
  const accepted: Record<string, unknown> = {};
  for (const [key, value] of Object.entries(values || {})) {
    const field = String(key || '').trim();
    if (!field) continue;
    const perm = fieldPermissions.value?.[field];
    const ptype = String(perm?.permission_type || 'write').toLowerCase();
    if (ptype === 'hidden' || ptype === 'read' || ptype === 'masked') continue;
    accepted[field] = value;
  }
  return accepted;
}

async function handleAssistantFormFill(action: ProposeFormFillAction) {
  if (!dialogVisible.value) return;
  if (action.form_code !== props.formCode) return;
  if (effectiveMode.value !== 'add' && effectiveMode.value !== 'edit') return;
  if (isFormReadonly.value) return;
  if (effectiveMode.value === 'add' && !formPermissions.value.add) return;
  if (effectiveMode.value === 'edit' && !formPermissions.value.edit) return;

  const runtime = getFormRuntimeContext();
  // 已切到其它 view 时不要再弹确认
  if (
    props.viewId &&
    runtime?.view_id &&
    runtime.view_id !== props.viewId
  ) {
    return;
  }
  // 确保上下文仍是弹窗增改态
  syncDialogAssistantContext(true);

  const values = filterWritableFillValues(action.values || {});
  const keys = Object.keys(values);
  if (!keys.length) return;

  const confirmed = await confirmAssistantFormFill({
    values,
    formItems: formConf.value?.items,
  });
  if (!confirmed) return;

  Object.assign(formData, values);
  normalizeMultipleFieldsInFormData(formData, formConf.value?.items || []);
  ElMessage.success($t('global-ai-assistant.formFillApplied'));
}

const unsubscribeAssistantFill = subscribeAssistantClientActions((action) => {
  if (action.client_action !== 'propose_form_fill') return false;
  if (!dialogVisible.value) return false;
  void handleAssistantFormFill(action);
  return true;
});

onUnmounted(() => {
  unsubscribeAssistantFill();
});

// 对话框标题
const dialogTitle = computed(() => {
  const titles = {
    add: '新增数据',
    edit: '编辑数据',
    view: '查看数据',
  };
  return titles[effectiveMode.value];
});

// 是否只读模式（查看模式或无对应操作权限）
const isFormReadonly = computed(() => {
  const mode = effectiveMode.value;
  if (mode === 'view') {
    return true;
  }
  if (mode === 'edit' && !formPermissions.value.edit) {
    return true;
  }
  if (mode === 'add' && !formPermissions.value.add) {
    return true;
  }
  return false;
});

// 兼容原有只读判断（提交按钮等）
const isReadonly = computed(() => isFormReadonly.value);

// 表单配置
const formConf = computed(() => {
  return (
    props.formConfig || {
      items: [],
      labelWidth: 100,
      labelPosition: 'right',
      size: 'default',
    }
  );
});

const formContainerStyle = computed(() =>
  resolveFormContainerStyle(formConf.value, {
    defaultPadding: 0,
    defaultMaxWidth: false,
    defaultBackground: 'transparent',
  }),
);

provide(
  'codeGeneratorFormItems',
  computed(() => formConf.value?.items || []),
);
provide(
  'formDesignTableConfigs',
  computed(() => formConf.value?.tableConfigs || []),
);
provide('formRenderRef', formRef);

// 拉取并写入编辑/查看数据（供加载管线 fetchDetail 使用，失败时抛错）
async function applyFormDetail(editId: string) {
  const detail = await getFormDataDetailApi(props.formCode, editId);

  let mainData = detail.main;
  if (!mainData && !detail.main && typeof detail === 'object') {
    const { sub_tables, ...rest } = detail;
    mainData = rest;
  }

  if (mainData) {
    const trimmedData: Record<string, any> = {};
    Object.keys(mainData).forEach((key) => {
      const value = mainData[key];
      trimmedData[key] = typeof value === 'string' ? value.trim() : value;
    });
    Object.assign(formData, trimmedData);
  }

  const subTables = detail.sub_tables;
  if (subTables) {
    Object.keys(subTables).forEach((key) => {
      if (Array.isArray(subTables[key])) {
        const subPk = resolveSubTablePkField(
          { form_config: props.formConfig },
          key,
        );
        formData[key] = subTables[key].map((row: any) => ({
          ...row,
          _id: getRowUiKey(row, subPk),
          _isEditing: false,
        }));
      }
    });
  }

  normalizeMultipleFieldsInFormData(
    formData,
    formConf.value?.items || [],
  );
}

// 加载字段权限
async function loadFieldPermissions() {
  try {
    fieldPermissions.value = await getFieldPermissionsApi(props.formCode);
  } catch (error) {
    console.error('加载字段权限失败:', error);
    fieldPermissions.value = {};
  }
}

async function loadFormPermissions() {
  try {
    formPermissions.value = await getFormPermissionsApi(props.formCode);
  } catch (error) {
    console.error('加载表单权限失败:', error);
    formPermissions.value = {
      view: false,
      add: false,
      edit: false,
      delete: false,
      export: false,
      import: false,
    };
  }
}

// 监听弹窗打开/关闭：同步助手上下文（打开=增改模式，关闭=恢复列表）
watch(
  () => props.modelValue,
  async (visible) => {
    if (!visible) {
      syncDialogAssistantContext(false);
      return;
    }

    loading.value = true;
    formDialogHydrating.value = true;
    currentEditId.value = null;
    currentMode.value = props.mode;
    resetFormData();
    fieldPermissions.value = {};
    let applyPendingFill = false;

    try {
      await Promise.all([loadFieldPermissions(), loadFormPermissions()]);

      const editId =
        props.mode !== 'add' && props.editId ? props.editId : undefined;

      const { loaded } = await runFormLoadPipeline({
        hooks: formConf.value.lifecycleHooks,
        mode: props.mode,
        formCode: props.formCode,
        formData,
        formItems: formConf.value?.items,
        editId,
        initForm: () => {
          if (formConf.value.items) {
            initFormData(formConf.value.items, formConf.value.tableConfigs);
          }
        },
        applyDefaults: () => {
          if (props.mode === 'add' && props.defaultFormData) {
            Object.assign(formData, props.defaultFormData);
            normalizeMultipleFieldsInFormData(
              formData,
              formConf.value?.items || [],
            );
          }
        },
        fetchDetail:
          editId ? () => applyFormDetail(editId) : undefined,
        onBlocked: () => {
          dialogVisible.value = false;
        },
      });

      if (!loaded) {
        // 加载被拦截时丢弃孤儿预填，避免下次误弹
        if (props.mode === 'add') {
          consumePendingFormFill(props.formCode);
        }
        return;
      }
      syncDialogAssistantContext(true);
      applyPendingFill = props.mode === 'add';
    } catch (error: any) {
      if (props.mode === 'add') {
        consumePendingFormFill(props.formCode);
      }
      ElMessage.error(error?.message || '加载数据失败');
      dialogVisible.value = false;
    } finally {
      loading.value = false;
      await nextTick();
      await nextTick();
      formDialogHydrating.value = false;
    }

    // loading 结束后再弹预填确认，避免盖在加载态上
    if (applyPendingFill) {
      const pending = consumePendingFormFill(props.formCode);
      if (pending) {
        await nextTick();
        void handleAssistantFormFill(pending);
      }
    }
  },
);

// 是否显示确认按钮（默认显示，除非明确设置为 false）
const shouldShowConfirmButton = computed(() => {
  return props.showConfirmButton !== false;
});

// 是否显示发起流程按钮
const showStartWorkflowButton = computed(() => {
  return (
    props.mode === 'add' &&
    props.formType === 'workflow' &&
    props.enableStartWorkflowOnAdd &&
    props.boundWorkflows &&
    props.boundWorkflows.length > 0
  );
});

// 发起流程相关状态
const workflowStarting = ref(false);
const showWorkflowTitleDialog = ref(false);
const workflowTitle = ref('');

// 提交表单
async function handleSubmit() {
  if (isReadonly.value) {
    dialogVisible.value = false;
    return;
  }

  // 表单验证
  if (formRef.value) {
    try {
      await formRef.value.validate();
    } catch {
      ElMessage.warning('请检查表单填写是否正确');
      return;
    }
  }

  loading.value = true;
  try {
    await ensureSubmitCodeGenerators(formConf.value.items, formData, props.formCode);
    const mainData = extractMainData(formConf.value.items);
    const subTables = extractSubTables(formConf.value.items, formConf.value.tableConfigs);

    const payload = {
      main: mainData,
      sub_tables: Object.keys(subTables).length > 0 ? subTables : undefined,
    };

    const action = props.afterSaveAction || 'close';
    const isAdding = props.mode === 'add' && currentMode.value !== 'edit';
    const hookMode = isAdding ? 'add' : 'edit';
    const editIdToUse = props.editId || currentEditId.value;
    const lifecycleHooks = formConf.value.lifecycleHooks;

    const beforeResult = await executeFormLifecycleHooks(
      lifecycleHooks,
      'beforeSubmit',
      hookMode,
      {
        formCode: props.formCode,
        formData,
        formItems: formConf.value?.items,
        savedId: hookMode === 'edit' ? editIdToUse || undefined : undefined,
        payload,
      },
    );
    if (beforeResult.blocked) {
      return;
    }

    if (isAdding) {
      const result = await createFormDataApi(props.formCode, payload);

      await executeFormLifecycleHooks(
        lifecycleHooks,
        'afterSubmitSuccess',
        'add',
        {
          formCode: props.formCode,
          formData,
          formItems: formConf.value?.items,
          savedId: getRowPk(result, resolvedPkField.value),
          payload,
          response: result,
        },
      );

      ElMessage.success('新增成功');

      emit('saved');
      if (action === 'editMode' && result) {
        const pkVal = getRowPk(result, resolvedPkField.value);
        if (pkVal != null) {
          currentEditId.value = String(pkVal);
          currentMode.value = 'edit';
          syncDialogAssistantContext(true);
          return;
        }
      } else if (action === 'continueAdd') {
        resetFormData();
        if (formConf.value.items) {
          initFormData(formConf.value.items, formConf.value.tableConfigs);
        }
        if (props.defaultFormData) {
          Object.assign(formData, props.defaultFormData);
          normalizeMultipleFieldsInFormData(
            formData,
            formConf.value?.items || [],
          );
        }
        currentMode.value = 'add';
        currentEditId.value = null;
        syncDialogAssistantContext(true);
        return;
      }
    } else {
      await updateFormDataApi(props.formCode, editIdToUse!, payload);

      await executeFormLifecycleHooks(
        lifecycleHooks,
        'afterSubmitSuccess',
        'edit',
        {
          formCode: props.formCode,
          formData,
          formItems: formConf.value?.items,
          savedId: editIdToUse || undefined,
          payload,
        },
      );

      ElMessage.success('更新成功');

      emit('saved');
      if (action !== 'close') {
        return;
      }
    }

    dialogVisible.value = false;
  } catch (error: any) {
    const hookMode =
      props.mode === 'add' && currentMode.value !== 'edit' ? 'add' : 'edit';
    await executeFormLifecycleHooks(
      formConf.value.lifecycleHooks,
      'afterSubmitFail',
      hookMode,
      {
        formCode: props.formCode,
        formData,
        formItems: formConf.value?.items,
        error,
      },
    );
    ElMessage.error(error?.message || '保存失败');
  } finally {
    loading.value = false;
  }
}

// 点击发起流程按钮
function handleStartWorkflowClick() {
  // 生成默认标题
  const workflow = props.boundWorkflows?.[0];
  workflowTitle.value = workflow?.name || '';
  showWorkflowTitleDialog.value = true;
}

// 确认发起流程
async function confirmStartWorkflow() {
  const workflow = props.boundWorkflows?.[0];
  if (!workflow) return;

  // 验证标题
  if (!workflowTitle.value.trim()) {
    ElMessage.warning($t('form-manager.listDesign.workflowTitleRequired'));
    return;
  }

  // 表单验证
  if (formRef.value) {
    try {
      await formRef.value.validate();
    } catch {
      ElMessage.warning('请检查表单填写是否正确');
      return;
    }
  }

  workflowStarting.value = true;
  showWorkflowTitleDialog.value = false;

  try {
    await ensureSubmitCodeGenerators(
      formConf.value.items,
      formData,
      props.formCode,
    );
    const mainData = extractMainData(formConf.value.items);
    const subTables = extractSubTables(formConf.value.items, formConf.value.tableConfigs);

    const payload = {
      main: mainData,
      sub_tables: Object.keys(subTables).length > 0 ? subTables : undefined,
    };

    // 发起流程
    await startWorkflowApi({
      workflow_code: workflow.code,
      title: workflowTitle.value.trim(),
      form_data: payload,
    });

    ElMessage.success($t('form-manager.listDesign.startWorkflowSuccess'));
    emit('saved');
    dialogVisible.value = false;
  } catch (error: any) {
    ElMessage.error(
      error?.message || $t('form-manager.listDesign.startWorkflowFailed'),
    );
  } finally {
    workflowStarting.value = false;
  }
}

// 取消发起流程
function cancelStartWorkflow() {
  showWorkflowTitleDialog.value = false;
  workflowTitle.value = '';
}
</script>

<template>
  <!-- Dialog 容器 -->
  <ZqDialog
    v-if="props.containerType === 'dialog'"
    v-model="dialogVisible"
    :title="dialogTitle"
    :width="props.dialogConfig?.width || '800px'"
    :default-fullscreen="props.dialogConfig?.fullscreen ?? false"
    :draggable="props.dialogConfig?.draggable ?? true"
    :close-on-click-modal="props.dialogConfig?.closeOnClickModal ?? true"
    :close-on-press-escape="props.dialogConfig?.closeOnPressEscape ?? true"
    :loading="loading"
    :confirm-loading="loading"
    max-height="60vh"
    align-center
  >
    <div :style="formContainerStyle">
      <ElForm
        ref="formRef"
        :model="formData"
        :label-width="`${formConf.labelWidth || 100}px`"
        :label-position="formConf.labelPosition || 'right'"
        :size="formConf.size || 'default'"
        class="pr-4"
        :style="{
          '--el-form-item-margin-bottom': `${formConf.itemSpacing || 18}px`,
        }"
      >
        <PreviewItem
          v-for="item in formConf.items"
          :key="item.id"
          :item="item"
          :model-value="formData"
          :is-edit="effectiveMode !== 'add'"
          :form-readonly="isFormReadonly"
          :field-permissions="fieldPermissions"
          :form-code="formCode"
          :edit-id="effectiveEditId"
        />
      </ElForm>
    </div>
    <template #footer>
      <div class="flex justify-end gap-2">
        <ElButton @click="dialogVisible = false">
          {{ isReadonly ? $t('common.close') : $t('common.cancel') }}
        </ElButton>
        <ElButton
          v-if="showStartWorkflowButton"
          type="success"
          :loading="workflowStarting"
          @click="handleStartWorkflowClick"
        >
          {{ $t('form-manager.listDesign.startWorkflow') }}
        </ElButton>
        <ElButton
          v-if="!isReadonly && shouldShowConfirmButton"
          type="primary"
          :loading="loading"
          @click="handleSubmit"
        >
          {{ $t('common.confirm') }}
        </ElButton>
      </div>
    </template>
  </ZqDialog>

  <!-- Drawer 容器 -->
  <ZqDrawer
    v-else
    v-model="dialogVisible"
    :title="dialogTitle"
    :size="props.drawerConfig?.size || '800px'"
    :direction="props.drawerConfig?.direction || 'rtl'"
    :with-header="props.drawerConfig?.withHeader ?? true"
    :close-on-click-modal="props.drawerConfig?.closeOnClickModal ?? true"
    :close-on-press-escape="props.drawerConfig?.closeOnPressEscape ?? true"
    :loading="loading"
    :confirm-loading="loading"
    :show-footer="true"
  >
    <div :style="formContainerStyle">
      <ElForm
        ref="formRef"
        :model="formData"
        :label-width="`${formConf.labelWidth || 100}px`"
        :label-position="formConf.labelPosition || 'right'"
        :size="formConf.size || 'default'"
        class="pr-4"
        :style="{
          '--el-form-item-margin-bottom': `${formConf.itemSpacing || 18}px`,
        }"
      >
        <PreviewItem
          v-for="item in formConf.items"
          :key="item.id"
          :item="item"
          :model-value="formData"
          :is-edit="effectiveMode !== 'add'"
          :form-readonly="isFormReadonly"
          :field-permissions="fieldPermissions"
          :form-code="formCode"
          :edit-id="effectiveEditId"
        />
      </ElForm>
    </div>
    <template #footer>
      <div class="flex justify-end gap-2">
        <ElButton @click="dialogVisible = false">
          {{ isReadonly ? $t('common.close') : $t('common.cancel') }}
        </ElButton>
        <ElButton
          v-if="showStartWorkflowButton"
          type="success"
          :loading="workflowStarting"
          @click="handleStartWorkflowClick"
        >
          {{ $t('form-manager.listDesign.startWorkflow') }}
        </ElButton>
        <ElButton
          v-if="!isReadonly && shouldShowConfirmButton"
          type="primary"
          :loading="loading"
          @click="handleSubmit"
        >
          {{ $t('common.confirm') }}
        </ElButton>
      </div>
    </template>
  </ZqDrawer>

  <!-- 发起流程标题输入对话框 -->
  <ZqDialog
    v-model="showWorkflowTitleDialog"
    :title="$t('form-manager.listDesign.startWorkflow')"
    width="500px"
    :close-on-click-modal="false"
    @close="cancelStartWorkflow"
  >
    <div class="py-4">
      <div class="mb-2 text-sm text-[var(--el-text-color-regular)]">
        {{ $t('form-manager.listDesign.workflowTitleLabel') }}
      </div>
      <ElInput
        v-model="workflowTitle"
        :placeholder="$t('form-manager.listDesign.workflowTitlePlaceholder')"
        maxlength="200"
        show-word-limit
        clearable
        @keyup.enter="confirmStartWorkflow"
      />
    </div>
    <template #footer>
      <ElButton @click="cancelStartWorkflow">
        {{ $t('common.cancel') }}
      </ElButton>
      <ElButton
        type="primary"
        :loading="workflowStarting"
        @click="confirmStartWorkflow"
      >
        {{ $t('common.confirm') }}
      </ElButton>
    </template>
  </ZqDialog>
</template>
