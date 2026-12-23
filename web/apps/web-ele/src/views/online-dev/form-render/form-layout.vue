<script lang="ts" setup>
import type { FieldPermissions, FormPermissions } from '#/api/online-dev/form-data-api';
import type { FormMeta } from '#/api/online-dev/form-manager';

import { computed, onMounted, provide, reactive, ref, watch } from 'vue';
import { getRowPk, getRowUiKey, resolveFormPkField, resolveSubTablePkField } from '#/views/online-dev/form-render/utils/form-pk';
import { useRoute, useRouter } from 'vue-router';

import { Page } from '@vben/common-ui';
import { ArrowLeft, Save } from '@vben/icons';

import { ElButton, ElForm, ElMessage } from 'element-plus';

import {
  createFormDataApi,
  getFieldPermissionsApi,
  getFormDataDetailApi,
  getFormPermissionsApi,
  updateFormDataApi,
} from '#/api/online-dev/form-data-api';
import { getFormByCodeApi } from '#/api/online-dev/form-manager';
import PreviewItem from '#/components/form-design/components/PreviewItem.vue';
import { ensureSubmitCodeGenerators } from '#/components/form-design/utils/ensureSubmitCodeGenerators';
import { executeFormLifecycleHooks, runFormLoadPipeline } from '#/utils/form-lifecycle-hooks';
import { resolveFormContainerStyle } from '#/utils/form-container-style';
import { useFormData, normalizeMultipleFieldsInFormData } from '#/views/online-dev/form-manager/composables/useFormData';
import { applyRouteDefaultFormData } from '#/views/online-dev/form-render/utils/route-default-form-data';

defineOptions({ name: 'FormLayout' });

const route = useRoute();
const router = useRouter();

// 从路由获取参数
const formCode = computed(() => route.params.code as string);
const mode = computed(() => {
  const path = route.path;
  if (path.includes('/add')) return 'add';
  if (path.includes('/edit')) return 'edit';
  if (path.includes('/view')) return 'view';
  return 'add';
});
const editId = computed(() => route.params.id as string | undefined);

// 表单元数据
const pkField = computed(() => resolveFormPkField(formMeta.value));
const formMeta = ref<FormMeta | null>(null);
const loading = ref(false);
const saving = ref(false);
const formRef = ref();
const formData = reactive<Record<string, any>>({});

// 字段权限
const fieldPermissions = ref<FieldPermissions>({});
const formPermissions = ref<FormPermissions>({
  view: false,
  add: false,
  edit: false,
  delete: false,
  export: false,
  import: false,
});

const { initFormData, extractMainData, extractSubTables, resetFormData } =
  useFormData(formData);

// 页面标题
const pageTitle = computed(() => {
  const formName = formMeta.value?.name || '';
  const titles = {
    add: `新增${formName}`,
    edit: `编辑${formName}`,
    view: `查看${formName}`,
  };
  return titles[mode.value];
});

const isFormReadonly = computed(() => {
  if (mode.value === 'view') {
    return true;
  }
  if (mode.value === 'edit' && !formPermissions.value.edit) {
    return true;
  }
  if (mode.value === 'add' && !formPermissions.value.add) {
    return true;
  }
  return false;
});

const isReadonly = computed(() => isFormReadonly.value);

// 是否显示返回按钮
const showBackButton = computed(() => {
  const listCfg = formMeta.value?.list_config;
  return listCfg?.layout?.showBackButton ?? listCfg?.page?.showBackButton ?? true;
});

// 表单配置
const formConf = computed(() => {
  return (
    formMeta.value?.form_config || {
      items: [],
      labelWidth: 100,
      labelPosition: 'right',
      size: 'default',
    }
  );
});

const formContainerStyle = computed(() =>
  resolveFormContainerStyle(formConf.value, {
    defaultPadding: 24,
    defaultMaxWidth: '100%',
    borderRadius: 8,
    noBorderRadius: 8,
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

async function loadFormPermissions() {
  if (!formCode.value) return;
  try {
    formPermissions.value = await getFormPermissionsApi(formCode.value);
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

// 加载字段权限
async function loadFieldPermissions() {
  if (!formCode.value) return;
  try {
    fieldPermissions.value = await getFieldPermissionsApi(formCode.value);
  } catch (error) {
    console.error('加载字段权限失败:', error);
    fieldPermissions.value = {};
  }
}

async function applyFormDetail(id: string) {
  const detail = await getFormDataDetailApi(formCode.value, id);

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
        const subPk = resolveSubTablePkField(formMeta.value, key);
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

// 加载表单元数据
async function loadFormMeta() {
  if (!formCode.value) return;

  loading.value = true;
  try {
    await Promise.all([loadFieldPermissions(), loadFormPermissions()]);

    formMeta.value = await getFormByCodeApi(formCode.value);

    const currentEditId =
      (mode.value === 'edit' || mode.value === 'view') && editId.value
        ? editId.value
        : undefined;

    const { loaded } = await runFormLoadPipeline({
      hooks: formMeta.value.form_config?.lifecycleHooks,
      mode: mode.value,
      formCode: formCode.value,
      formData,
      formItems: formMeta.value?.form_config?.items,
      editId: currentEditId,
      routeQuery: route.query as Record<string, any>,
      initForm: () => {
        if (formMeta.value?.form_config?.items) {
          initFormData(formMeta.value.form_config.items, formMeta.value.form_config.tableConfigs);
        }
      },
      applyDefaults: () => {
        if (mode.value === 'add') {
          applyRouteDefaultFormData(formData, route.query as Record<string, any>);
        }
      },
      fetchDetail: currentEditId
        ? () => applyFormDetail(currentEditId)
        : undefined,
      onBlocked: () => {
        handleBack();
      },
    });

    if (!loaded) {
      return;
    }
  } catch (error: any) {
    console.error('Failed to load form meta:', error);
    ElMessage.error(error?.message || '加载表单配置失败');
    handleBack();
  } finally {
    loading.value = false;
  }
}

// 保存表单
async function handleSave() {
  if (!formRef.value) return;

  try {
    await formRef.value.validate();
  } catch {
    ElMessage.warning('请检查表单填写是否正确');
    return;
  }

  saving.value = true;
  try {
    await ensureSubmitCodeGenerators(
      formMeta.value!.form_config.items,
      formData,
      formCode.value,
    );
    const mainData = extractMainData(formMeta.value!.form_config.items);
    const subTables = extractSubTables(formMeta.value!.form_config.items, formMeta.value!.form_config.tableConfigs);

    const payload = {
      main: mainData,
      sub_tables: subTables,
    };

    const listCfg = formMeta.value?.list_config;
    const action = listCfg?.afterSaveAction
      || (listCfg?.closeAfterSave === false ? 'editMode' : 'close');
    const hookMode = mode.value === 'add' ? 'add' : 'edit';
    const lifecycleHooks = formMeta.value?.form_config?.lifecycleHooks;

    const beforeResult = await executeFormLifecycleHooks(
      lifecycleHooks,
      'beforeSubmit',
      hookMode,
      {
        formCode: formCode.value,
        formData,
        formItems: formMeta.value?.form_config?.items,
        savedId: hookMode === 'edit' ? editId.value : undefined,
        payload,
      },
    );
    if (beforeResult.blocked) {
      return;
    }

    if (mode.value === 'add') {
      const result = await createFormDataApi(formCode.value, payload);

      await executeFormLifecycleHooks(
        lifecycleHooks,
        'afterSubmitSuccess',
        'add',
        {
          formCode: formCode.value,
          formData,
          formItems: formMeta.value?.form_config?.items,
          savedId: getRowPk(result, pkField.value),
          payload,
          response: result,
        },
      );

      ElMessage.success('创建成功');

      if (action === 'editMode' && getRowPk(result, pkField.value) != null) {
        const editPath = route.path.replace(/\/add$/, `/edit/${getRowPk(result, pkField.value)}`);
        router.replace(editPath);
        return;
      } else if (action === 'continueAdd') {
        resetFormData();
        if (formMeta.value?.form_config?.items) {
          initFormData(formMeta.value.form_config.items, formMeta.value.form_config.tableConfigs);
        }
        return;
      }
    } else if (mode.value === 'edit') {
      await updateFormDataApi(formCode.value, editId.value!, payload);

      await executeFormLifecycleHooks(
        lifecycleHooks,
        'afterSubmitSuccess',
        'edit',
        {
          formCode: formCode.value,
          formData,
          formItems: formMeta.value?.form_config?.items,
          savedId: editId.value,
          payload,
        },
      );

      ElMessage.success('更新成功');
      if (action !== 'close') {
        return;
      }
    }

    handleBack();
  } catch (error: any) {
    console.error('Failed to save form data:', error);
    await executeFormLifecycleHooks(
      formMeta.value?.form_config?.lifecycleHooks,
      'afterSubmitFail',
      mode.value === 'add' ? 'add' : 'edit',
      {
        formCode: formCode.value,
        formData,
        formItems: formMeta.value?.form_config?.items,
        error,
      },
    );
    ElMessage.error(error.message || '保存失败');
  } finally {
    saving.value = false;
  }
}

// 返回列表页
function handleBack() {
  const returnPath = route.query.returnPath;
  if (typeof returnPath === 'string' && returnPath.startsWith('/')) {
    void router.push(returnPath);
    return;
  }

  // 检查是否为子应用模式
  const match = route.path.match(/^\/app\/([^/]+)/);
  const devMatch = route.path.match(/^\/app-dev\/([^/]+)/);

  if (match && match[1]) {
    router.push(`/app/${match[1]}/form-render/${formCode.value}`);
  } else if (devMatch && devMatch[1]) {
    router.push(`/app-dev/${devMatch[1]}/form-render/${formCode.value}`);
  } else {
    router.push(`/form-render/${formCode.value}`);
  }
}

onMounted(() => {
  loadFormMeta();
});

// 监听路由变化
watch(
  () => [route.params.code, route.params.id, route.path],
  () => {
    resetFormData();
    loadFormMeta();
  },
);
</script>

<template>
  <Page :title="pageTitle" auto-content-height>
    <template #title>
      <div class="header-back flex items-center gap-2">
        <ElButton
          v-if="showBackButton"
          :icon="ArrowLeft"
          text
          @click="handleBack"
        >
          返回
        </ElButton>
        <h1 class="header-title">{{ pageTitle }}</h1>
      </div>
    </template>
    <template #extra>
      <div class="flex items-center gap-2">
        <ElButton
          v-if="!isReadonly"
          type="primary"
          :icon="Save"
          :loading="saving"
          @click="handleSave"
        >
          保存
        </ElButton>
      </div>
    </template>

    <div v-loading="loading" class="h-full overflow-auto">
      <div
        v-if="!loading && formMeta"
        class="form-container"
        :style="formContainerStyle"
      >
        <ElForm
          ref="formRef"
          :model="formData"
          :label-width="`${formConf.labelWidth || 100}px`"
          :label-position="formConf.labelPosition || 'right'"
          :size="formConf.size || 'default'"
          :style="{
            '--el-form-item-margin-bottom': `${formConf.itemSpacing || 18}px`,
          }"
        >
          <PreviewItem
            v-for="item in formConf.items"
            :key="item.id"
            :item="item"
            :model-value="formData"
            :is-edit="mode !== 'add'"
            :form-readonly="isFormReadonly"
            :field-permissions="fieldPermissions"
            :form-code="formCode"
            :edit-id="editId"
          />
        </ElForm>
      </div>

      <div v-else-if="!loading && !formMeta" class="empty-state">
        <p class="text-muted-foreground">表单配置不存在</p>
      </div>
    </div>
  </Page>
</template>

<style scoped>
.header-back {
  flex-shrink: 0;
}
.empty-state {
  display: flex;
  align-items: center;
  justify-content: center;
  height: 100%;
  min-height: 400px;
}
/* .header-title {
  margin: 0;
  font-size: 18px;
  font-weight: 600;
  color: var(--el-text-color-primary);
  line-height: 1.5;
} */
</style>
