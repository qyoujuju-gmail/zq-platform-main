import type { ComputedRef, InjectionKey, Ref } from 'vue';
import { inject } from 'vue';

import { storeToRefs } from 'pinia';

import { useFormDesignStore } from '../store/formDesignStore';

export const FORM_DESIGN_CONF_KEY: InjectionKey<
  Ref<ReturnType<typeof useFormDesignStore>['formConf']['value']>
> = Symbol('formDesignConf');

export const FORM_DESIGN_ACTIVE_ID_KEY: InjectionKey<Ref<string | null>> =
  Symbol('formDesignActiveId');

export interface FormDesignPanelState {
  leftPanelCollapsed: Ref<boolean>;
  rightPanelCollapsed: Ref<boolean>;
  previewMode: Ref<'mobile' | 'pc'>;
  toggleLeftPanel: () => void;
  toggleRightPanel: () => void;
  togglePreviewMode: () => void;
}

export const FORM_DESIGN_PANEL_STATE_KEY: InjectionKey<FormDesignPanelState> =
  Symbol('formDesignPanelState');

export interface FormDesignHistoryActions {
  canUndo: ComputedRef<boolean>;
  canRedo: ComputedRef<boolean>;
  undo: () => void;
  redo: () => void;
  resetHistory: () => void;
}

/** AI 预览画布上下文（通过 prop 传递 ref，避免 Drawer teleport 导致 inject 失效） */
export interface FormAIPreviewContext {
  formConf: Ref<ReturnType<typeof useFormDesignStore>['formConf']['value']>;
  activeId: Ref<string | null>;
  history: FormDesignHistoryActions;
}

export const FORM_DESIGN_HISTORY_KEY: InjectionKey<FormDesignHistoryActions> =
  Symbol('formDesignHistory');

export function useIsolatedFormDesignContext() {
  return inject(FORM_DESIGN_CONF_KEY, null) !== null;
}

export function useFormDesignConf() {
  const injected = inject(FORM_DESIGN_CONF_KEY, null);
  const store = useFormDesignStore();
  const { formConf } = storeToRefs(store);
  return injected ?? formConf;
}

export function useFormDesignActiveId() {
  const injected = inject(FORM_DESIGN_ACTIVE_ID_KEY, null);
  const store = useFormDesignStore();
  const { activeId } = storeToRefs(store);
  return injected ?? activeId;
}

export function useFormDesignPanelState(): FormDesignPanelState {
  const injected = inject(FORM_DESIGN_PANEL_STATE_KEY, null);
  if (injected) {
    return injected;
  }

  const store = useFormDesignStore();
  const { leftPanelCollapsed, rightPanelCollapsed, previewMode } =
    storeToRefs(store);

  return {
    leftPanelCollapsed,
    rightPanelCollapsed,
    previewMode,
    toggleLeftPanel: store.toggleLeftPanel,
    toggleRightPanel: store.toggleRightPanel,
    togglePreviewMode: store.togglePreviewMode,
  };
}

export function useFormDesignHistory(): FormDesignHistoryActions | null {
  return inject(FORM_DESIGN_HISTORY_KEY, null);
}
