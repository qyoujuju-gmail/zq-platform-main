import type { FieldPermissions, FormPermissions } from '#/api/online-dev/form-data-api';
import type { FormMeta } from '#/api/online-dev/form-manager';

import { computed, reactive, ref, type Ref } from 'vue';
import type { RouteLocationNormalizedLoaded } from 'vue-router';

import { ElMessage } from 'element-plus';

import {
  createFormDataApi,
  getFieldPermissionsApi,
  getFormDataDetailApi,
  getFormPermissionsApi,
  updateFormDataApi,
} from '#/api/online-dev/form-data-api';
import { ensureSubmitCodeGenerators } from '#/components/form-design/utils/ensureSubmitCodeGenerators';
import {
  executeFormLifecycleHooks,
  runFormLoadPipeline,
} from '#/utils/form-lifecycle-hooks';
import { resolveFormContainerStyle } from '#/utils/form-container-style';
import { useFormData, normalizeMultipleFieldsInFormData } from '#/views/online-dev/form-manager/composables/useFormData';
import {
  getRowPk,
  getRowUiKey,
  resolveFormPkField,
  resolveSubTablePkField,
} from '#/views/online-dev/form-render/utils/form-pk';

export type FormLayoutCrudMode = 'add' | 'edit' | 'list' | 'view';

export function useFormLayoutCrud(options: {
  formCode: Ref<string>;
  formMeta: Ref<FormMeta | null>;
  route: RouteLocationNormalizedLoaded;
  afterSaveAction: Ref<'close' | 'continueAdd' | 'editMode'>;
  onBack?: () => void;
}) {
  const layoutMode = ref<FormLayoutCrudMode>('list');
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

  const pkField = computed(() => resolveFormPkField(options.formMeta.value));

  const { initFormData, extractMainData, extractSubTables, resetFormData } =
    useFormData(layoutFormData);

  const formConf = computed(() => {
    return (
      options.formMeta.value?.form_config || {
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

  const layoutPageTitle = computed(() => {
    const formName = options.formMeta.value?.name || '';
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

  async function loadLayoutFormPermissions() {
    if (!options.formCode.value) return;
    try {
      layoutFormPermissions.value = await getFormPermissionsApi(
        options.formCode.value,
      );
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

  async function loadLayoutFieldPermissions() {
    if (!options.formCode.value) return;
    try {
      layoutFieldPermissions.value = await getFieldPermissionsApi(
        options.formCode.value,
      );
    } catch (error) {
      console.error('加载字段权限失败:', error);
      layoutFieldPermissions.value = {};
    }
  }

  async function applyLayoutFormDetail(id: string) {
    const detail = await getFormDataDetailApi(options.formCode.value, id);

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
          const subPk = resolveSubTablePkField(options.formMeta.value, key);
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
      options.formMeta.value?.form_config?.items || [],
    );
  }

  async function runLayoutLoadPipeline(): Promise<{ loaded: boolean }> {
    if (!options.formMeta.value || layoutMode.value === 'list') {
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
        hooks: options.formMeta.value.form_config?.lifecycleHooks,
        mode: currentMode,
        formCode: options.formCode.value,
        formData: layoutFormData,
        formItems: options.formMeta.value?.form_config?.items,
        editId: currentEditId,
        routeQuery: options.route.query as Record<string, any>,
        initForm: () => {
          if (options.formMeta.value?.form_config?.items) {
            initFormData(
              options.formMeta.value.form_config.items,
              options.formMeta.value.form_config.tableConfigs,
            );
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

  async function loadLayoutEditData() {
    await runLayoutLoadPipeline();
  }

  function handleLayoutBack() {
    layoutMode.value = 'list';
    layoutEditId.value = null;
    resetFormData();
    options.onBack?.();
  }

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
        options.formMeta.value!.form_config.items,
        layoutFormData,
        options.formCode.value,
      );
      const mainData = extractMainData(options.formMeta.value!.form_config.items);
      const subTables = extractSubTables(
        options.formMeta.value!.form_config.items,
        options.formMeta.value!.form_config.tableConfigs,
      );

      const payload = {
        main: mainData,
        sub_tables: subTables,
      };

      const action = options.afterSaveAction.value || 'close';
      const hookMode = layoutMode.value === 'add' ? 'add' : 'edit';
      const lifecycleHooks = options.formMeta.value?.form_config?.lifecycleHooks;

      const beforeResult = await executeFormLifecycleHooks(
        lifecycleHooks,
        'beforeSubmit',
        hookMode,
        {
          formCode: options.formCode.value,
          formData: layoutFormData,
          formItems: options.formMeta.value?.form_config?.items,
          savedId:
            hookMode === 'edit' ? layoutEditId.value ?? undefined : undefined,
          payload,
        },
      );
      if (beforeResult.blocked) {
        return;
      }

      if (layoutMode.value === 'add') {
        const result = await createFormDataApi(options.formCode.value, payload);

        await executeFormLifecycleHooks(
          lifecycleHooks,
          'afterSubmitSuccess',
          'add',
          {
            formCode: options.formCode.value,
            formData: layoutFormData,
            formItems: options.formMeta.value?.form_config?.items,
            savedId: getRowPk(result, pkField.value),
            payload,
            response: result,
          },
        );

        ElMessage.success('创建成功');

        if (action === 'editMode' && getRowPk(result, pkField.value) != null) {
          layoutEditId.value = getRowPk(result, pkField.value);
          layoutMode.value = 'edit';
          options.onBack?.();
          return;
        } else if (action === 'continueAdd') {
          resetFormData();
          if (options.formMeta.value?.form_config?.items) {
            initFormData(
              options.formMeta.value.form_config.items,
              options.formMeta.value.form_config.tableConfigs,
            );
          }
          options.onBack?.();
          return;
        }
      } else if (layoutMode.value === 'edit') {
        await updateFormDataApi(
          options.formCode.value,
          layoutEditId.value!,
          payload,
        );

        await executeFormLifecycleHooks(
          lifecycleHooks,
          'afterSubmitSuccess',
          'edit',
          {
            formCode: options.formCode.value,
            formData: layoutFormData,
            formItems: options.formMeta.value?.form_config?.items,
            savedId: layoutEditId.value ?? undefined,
            payload,
          },
        );

        ElMessage.success('更新成功');
        if (action !== 'close') {
          options.onBack?.();
          return;
        }
      }

      handleLayoutBack();
    } catch (error: any) {
      console.error('Failed to save form data:', error);
      await executeFormLifecycleHooks(
        options.formMeta.value?.form_config?.lifecycleHooks,
        'afterSubmitFail',
        layoutMode.value === 'add' ? 'add' : 'edit',
        {
          formCode: options.formCode.value,
          formData: layoutFormData,
          formItems: options.formMeta.value?.form_config?.items,
          error,
        },
      );
      ElMessage.error(error.message || '保存失败');
    } finally {
      layoutSaving.value = false;
    }
  }

  function openLayoutAdd() {
    layoutMode.value = 'add';
    layoutEditId.value = null;
    resetFormData();
    void runLayoutLoadPipeline();
  }

  function openLayoutView(row: any) {
    layoutMode.value = 'view';
    layoutEditId.value = getRowPk(row, pkField.value);
    void loadLayoutEditData();
  }

  function openLayoutEdit(row: any) {
    layoutMode.value = 'edit';
    layoutEditId.value = getRowPk(row, pkField.value);
    void loadLayoutEditData();
  }

  return {
    layoutMode,
    layoutEditId,
    layoutLoading,
    layoutSaving,
    layoutFormRef,
    layoutFormData,
    layoutFieldPermissions,
    layoutFormContainerStyle,
    layoutPageTitle,
    layoutIsFormReadonly,
    layoutIsReadonly,
    formConf,
    handleLayoutBack,
    handleLayoutSave,
    openLayoutAdd,
    openLayoutView,
    openLayoutEdit,
  };
}
