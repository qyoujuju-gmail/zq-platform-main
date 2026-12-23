export type AssistantClientActionType =
  | 'apply_list_filters'
  | 'navigate'
  | 'open_form_add'
  | 'propose_form_fill';

export interface AssistantListFilterItem {
  field: string;
  op: string;
  value: unknown;
}

export interface ApplyListFiltersAction {
  client_action: 'apply_list_filters';
  form_code: string;
  view_id?: string;
  filters: AssistantListFilterItem[];
  summary?: string;
}

export interface ProposeFormFillAction {
  client_action: 'propose_form_fill';
  form_code: string;
  values: Record<string, unknown>;
  summary?: string;
}

export interface OpenFormAddAction {
  client_action: 'open_form_add';
  form_code: string;
  /** 打开新增后可选预填（仍需用户确认） */
  values?: Record<string, unknown>;
  summary?: string;
}

export interface NavigateAction {
  client_action: 'navigate';
  path: string;
  title?: string;
  summary?: string;
  form_code?: string;
  mode?: string;
  record_id?: string;
}

export type AssistantClientAction =
  | ApplyListFiltersAction
  | NavigateAction
  | OpenFormAddAction
  | ProposeFormFillAction;

/** 返回 true 表示本监听器已认领并处理该动作 */
type Listener = (action: AssistantClientAction) => boolean | void;

const listeners = new Set<Listener>();

/** 打开新增后待消费的预填（列表弹窗 / 独立新增页） */
let pendingFormFill: ProposeFormFillAction | null = null;

export function setPendingFormFill(
  action: Omit<ProposeFormFillAction, 'client_action'> | null,
) {
  if (!action?.form_code) {
    pendingFormFill = null;
    return;
  }
  const values = action.values || {};
  if (!Object.keys(values).length) {
    pendingFormFill = null;
    return;
  }
  pendingFormFill = {
    client_action: 'propose_form_fill',
    form_code: action.form_code,
    values,
    summary: action.summary,
  };
}

export function consumePendingFormFill(
  formCode?: string,
): ProposeFormFillAction | null {
  if (!pendingFormFill) return null;
  if (formCode && pendingFormFill.form_code !== formCode) return null;
  const next = pendingFormFill;
  pendingFormFill = null;
  return next;
}

export function peekPendingFormFill(
  formCode?: string,
): ProposeFormFillAction | null {
  if (!pendingFormFill) return null;
  if (formCode && pendingFormFill.form_code !== formCode) return null;
  return pendingFormFill;
}

function isValidAction(action: AssistantClientAction): boolean {
  if (!action?.client_action) return false;
  if (action.client_action === 'navigate') {
    const path = action.path;
    return (
      typeof path === 'string' &&
      path.startsWith('/') &&
      !path.startsWith('//') &&
      !path.includes('\\') &&
      !path.split('/').includes('..')
    );
  }
  return typeof (action as { form_code?: string }).form_code === 'string';
}

export function emitAssistantClientAction(action: AssistantClientAction): number {
  if (!isValidAction(action)) return 0;
  let handled = 0;
  listeners.forEach((listener) => {
    try {
      if (listener(action) === true) {
        handled += 1;
      }
    } catch (error) {
      console.warn('[assistantClientActions] listener error', error);
    }
  });
  return handled;
}

export function subscribeAssistantClientActions(listener: Listener) {
  listeners.add(listener);
  return () => {
    listeners.delete(listener);
  };
}

/** @returns 认领该动作的监听器数量 */
export function tryEmitFromToolResult(result: unknown): number {
  if (!result || typeof result !== 'object') return 0;
  const data = result as Record<string, any>;
  if (data.ok !== true) return 0;
  const actionType = data.client_action;
  if (
    actionType !== 'apply_list_filters' &&
    actionType !== 'propose_form_fill' &&
    actionType !== 'open_form_add' &&
    actionType !== 'navigate'
  ) {
    return 0;
  }
  if (actionType === 'navigate') {
    if (
      typeof data.path !== 'string' ||
      !data.path.startsWith('/') ||
      data.path.startsWith('//') ||
      data.path.includes('\\') ||
      data.path.split('/').includes('..')
    ) {
      return 0;
    }
    return emitAssistantClientAction(data as NavigateAction);
  }
  if (!data.form_code || typeof data.form_code !== 'string') return 0;
  return emitAssistantClientAction(data as AssistantClientAction);
}
