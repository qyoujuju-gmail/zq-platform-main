<script lang="ts" setup>
import type { FieldPermissions, FormPermissions } from '#/api/online-dev/form-data-api';
import type { FormMeta } from '#/api/online-dev/form-manager';

import type { FormViewFormConfig } from '#/views/online-dev/form-manager/views/types';

import { computed, nextTick, onActivated, onDeactivated, onMounted, onUnmounted, provide, reactive, ref, watch } from 'vue';
import { useRoute, useRouter } from 'vue-router';

import { $t } from '@vben/locales';
import {
  ArrowLeft as ArrowLeftIcon,
  CirclePlus as CirclePlusIcon,
  Save as SaveIcon,
} from '@vben/icons';

import { ElButton, ElForm, ElMessage, ElResult } from 'element-plus';

import {
  createFormDataApi,
  getFieldPermissionsApi,
  getFormDataDetailApi,
  getFormPermissionsApi,
  getMySubmissionApi,
  updateFormDataApi,
} from '#/api/online-dev/form-data-api';
import {
  getFormPublicShareApi,
  getFormPublicSubmittedApi,
  isFormPublicSubmittedLocally,
  markFormPublicSubmittedLocally,
  submitFormPublicShareApi,
} from '#/api/online-dev/form-public-api';
import { getFormByCodeApi } from '#/api/online-dev/form-manager';
import {
  subscribeAssistantClientActions,
  consumePendingFormFill,
  type ProposeFormFillAction,
} from '#/components/global-ai-assistant/composables/assistantClientActions';
import { confirmAssistantFormFill } from '#/components/global-ai-assistant/composables/confirmAssistantFormFill';
import { useFormRuntimeContext } from '#/components/global-ai-assistant/composables/useFormRuntimeContext';
import PreviewItem from '#/components/form-design/components/PreviewItem.vue';
import { ensureSubmitCodeGenerators } from '#/components/form-design/utils/ensureSubmitCodeGenerators';
import { executeFormLifecycleHooks, runFormLoadPipeline } from '#/utils/form-lifecycle-hooks';
import { useFormData, normalizeMultipleFieldsInFormData } from '#/views/online-dev/form-manager/composables/useFormData';
import { normalizeFormViewConfig } from '#/views/online-dev/form-manager/views/types';
import { applyRouteDefaultFormData } from '#/views/online-dev/form-render/utils/route-default-form-data';
import {
  getRowPk,
  getRowUiKey,
  resolveFormPkField,
  resolveSubTablePkField,
} from '#/views/online-dev/form-render/utils/form-pk';
import { resolveFormContainerStyle } from '#/utils/form-container-style';

defineOptions({ name: 'FormPage' });

const props = withDefaults(
  defineProps<{
    formCode?: string;
    viewId?: string;
    formViewConfig?: FormViewFormConfig;
    standalone?: boolean;
    /** 公开分享 Token；有值时走免登录公开 API */
    publicToken?: string;
    /** 当前是否为助手活跃表面（v-show 隐藏的 keepAlive Tab 应为 false） */
    assistantActive?: boolean;
  }>(),
  {
    standalone: false,
    assistantActive: true,
  },
);

const route = useRoute();
const router = useRouter();

const isPublicMode = computed(() => Boolean(props.publicToken));

const resolvedFormCode = computed(
  () => props.formCode || (route.params.code as string),
);
const formCode = resolvedFormCode;

const mode = computed(() => {
  if (props.standalone || isPublicMode.value) {
    return 'add';
  }
  const path = route.path;
  if (path.includes('/add')) return 'add';
  if (path.includes('/edit')) return 'edit';
  if (path.includes('/view')) return 'view';
  return 'add';
});
const editId = computed(() => route.params.id as string | undefined);

// 表单元数据
const formMeta = ref<FormMeta | null>(null);
const pkField = computed(() => resolveFormPkField(formMeta.value));
const loading = ref(false);
const saving = ref(false);
const formRef = ref();
const formData = reactive<Record<string, any>>({});
const showSuccessPage = ref(false);
const alreadySubmitted = ref(false);
const existingSubmissionId = ref<string | null>(null);
/** 公开模式下由 API 下发的视图配置 */
const publicViewConfig = ref<FormViewFormConfig | null>(null);
/** 公开分享链接已过期 */
const publicLinkExpired = ref(false);

const formViewSettings = computed(() => {
  if (isPublicMode.value && publicViewConfig.value) {
    return publicViewConfig.value;
  }
  return props.formViewConfig
    ? normalizeFormViewConfig(props.formViewConfig)
    : props.formViewConfig;
});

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

const {
  setContext: setFormRuntimeContext,
  getContext: getFormRuntimeContext,
  clearContext: clearFormRuntimeContext,
} = useFormRuntimeContext();

function syncAssistantFormContext() {
  if (isPublicMode.value || !formCode.value) return;
  if (props.assistantActive === false) return;
  const runtime = getFormRuntimeContext();
  // 隐藏 Tab 的异步回调：若当前 runtime 已指向其它 view，不要覆盖
  if (
    props.viewId &&
    runtime?.view_id &&
    runtime.view_id !== props.viewId &&
    runtime.form_code === formCode.value
  ) {
    return;
  }
  setFormRuntimeContext({
    form_code: formCode.value,
    form_name: formMeta.value?.name || undefined,
    view_id: props.viewId,
    view_type: props.standalone ? 'form' : undefined,
    mode: mode.value,
    record_id: editId.value,
    permissions: { ...formPermissions.value },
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
  if (isPublicMode.value) return;
  if (props.assistantActive === false) return;
  if (action.form_code !== formCode.value) return;
  if (mode.value !== 'add' && mode.value !== 'edit') return;
  if (mode.value === 'add' && !formPermissions.value.add && !props.standalone) {
    return;
  }
  if (mode.value === 'edit' && !formPermissions.value.edit) return;

  const runtime = getFormRuntimeContext();
  // 列表弹窗打开时 runtime.view_type=list 且 mode=add/edit，交给 Dialog 处理，避免双确认框
  if (
    runtime?.view_type === 'list' &&
    (runtime.mode === 'add' || runtime.mode === 'edit')
  ) {
    return;
  }
  if (
    props.viewId &&
    runtime?.view_id &&
    runtime.view_id !== props.viewId
  ) {
    return;
  }

  const values = filterWritableFillValues(action.values || {});
  const keys = Object.keys(values);
  if (!keys.length) return;

  const confirmed = await confirmAssistantFormFill({
    values,
    formItems: formMeta.value?.form_config?.items,
  });
  if (!confirmed) return;

  Object.assign(formData, values);
  ElMessage.success($t('global-ai-assistant.formFillApplied'));
}

const surfaceActive = ref(true);

const unsubscribeAssistantFill = subscribeAssistantClientActions((action) => {
  if (action.client_action !== 'propose_form_fill') return false;
  if (!surfaceActive.value) return false;
  if (props.assistantActive === false) return false;
  if (isPublicMode.value) return false;
  if (action.form_code !== formCode.value) return false;
  if (mode.value !== 'add' && mode.value !== 'edit') return false;
  const runtime = getFormRuntimeContext();
  // 列表弹窗打开时交给 Dialog
  if (
    runtime?.view_type === 'list' &&
    (runtime.mode === 'add' || runtime.mode === 'edit')
  ) {
    return false;
  }
  void handleAssistantFormFill(action);
  return true;
});

watch(
  () => props.assistantActive,
  (active) => {
    if (active) {
      syncAssistantFormContext();
    }
  },
);

onActivated(() => {
  surfaceActive.value = true;
  if (!props.standalone) {
    syncAssistantFormContext();
  }
});

onDeactivated(() => {
  surfaceActive.value = false;
  if (!props.standalone) {
    clearFormRuntimeContext(formCode.value || undefined);
  }
});

onUnmounted(() => {
  unsubscribeAssistantFill();
  // 全页路由离开时清上下文；列表内嵌 standalone 由 host 继续持有
  if (!props.standalone) {
    clearFormRuntimeContext(formCode.value || undefined);
  }
});

// 页面标题
const pageTitle = computed(() => {
  const formName = formMeta.value?.name || '';
  if (props.standalone && formViewSettings.value) {
    return formName || $t('form-manager.views.types.form');
  }
  const titles = {
    add: `新增${formName}`,
    edit: `编辑${formName}`,
    view: `查看${formName}`,
  };
  return titles[mode.value];
});

// 是否只读模式（查看模式或无对应操作权限）
const isFormReadonly = computed(() => {
  if (
    (props.standalone || isPublicMode.value) &&
    mode.value === 'add' &&
    !alreadySubmitted.value &&
    !showSuccessPage.value
  ) {
    return false;
  }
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
  if (isPublicMode.value) {
    return false;
  }
  if (props.standalone && formViewSettings.value) {
    return !formViewSettings.value.hideBackButton;
  }
  const pageConfig = formMeta.value?.list_config?.page;
  return pageConfig?.showBackButton ?? false;
});

const successTitle = computed(
  () => formViewSettings.value?.successTitle?.trim() || '',
);

const successMessage = computed(
  () => formViewSettings.value?.successMessage?.trim() || '',
);

const isStandaloneView = computed(
  () => props.standalone || isPublicMode.value,
);

/** 独立整页布局（公开分享 / 表单视图 / 列表 Page 容器路由） */
const isFullPageLayout = computed(() => {
  if (isStandaloneView.value) {
    return true;
  }
  const path = route.path;
  if (!path.includes('/form-render/')) {
    return false;
  }
  return /\/(add|edit|view)(?:\/|$)/.test(path);
});

const isAlreadySubmittedView = computed(
  () => showSuccessPage.value && alreadySubmitted.value,
);

const successResultIcon = computed(() =>
  isAlreadySubmittedView.value ? 'warning' : 'success',
);

const successResultTitle = computed(() => {
  if (isAlreadySubmittedView.value) {
    return $t('form-manager.views.formDesigner.alreadySubmittedTitle');
  }
  return (
    successTitle.value ||
    $t('form-manager.views.formDesigner.successTitlePlaceholder')
  );
});

const successResultSubtitle = computed(() => {
  if (isAlreadySubmittedView.value) {
    const policy = formViewSettings.value?.submitPolicy;
    if (policy === 'once_per_browser' || isPublicMode.value) {
      return $t('form-manager.views.formDesigner.submitPolicyOnceBrowser');
    }
    return $t('form-manager.views.formDesigner.submitPolicyOnce');
  }
  return successMessage.value;
});

const showFillAgainButton = computed(
  () =>
    isStandaloneView.value
    && showSuccessPage.value
    && !alreadySubmitted.value
    && formViewSettings.value?.submitPolicy !== 'once_per_user'
    && formViewSettings.value?.submitPolicy !== 'once_per_browser',
);

function handleFillAgain() {
  showSuccessPage.value = false;
  alreadySubmitted.value = false;
  existingSubmissionId.value = null;
  resetFormData();
  if (formMeta.value?.form_config?.items) {
    initFormData(formMeta.value.form_config.items, formMeta.value.form_config.tableConfigs);
  }
}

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

const resolvedFormContainerStyle = computed(() =>
  resolveFormContainerStyle(formConf.value || {}, {
    defaultPadding: 48,
    defaultMaxWidth: '100%',
    borderRadius: 12,
    noBorderRadius: 12,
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
  syncAssistantFormContext();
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

async function checkExistingSubmission() {
  if (!props.standalone && !isPublicMode.value) {
    return;
  }

  const policy = formViewSettings.value?.submitPolicy;
  if (policy !== 'once_per_user' && policy !== 'once_per_browser') {
    return;
  }

  try {
    if (isPublicMode.value && props.publicToken) {
      if (
        policy === 'once_per_browser' &&
        isFormPublicSubmittedLocally(props.publicToken)
      ) {
        alreadySubmitted.value = true;
        showSuccessPage.value = true;
        return;
      }
      const result = await getFormPublicSubmittedApi(props.publicToken);
      if (result?.submitted) {
        alreadySubmitted.value = true;
        showSuccessPage.value = true;
        markFormPublicSubmittedLocally(props.publicToken);
      }
      return;
    }

    if (!props.viewId || policy !== 'once_per_user') {
      return;
    }

    const result = await getMySubmissionApi(formCode.value, props.viewId);
    if (result?.id) {
      alreadySubmitted.value = true;
      existingSubmissionId.value = result.id;
      showSuccessPage.value = true;
    }
  } catch {
    // ignore
  }
}

// 加载表单元数据
async function loadFormMeta() {
  if (isPublicMode.value) {
    if (!props.publicToken) return;
    loading.value = true;
    publicLinkExpired.value = false;
    try {
      formPermissions.value = {
        view: true,
        add: true,
        edit: false,
        delete: false,
        export: false,
        import: false,
      };
      fieldPermissions.value = {};

      const schema = await getFormPublicShareApi(props.publicToken);
      publicViewConfig.value = normalizeFormViewConfig(schema.view_config);
      formMeta.value = {
        id: schema.form_id,
        name: schema.form_name,
        code: schema.form_code,
        form_type: 'normal',
        description: schema.form_description || '',
        status: 'published',
        version: 1,
        db_config: '',
        main_table: '',
        main_table_schema: '',
        main_table_database: '',
        form_config: schema.form_config || {},
        list_config: {},
        views_config: {},
        sort: 0,
        show_in_mobile: false,
        icon: '',
        icon_bg_color: '',
        sys_create_datetime: '',
        sys_update_datetime: '',
      };

      await checkExistingSubmission();
      if (alreadySubmitted.value) {
        return;
      }

      const { loaded } = await runFormLoadPipeline({
        hooks: formMeta.value.form_config?.lifecycleHooks,
        mode: 'add',
        formCode: schema.form_code,
        formData,
        formItems: formConf.value?.items,
        routeQuery: route.query as Record<string, any>,
        initForm: () => {
          if (formMeta.value?.form_config?.items) {
            initFormData(formMeta.value.form_config.items, formMeta.value.form_config.tableConfigs);
          }
        },
        applyDefaults: () => {
          applyRouteDefaultFormData(
            formData,
            route.query as Record<string, any>,
          );
        },
        onBlocked: () => {
          // 公开页无返回路径，阻塞时保持当前页
        },
      });

      if (!loaded) {
        return;
      }
    } catch (error: any) {
      console.error('Failed to load public form:', error);
      const detail = error?.response?.data?.detail;
      const errorCode =
        detail && typeof detail === 'object' ? detail.code : undefined;
      const status = error?.response?.status;
      if (errorCode === 'EXPIRED' || status === 410) {
        publicLinkExpired.value = true;
        return;
      }
      ElMessage.error(
        (detail && typeof detail === 'object' ? detail.message : undefined) ||
          error?.message ||
          $t('form-manager.views.formDesigner.publicLoadFailed'),
      );
    } finally {
      loading.value = false;
    }
    return;
  }

  if (!formCode.value) return;

  loading.value = true;
  let applyPendingFill = false;
  try {
    await Promise.all([loadFieldPermissions(), loadFormPermissions()]);

    formMeta.value = await getFormByCodeApi(formCode.value);
    await checkExistingSubmission();
    if (alreadySubmitted.value) {
      if (mode.value === 'add') {
        consumePendingFormFill(formCode.value);
      }
      return;
    }

    const currentEditId =
      (mode.value === 'edit' || mode.value === 'view') && editId.value
        ? editId.value
        : undefined;

    const { loaded } = await runFormLoadPipeline({
      hooks: formMeta.value.form_config?.lifecycleHooks,
      mode: mode.value,
      formCode: formCode.value,
      formData,
      formItems: formConf.value?.items,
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
        if (!props.standalone) {
          handleBack();
        }
      },
    });

    if (!loaded) {
      if (mode.value === 'add') {
        consumePendingFormFill(formCode.value);
      }
      return;
    }
    syncAssistantFormContext();
    applyPendingFill = mode.value === 'add' && !isPublicMode.value;
  } catch (error: any) {
    if (mode.value === 'add') {
      consumePendingFormFill(formCode.value);
    }
    console.error('Failed to load form meta:', error);
    ElMessage.error(error?.message || '加载表单配置失败');
    if (!props.standalone) {
      handleBack();
    }
  } finally {
    loading.value = false;
  }

  if (applyPendingFill) {
    const pending = consumePendingFormFill(formCode.value);
    if (pending) {
      await nextTick();
      void handleAssistantFormFill(pending);
    }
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
    // 公开模式不调用需登录的编码生成接口
    if (!isPublicMode.value) {
      await ensureSubmitCodeGenerators(
        formMeta.value!.form_config.items,
        formData,
        formCode.value,
      );
    }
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
        formItems: formConf.value?.items,
        savedId: hookMode === 'edit' ? editId.value : undefined,
        payload,
      },
    );
    if (beforeResult.blocked) {
      return;
    }

    if (mode.value === 'add') {
      const result =
        isPublicMode.value && props.publicToken
          ? await submitFormPublicShareApi(props.publicToken, payload)
          : await createFormDataApi(formCode.value, payload, {
              viewId: props.viewId,
            });

      await executeFormLifecycleHooks(
        lifecycleHooks,
        'afterSubmitSuccess',
        'add',
        {
          formCode: formCode.value,
          formData,
          formItems: formConf.value?.items,
          savedId: getRowPk(result, pkField.value),
          payload,
          response: result,
        },
      );

      ElMessage.success('创建成功');

      if (props.standalone || isPublicMode.value) {
        const policy = formViewSettings.value?.submitPolicy;
        if (
          isPublicMode.value &&
          props.publicToken &&
          (policy === 'once_per_browser' || policy === 'once_per_user')
        ) {
          markFormPublicSubmittedLocally(props.publicToken);
          alreadySubmitted.value = true;
          showSuccessPage.value = true;
          return;
        }

        const formAction = formViewSettings.value?.afterSubmitAction || 'success';
        if (formAction === 'success') {
          showSuccessPage.value = true;
          return;
        }
        if (formAction === 'continueAdd') {
          resetFormData();
          if (formMeta.value?.form_config?.items) {
            initFormData(formMeta.value.form_config.items, formMeta.value.form_config.tableConfigs);
          }
          showSuccessPage.value = false;
          return;
        }
      }

      if (action === 'editMode' && result) {
        const pkVal = getRowPk(result, pkField.value);
        if (pkVal != null) {
          const editPath = route.path.replace(/\/add$/, `/edit/${pkVal}`);
          router.replace(editPath);
          return;
        }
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
          formItems: formConf.value?.items,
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
    const detail = error?.response?.data?.detail;
    const errorCode =
      detail && typeof detail === 'object' ? detail.code : undefined;
    if (
      isPublicMode.value &&
      (error?.response?.status === 409 || errorCode === 'ALREADY_SUBMITTED')
    ) {
      if (props.publicToken) {
        markFormPublicSubmittedLocally(props.publicToken);
      }
      alreadySubmitted.value = true;
      showSuccessPage.value = true;
      return;
    }
    if (
      isPublicMode.value &&
      (error?.response?.status === 410 || errorCode === 'EXPIRED')
    ) {
      publicLinkExpired.value = true;
      showSuccessPage.value = false;
      return;
    }
    await executeFormLifecycleHooks(
      formMeta.value?.form_config?.lifecycleHooks,
      'afterSubmitFail',
      mode.value === 'add' ? 'add' : 'edit',
      {
        formCode: formCode.value,
        formData,
        formItems: formConf.value?.items,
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
  if (match && match[1]) {
    // 子应用模式
    router.push(`/app/${match[1]}/form-render/${formCode.value}`);
  } else {
    // 主应用模式
    router.push(`/form-render/${formCode.value}`);
  }
}

onMounted(() => {
  loadFormMeta();
});

// 监听路由变化
watch(
  () => [
    route.params.code,
    route.params.id,
    route.path,
    props.publicToken,
  ],
  () => {
    resetFormData();
    showSuccessPage.value = false;
    alreadySubmitted.value = false;
    publicLinkExpired.value = false;
    publicViewConfig.value = null;
    loadFormMeta();
  },
);
</script>

<template>
  <div
    class="form-page-container bg-background-deep"
    :class="{
      'form-page-container-standalone': isFullPageLayout,
      'form-page-container-route': isFullPageLayout && !isStandaloneView,
    }"
  >
    <!-- 固定头部 -->
    <div class="form-page-header">
      <div
        class="header-content"
        :class="{ 'header-content-standalone': isFullPageLayout }"
      >
        <div class="header-back flex items-center gap-2">
          <ElButton v-if="showBackButton" text @click="handleBack">
            <template #icon>
              <ArrowLeftIcon class="size-4" />
            </template>
            返回
          </ElButton>
          <h1 class="header-title">{{ pageTitle }}</h1>
          <p v-if="formMeta?.description" class="header-description">
            {{ formMeta.description }}
          </p>
        </div>
        <div class="header-center">
          <!-- <h1 class="header-title">{{ pageTitle }}</h1>
          <p v-if="formMeta?.description" class="header-description">
            {{ formMeta.description }}
          </p> -->
        </div>
        <div class="header-actions">
          <ElButton
            v-if="!isReadonly && !showSuccessPage && !alreadySubmitted"
            type="primary"
            :loading="saving"
            @click="handleSave"
          >
            <template #icon>
              <SaveIcon class="size-4" />
            </template>
            保存
          </ElButton>
        </div>
      </div>
    </div>

    <!-- 可滚动内容区域 -->
    <div v-loading="loading" class="form-page-content">
      <div
        class="form-page-content-inner"
        :class="{ 'form-page-content-inner-standalone': isFullPageLayout }"
      >
        <div v-if="showSuccessPage" class="success-panel-wrapper">
          <div
            class="success-panel-card"
            :style="resolvedFormContainerStyle"
          >
            <ElResult
              :icon="successResultIcon"
              :title="successResultTitle"
            >
              <template #sub-title>
                <p v-if="successResultSubtitle" class="success-subtitle">
                  {{ successResultSubtitle }}
                </p>
              </template>
              <template #extra>
                <div class="success-actions">
                  <ElButton
                    v-if="showFillAgainButton"
                    type="primary"
                    @click="handleFillAgain"
                  >
                    <template #icon>
                      <CirclePlusIcon class="size-4" />
                    </template>
                    {{ $t('form-manager.views.formDesigner.fillAgain') }}
                  </ElButton>
                  <ElButton v-if="showBackButton" @click="handleBack">
                    <template #icon>
                      <ArrowLeftIcon class="size-4" />
                    </template>
                    {{ $t('common.back') }}
                  </ElButton>
                </div>
              </template>
            </ElResult>
          </div>
        </div>

        <div
          v-else-if="publicLinkExpired"
          class="success-page flex min-h-[320px] items-center justify-center p-6"
        >
          <ElResult
            icon="warning"
            :title="$t('form-manager.views.formDesigner.shareLinkExpired')"
            :sub-title="$t('form-manager.views.formDesigner.publicLinkExpired')"
          />
        </div>

        <div
          v-else-if="!loading && formMeta"
          class="form-container-shell"
          :class="{ 'form-container-shell-standalone': isFullPageLayout }"
        >
          <div class="form-container" :style="resolvedFormContainerStyle">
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
        </div>

        <div v-else-if="!loading && !formMeta" class="empty-state">
          <p class="text-muted-foreground">表单配置不存在</p>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.form-page-container {
  display: flex;
  flex-direction: column;
  height: 100%;
  overflow: hidden;
}

.form-page-container-standalone {
  flex: 1;
  height: 100%;
  min-height: 0;
}

/* 列表 Page 容器直出路由（无外层 h-screen 包裹） */
.form-page-container-route {
  min-height: 100vh;
}

.form-page-container-standalone .form-page-content {
  display: flex;
  flex: 1;
  flex-direction: column;
}

.form-page-container-standalone .form-page-content-inner-standalone {
  display: flex;
  flex: 1;
  flex-direction: column;
  min-height: 100%;
}

.form-page-container-standalone .form-container-shell-standalone,
.form-page-container-standalone .success-panel-wrapper,
.form-page-container-standalone .success-page,
.form-page-container-standalone .empty-state {
  flex: 1;
  width: 100%;
}

.form-container-shell-standalone {
  display: flex;
  flex-direction: column;
  min-height: 100%;
}

.form-container-shell-standalone .form-container {
  flex: 1;
  min-height: 100%;
}

.form-page-header {
  flex-shrink: 0;
  padding: 16px 24px;
  margin: 12px;
  background-color: var(--el-bg-color);
  /* border-bottom: 2px solid var(--el-bg-color-page); */
  border-radius: 12px;
}

.header-content {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
}

.header-content-standalone {
  margin: 0 auto;
  padding: 0 16px;
}

.header-back {
  flex-shrink: 0;
}

.header-center {
  flex: 1;
  min-width: 0;
  text-align: center;
}

.header-title {
  margin: 0;
  font-size: 18px;
  font-weight: 600;
  color: var(--el-text-color-primary);
  line-height: 1.5;
}

.header-description {
  margin: 4px 0 0;
  font-size: 14px;
  color: var(--el-text-color-secondary);
  line-height: 1.5;
}

.header-actions {
  flex-shrink: 0;
}

.form-page-content {
  flex: 1;
  overflow-y: auto;
  padding: 24px;
}

.form-page-content-inner {
  min-height: 100%;
}

.form-page-content-inner-standalone {
  width: 100%;
  max-width: none;
  margin: 0;
  padding: 0 16px;
}

.success-panel-wrapper {
  display: flex;
  justify-content: center;
  padding: 24px 0 48px;
}

.success-panel-card {
  width: 100%;
}

.success-panel-card :deep(.el-result) {
  padding: 32px 24px 40px;
}

.success-panel-card :deep(.el-result__icon svg) {
  width: 72px;
  height: 72px;
}

.success-subtitle {
  margin: 0;
  max-width: 520px;
  font-size: 14px;
  line-height: 1.6;
  color: var(--el-text-color-secondary);
}

.success-actions {
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  gap: 12px;
  margin-top: 8px;
}

/* .form-container 的所有样式通过动态绑定设置 */
.form-container {
  box-sizing: border-box;
}

.empty-state {
  display: flex;
  align-items: center;
  justify-content: center;
  height: 100%;
  min-height: 400px;
}

/* 滚动条样式 */
.form-page-content {
  scrollbar-width: thin;
  scrollbar-color: var(--el-border-color) transparent;
}

.form-page-content::-webkit-scrollbar {
  width: 6px;
  height: 6px;
}

.form-page-content::-webkit-scrollbar-thumb {
  background-color: var(--el-border-color);
  border-radius: 3px;
}

.form-page-content::-webkit-scrollbar-thumb:hover {
  background-color: var(--el-border-color-dark);
}

.form-page-content::-webkit-scrollbar-track {
  background-color: transparent;
}
</style>
