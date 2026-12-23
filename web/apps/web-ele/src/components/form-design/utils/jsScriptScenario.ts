import type { FormLifecycleEvent } from '../store/formDesignStore';

export type JsScriptScenario =
  | 'field_custom'
  | 'button_action'
  | 'form_lifecycle'
  | 'list_button_hook'
  | 'custom_block'
  | 'custom_page';

export type JsScriptFieldRole = 'callbackScript' | 'script';

export type ButtonScriptMode = 'action' | 'callback';

export interface JsScriptFieldInfo {
  field: string;
  label: string;
  type?: string;
  group?: string;
  insertCode?: string;
}

export interface JsScriptHelpContext {
  currentField?: string;
  lifecycleEvent?: FormLifecycleEvent;
  scriptField?: JsScriptFieldRole;
  buttonScriptMode?: ButtonScriptMode;
  buttonEvent?: string;
}

export interface JsScriptAIContext extends JsScriptHelpContext {
  formName?: string;
  formCode?: string;
  blockLabel?: string;
  buttonLabel?: string;
  pageWidgets?: Array<{ id: string; type: string; title?: string }>;
}
