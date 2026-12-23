import { computed, ref } from 'vue';

export type FormRuntimeMode = 'list' | 'add' | 'edit' | 'view';

export interface FormRuntimePermissions {
  view?: boolean;
  add?: boolean;
  edit?: boolean;
  delete?: boolean;
  export?: boolean;
  import?: boolean;
}

/** 在线表单运行页注册给全局助手的上下文 */
export interface FormRuntimeContextState {
  page_type: 'online_form_runtime';
  form_code: string;
  form_name?: string;
  view_id?: string;
  view_type?: string;
  view_name?: string;
  mode?: FormRuntimeMode;
  record_id?: string;
  permissions?: FormRuntimePermissions;
}

const runtimeContext = ref<FormRuntimeContextState | null>(null);

function pickField<K extends keyof FormRuntimeContextState>(
  partial: Partial<FormRuntimeContextState>,
  prev: FormRuntimeContextState | null,
  key: K,
  sameForm: boolean,
): FormRuntimeContextState[K] | undefined {
  // 调用方显式传入（含 undefined）时覆盖，避免列表 view 残留到增改页
  if (Object.prototype.hasOwnProperty.call(partial, key)) {
    return partial[key];
  }
  if (sameForm) return prev?.[key];
  return undefined;
}

/**
 * 模块级注册表：form-view-host / FormDataList / FormPage 写入，
 * useAssistantPageContext 读取并合并进 page_context。
 */
export function useFormRuntimeContext() {
  const context = computed(() => runtimeContext.value);

  function setContext(partial: Partial<FormRuntimeContextState> & { form_code: string }) {
    const prev = runtimeContext.value;
    const sameForm = prev?.form_code === partial.form_code;
    runtimeContext.value = {
      page_type: 'online_form_runtime',
      form_code: partial.form_code,
      form_name: pickField(partial, prev, 'form_name', sameForm),
      view_id: pickField(partial, prev, 'view_id', sameForm),
      view_type: pickField(partial, prev, 'view_type', sameForm),
      view_name: pickField(partial, prev, 'view_name', sameForm),
      mode: pickField(partial, prev, 'mode', sameForm),
      record_id: pickField(partial, prev, 'record_id', sameForm),
      permissions: pickField(partial, prev, 'permissions', sameForm),
    };
  }

  function patchContext(partial: Partial<FormRuntimeContextState>) {
    if (!runtimeContext.value) {
      if (!partial.form_code) return;
      setContext({
        form_code: partial.form_code,
        ...partial,
      });
      return;
    }
    if (partial.form_code && partial.form_code !== runtimeContext.value.form_code) {
      return;
    }
    runtimeContext.value = {
      ...runtimeContext.value,
      ...partial,
      page_type: 'online_form_runtime',
      form_code: runtimeContext.value.form_code,
    };
  }

  function clearContext(formCode?: string) {
    if (formCode && runtimeContext.value?.form_code !== formCode) return;
    runtimeContext.value = null;
  }

  function getContext() {
    return runtimeContext.value;
  }

  return {
    context,
    setContext,
    patchContext,
    clearContext,
    getContext,
  };
}
