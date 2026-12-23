import type {
  FormLifecycleActionConfig,
  FormLifecycleActionType,
} from '#/components/form-design/store/formDesignStore';

import { v4 as uuidv4 } from 'uuid';

export type ListButtonKey =
  | 'add'
  | 'batchDelete'
  | 'delete'
  | 'edit'
  | 'export'
  | 'import'
  | 'view';

export type ListButtonEvent =
  | 'afterClickFail'
  | 'afterClickSuccess'
  | 'beforeClick';

export interface ListButtonHook {
  id: string;
  enabled: boolean;
  button: ListButtonKey;
  event: ListButtonEvent;
  actionType: FormLifecycleActionType;
  actionConfig: FormLifecycleActionConfig;
  blockOnError?: boolean;
  sort: number;
}

export interface ListButtonContext {
  formCode: string;
  button: ListButtonKey;
  row?: Record<string, any>;
  selectedRows?: Record<string, any>[];
  selectedIds?: string[];
  error?: any;
  response?: any;
}

export interface ListButtonHookResult {
  blocked: boolean;
}

const LIST_BUTTON_KEYS = new Set<ListButtonKey>([
  'add',
  'view',
  'edit',
  'delete',
  'batchDelete',
  'export',
  'import',
]);

const LIST_BUTTON_EVENTS = new Set<ListButtonEvent>([
  'beforeClick',
  'afterClickSuccess',
  'afterClickFail',
]);

const ACTION_TYPES = new Set<FormLifecycleActionType>([
  'script',
  'dataSource',
  'redirect',
  'message',
  'workflow',
]);

/** 加载/保存时规范化 buttonHooks，避免旧数据缺少字段 */
export function normalizeListButtonHooks(hooks: unknown): ListButtonHook[] {
  if (!Array.isArray(hooks)) return [];

  return hooks
    .map((hook: any, index: number) => {
      const button = LIST_BUTTON_KEYS.has(hook?.button)
        ? hook.button
        : 'add';
      const event = LIST_BUTTON_EVENTS.has(hook?.event)
        ? hook.event
        : 'beforeClick';
      const actionType = ACTION_TYPES.has(hook?.actionType)
        ? hook.actionType
        : 'message';

      return {
        id: typeof hook?.id === 'string' && hook.id ? hook.id : uuidv4(),
        enabled: hook?.enabled !== false,
        button,
        event,
        actionType,
        actionConfig: (hook?.actionConfig || {}) as FormLifecycleActionConfig,
        blockOnError: hook?.blockOnError === true,
        sort: typeof hook?.sort === 'number' ? hook.sort : index,
      } satisfies ListButtonHook;
    })
    .sort((a, b) => a.sort - b.sort);
}
