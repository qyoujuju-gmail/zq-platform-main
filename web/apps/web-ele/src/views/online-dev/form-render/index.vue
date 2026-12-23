<script lang="ts" setup>
import type { FieldPermissions, FormPermissions } from '#/api/online-dev/form-data-api';
import type { FormMeta } from '#/api/online-dev/form-manager';

import { computed, provide, reactive, ref } from 'vue';
import {
  getRowPk,
  getRowUiKey,
  resolveFormPkField,
  resolveSubTablePkField,
} from '#/views/online-dev/form-render/utils/form-pk';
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
import PreviewItem from '#/components/form-design/components/PreviewItem.vue';
import { ensureSubmitCodeGenerators } from '#/components/form-design/utils/ensureSubmitCodeGenerators';
import {
  executeFormLifecycleHooks,
  runFormLoadPipeline,
} from '#/utils/form-lifecycle-hooks';
import { resolveFormContainerStyle } from '#/utils/form-container-style';
import { useFormData, normalizeMultipleFieldsInFormData } from '#/views/online-dev/form-manager/composables/useFormData';
import {
  getFirstListViewConfig,
  normalizeViewsConfig,
} from '#/views/online-dev/form-manager/views/views-config';
import {
  mergeListViewConfig,
  resolveFormListContainerConfig,
} from '#/views/online-dev/form-render/utils/form-list-container-navigation';

import FormDataList from './components/FormDataList.vue';

defineOptions({ name: 'FormRender' });

const route = useRoute();
const router = useRouter();

// 从路由获取 formCode
const formCode = computed((): string => {
  // 优先从 query 获取
  if (route.query.formCode) {
    return route.query.formCode as string;
  }

  // 其次从 params 获取
  if (route.params.code) {
    return route.params.code as string;
  }

  // 最后从路径中提取（路径格式：/form-render/xxx）
  const pathParts = route.path.split('/').filter(Boolean);
  const length = pathParts.length;
  if (length >= 2 && pathParts[length - 2] === 'form-render') {
    return pathParts[length - 1] || '';
  }

  return '';
});

// 表单元数据（从 FormDataList 加载后获取）
const pkField = computed(() => resolveFormPkField(formMeta.value));
const formMeta = ref<FormMeta | null>(null);

provide(
  'codeGeneratorFormItems',
  computed(() => formMeta.value?.form_config?.items || []),
);
provide(
  'formDesignTableConfigs',
  computed(() => formMeta.value?.form_config?.tableConfigs || []),
);

// 列表配置（用于 page/layout 模式跳转）
const listConfig = computed(() => {
  const viewsConfig = normalizeViewsConfig(
    formMeta.value?.views_config,
    formMeta.value?.list_config,
  );
  const config = mergeListViewConfig(
    formMeta.value?.list_config,
    getFirstListViewConfig(viewsConfig),
  );
  const container = resolveFormListContainerConfig(config);
  return {
    ...container,
    afterSaveAction:
      config.afterSaveAction ||
      (config.closeAfterSave === false ? 'editMode' : 'close'),
  };
});

// FormDataList 加载完成后的回调
function handleFormLoaded(meta: FormMeta) {
  formMeta.value = meta;
}

// ========== Layout 模式相关状态 ==========
const layoutMode = ref<'add' | 'edit' | 'list' | 'view'>('list');
const layoutEditId = ref<null | string>(null);
const layoutLoading = ref(false);
const layoutSaving = ref(false);
const layoutFormRef = ref();
const layoutFormData = reactive<Record<string, any>>({});
const layoutFieldPermissions = ref<FieldPermissions>({});
const layoutFormPermissions = ref<FormPermissions>({
  view: false,
  add: false,
  edit: false,
  delete: false,
  export: false,
  import: false,
});
const formDataListRef = ref();

const { initFormData, extractMainData, extractSubTables, resetFormData } =
  useFormData(layoutFormData);

// Layout 模式页面标题
const layoutPageTitle = computed(() => {
  const formName = formMeta.value?.name || '';
  const titles = {
    list: formName,
    add: `新增${formName}`,
    edit: `编辑${formName}`,
    view: `查看${formName}`,
  };
  return titles[layoutMode.value];
});

const layoutIsFormReadonly = computed(() => {
  if (layoutMode.value === 'view') {
    return true;
  }
  if (layoutMode.value === 'edit' && !layoutFormPermissions.value.edit) {
    return true;
  }
  if (layoutMode.value === 'add' && !layoutFormPermissions.value.add) {
    return true;
  }
  return false;
});

const layoutIsReadonly = computed(() => layoutIsFormReadonly.value);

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

const layoutFormContainerStyle = computed(() =>
  resolveFormContainerStyle(formConf.value, {
    defaultPadding: 24,
    defaultMaxWidth: '100%',
    borderRadius: 8,
    noBorderRadius: 8,
  }),
);

async function loadLayoutFormPermissions() {
  if (!formCode.value) return;
  try {
    layoutFormPermissions.value = await getFormPermissionsApi(formCode.value);
  } catch (error) {
    console.error('加载表单权限失败:', error);
    layoutFormPermissions.value = {
      view: false,
      add: false,
      edit: false,
      delete: false,
      export: false,
      import: false,
    };
  }
}

// 加载 Layout 模式字段权限
async function loadLayoutFieldPermissions() {
  if (!formCode.value) return;
  try {
    layoutFieldPermissions.value = await getFieldPermissionsApi(formCode.value);
  } catch (error) {
    console.error('加载字段权限失败:', error);
    layoutFieldPermissions.value = {};
  }
}

async function applyLayoutFormDetail(id: string) {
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
    Object.assign(layoutFormData, trimmedData);
  }

  const subTables = detail.sub_tables;
  if (subTables) {
    Object.keys(subTables).forEach((key) => {
      if (Array.isArray(subTables[key])) {
        const subPk = resolveSubTablePkField(formMeta.value, key);
        layoutFormData[key] = subTables[key].map((row: any) => ({
          ...row,
          _id: getRowUiKey(row, subPk),
          _isEditing: false,
        }));
      }
    });
  }

  normalizeMultipleFieldsInFormData(
    layoutFormData,
    formMeta.value?.form_config?.items || [],
  );
}

async function runLayoutLoadPipeline(): Promise<{ loaded: boolean }> {
  if (!formMeta.value || layoutMode.value === 'list') {
    return { loaded: false };
  }

  layoutLoading.value = true;
  try {
    await Promise.all([
      loadLayoutFieldPermissions(),
      loadLayoutFormPermissions(),
    ]);

    const currentMode = layoutMode.value as 'add' | 'edit' | 'view';
    const currentEditId =
      (currentMode === 'edit' || currentMode === 'view') && layoutEditId.value
        ? layoutEditId.value
        : undefined;

    const { loaded } = await runFormLoadPipeline({
      hooks: formMeta.value.form_config?.lifecycleHooks,
      mode: currentMode,
      formCode: formCode.value,
      formData: layoutFormData,
      formItems: formMeta.value?.form_config?.items,
      editId: currentEditId,
      routeQuery: route.query as Record<string, any>,
      initForm: () => {
        if (formMeta.value?.form_config?.items) {
          initFormData(formMeta.value.form_config.items, formMeta.value.form_config.tableConfigs);
        }
      },
      fetchDetail: currentEditId
        ? () => applyLayoutFormDetail(currentEditId)
        : undefined,
      onBlocked: () => {
        handleLayoutBack();
      },
    });

    return { loaded };
  } catch (error: any) {
    console.error('Failed to load layout form data:', error);
    ElMessage.error(error?.message || '加载数据失败');
    handleLayoutBack();
    return { loaded: false };
  } finally {
    layoutLoading.value = false;
  }
}

// 加载 Layout 模式编辑数据
async function loadLayoutEditData() {
  await runLayoutLoadPipeline();
}

// Layout 模式保存表单
async function handleLayoutSave() {
  if (!layoutFormRef.value) return;

  try {
    await layoutFormRef.value.validate();
  } catch {
    ElMessage.warning('请检查表单填写是否正确');
    return;
  }

  layoutSaving.value = true;
  try {
    await ensureSubmitCodeGenerators(
      formMeta.value!.form_config.items,
      layoutFormData,
      formCode.value,
    );
    const mainData = extractMainData(formMeta.value!.form_config.items);
    const subTables = extractSubTables(formMeta.value!.form_config.items, formMeta.value!.form_config.tableConfigs);

    const payload = {
      main: mainData,
      sub_tables: subTables,
    };

    const action = listConfig.value.afterSaveAction || 'close';
    const hookMode = layoutMode.value === 'add' ? 'add' : 'edit';
    const lifecycleHooks = formMeta.value?.form_config?.lifecycleHooks;

    const beforeResult = await executeFormLifecycleHooks(
      lifecycleHooks,
      'beforeSubmit',
      hookMode,
      {
        formCode: formCode.value,
        formData: layoutFormData,
        formItems: formMeta.value?.form_config?.items,
        savedId: hookMode === 'edit' ? layoutEditId.value ?? undefined : undefined,
        payload,
      },
    );
    if (beforeResult.blocked) {
      return;
    }

    if (layoutMode.value === 'add') {
      const result = await createFormDataApi(formCode.value, payload);

      await executeFormLifecycleHooks(
        lifecycleHooks,
        'afterSubmitSuccess',
        'add',
        {
          formCode: formCode.value,
          formData: layoutFormData,
          formItems: formMeta.value?.form_config?.items,
          savedId: getRowPk(result, pkField.value),
          payload,
          response: result,
        },
      );

      ElMessage.success('创建成功');

      if (action === 'editMode' && getRowPk(result, pkField.value) != null) {
        layoutEditId.value = getRowPk(result, pkField.value);
        layoutMode.value = 'edit';
        formDataListRef.value?.reload();
        return;
      } else if (action === 'continueAdd') {
        resetFormData();
        if (formMeta.value?.form_config?.items) {
          initFormData(formMeta.value.form_config.items, formMeta.value.form_config.tableConfigs);
        }
        formDataListRef.value?.reload();
        return;
      }
    } else if (layoutMode.value === 'edit') {
      await updateFormDataApi(formCode.value, layoutEditId.value!, payload);

      await executeFormLifecycleHooks(
        lifecycleHooks,
        'afterSubmitSuccess',
        'edit',
        {
          formCode: formCode.value,
          formData: layoutFormData,
          formItems: formMeta.value?.form_config?.items,
          savedId: layoutEditId.value ?? undefined,
          payload,
        },
      );

      ElMessage.success('更新成功');
      if (action !== 'close') {
        formDataListRef.value?.reload();
        return;
      }
    }

    handleLayoutBack();
  } catch (error: any) {
    console.error('Failed to save form data:', error);
    await executeFormLifecycleHooks(
      formMeta.value?.form_config?.lifecycleHooks,
      'afterSubmitFail',
      layoutMode.value === 'add' ? 'add' : 'edit',
      {
        formCode: formCode.value,
        formData: layoutFormData,
        formItems: formMeta.value?.form_config?.items,
        error,
      },
    );
    ElMessage.error(error.message || '保存失败');
  } finally {
    layoutSaving.value = false;
  }
}

// Layout 模式返回列表
function handleLayoutBack() {
  layoutMode.value = 'list';
  layoutEditId.value = null;
  resetFormData();
  // 刷新列表数据
  formDataListRef.value?.reload();
}

// 构建路径的辅助函数
function buildPath(action: string, id?: string, useLayout = false) {
  const match = route.path.match(/^\/app\/([^/]+)/);
  const devMatch = route.path.match(/^\/app-dev\/([^/]+)/);
  const pathType = useLayout ? 'form-layout' : 'form-render';

  let basePath: string;
  if (match && match[1]) {
    basePath = `/app/${match[1]}/${pathType}/${formCode.value}`;
  } else if (devMatch && devMatch[1]) {
    basePath = `/app-dev/${devMatch[1]}/${pathType}/${formCode.value}`;
  } else {
    basePath = `/${pathType}/${formCode.value}`;
  }
  return id ? `${basePath}/${action}/${id}` : `${basePath}/${action}`;
}

// 导航的辅助函数（仅用于 page 模式）
function navigateTo(path: string) {
  if (listConfig.value.page.openInNewTab) {
    window.open(path, '_blank');
  } else {
    router.push(path);
  }
}

// page/layout 模式跳转处理
function handleAdd() {
  const containerType = listConfig.value.containerType;
  if (containerType === 'page') {
    navigateTo(buildPath('add'));
  } else if (containerType === 'layout') {
    const renderMode = listConfig.value.layout.renderMode;
    if (renderMode === 'route') {
      // Layout 路由渲染模式：跳转到 form-layout 路由
      router.push(buildPath('add', undefined, true));
    } else {
      // Layout 条件渲染模式：使用 v-if 切换
      layoutMode.value = 'add';
      layoutEditId.value = null;
      resetFormData();
      runLayoutLoadPipeline();
    }
  }
}

function handleView(row: any) {
  const containerType = listConfig.value.containerType;
  if (containerType === 'page') {
    navigateTo(buildPath('view', getRowPk(row, pkField.value)));
  } else if (containerType === 'layout') {
    const renderMode = listConfig.value.layout.renderMode;
    if (renderMode === 'route') {
      // Layout 路由渲染模式：跳转到 form-layout 路由
      router.push(buildPath('view', getRowPk(row, pkField.value), true));
    } else {
      // Layout 条件渲染模式：使用 v-if 切换
      layoutMode.value = 'view';
      layoutEditId.value = getRowPk(row, pkField.value);
      loadLayoutEditData();
    }
  }
}

function handleEdit(row: any) {
  const containerType = listConfig.value.containerType;
  if (containerType === 'page') {
    navigateTo(buildPath('edit', getRowPk(row, pkField.value)));
  } else if (containerType === 'layout') {
    const renderMode = listConfig.value.layout.renderMode;
    if (renderMode === 'route') {
      // Layout 路由渲染模式：跳转到 form-layout 路由
      router.push(buildPath('edit', getRowPk(row, pkField.value), true));
    } else {
      // Layout 条件渲染模式：使用 v-if 切换
      layoutMode.value = 'edit';
      layoutEditId.value = getRowPk(row, pkField.value);
      loadLayoutEditData();
    }
  }
}

// 判断是否需要使用自定义处理（page/layout 模式）
const isPageMode = computed(
  () =>
    listConfig.value.containerType === 'page' ||
    listConfig.value.containerType === 'layout',
);

// 是否为 Layout 容器模式（条件渲染）
const isLayoutContainer = computed(
  () =>
    listConfig.value.containerType === 'layout' &&
    listConfig.value.layout.renderMode === 'condition',
);
</script>

<template>
  <div class="h-full">
    <!-- Layout 模式：表单视图 -->
    <Page
      v-if="isLayoutContainer && layoutMode !== 'list'"
      :title="layoutPageTitle"
      :height-offset="36"
      auto-content-height
    >
      <template #title>
        <div class="header-back flex items-center gap-2">
          <ElButton
            v-if="listConfig.layout.showBackButton"
            :icon="ArrowLeft"
            text
            @click="handleLayoutBack"
          >
            返回
          </ElButton>
          <h1 class="header-title">{{ layoutPageTitle }}</h1>
        </div>
      </template>
      <template #extra>
        <div class="flex items-center gap-2">
          <ElButton
            v-if="!layoutIsReadonly"
            type="primary"
            :icon="Save"
            :loading="layoutSaving"
            @click="handleLayoutSave"
          >
            保存
          </ElButton>
        </div>
      </template>

      <div v-loading="layoutLoading" class="h-full">
        <div
          v-if="!layoutLoading && formMeta"
          class="form-container"
          :style="layoutFormContainerStyle"
        >
          <ElForm
            ref="layoutFormRef"
            :model="layoutFormData"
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
              :model-value="layoutFormData"
              :is-edit="layoutMode !== 'add'"
              :form-readonly="layoutIsFormReadonly"
              :field-permissions="layoutFieldPermissions"
              :form-code="formCode"
              :edit-id="layoutEditId ?? undefined"
            />
          </ElForm>
        </div>

        <div v-else-if="!layoutLoading && !formMeta" class="empty-state">
          <p class="text-muted-foreground">表单配置不存在</p>
        </div>
      </div>
    </Page>

    <!-- 列表视图 -->
    <FormDataList
      v-show="!isLayoutContainer || layoutMode === 'list'"
      ref="formDataListRef"
      :form-code="formCode"
      :use-export-config="true"
      :on-add="isPageMode ? handleAdd : undefined"
      :on-view="isPageMode ? handleView : undefined"
      :on-edit="isPageMode ? handleEdit : undefined"
      @loaded="handleFormLoaded"
    />
  </div>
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
</style>
