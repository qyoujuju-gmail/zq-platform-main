import { createApp, type App } from 'vue';

import { $t } from '@vben/locales';

import { findFormItemByField } from '#/components/form-design/utils/codeCompositionHelpers';

import AssistantFormFillConfirmDialog from '../AssistantFormFillConfirmDialog.vue';

export interface AssistantFormFillPreviewItem {
  field: string;
  label: string;
  display: string;
}

export function formatAssistantFillDisplayValue(value: unknown): string {
  if (value == null || value === '') return '—';
  if (typeof value === 'boolean') {
    return value ? $t('common.yes') : $t('common.no');
  }
  if (Array.isArray(value)) {
    if (!value.length) return '—';
    return value
      .map((item) => {
        if (item == null) return '';
        if (typeof item === 'object') {
          const obj = item as Record<string, unknown>;
          return String(
            obj.label ?? obj.name ?? obj.title ?? JSON.stringify(item),
          );
        }
        return String(item);
      })
      .filter(Boolean)
      .join('、');
  }
  if (typeof value === 'object') {
    const obj = value as Record<string, unknown>;
    if (obj.label != null) return String(obj.label);
    if (obj.name != null) return String(obj.name);
    if (obj.title != null) return String(obj.title);
    try {
      return JSON.stringify(value);
    } catch {
      return String(value);
    }
  }
  return String(value);
}

export function buildAssistantFormFillPreviewItems(
  values: Record<string, unknown>,
  formItems?: any[] | null,
): AssistantFormFillPreviewItem[] {
  return Object.entries(values || {}).map(([field, value]) => {
    const item =
      formItems && formItems.length
        ? findFormItemByField(formItems as any, field)
        : null;
    return {
      field,
      label: String(item?.label || field),
      display: formatAssistantFillDisplayValue(value),
    };
  });
}

/** 弹出 ZqDialog + ZqDesc 预填确认框；确认返回 true，取消/关闭返回 false */
export async function confirmAssistantFormFill(options: {
  values: Record<string, unknown>;
  formItems?: any[] | null;
}): Promise<boolean> {
  const items = buildAssistantFormFillPreviewItems(
    options.values,
    options.formItems,
  );
  if (!items.length) return false;

  return await new Promise<boolean>((resolve) => {
    const container = document.createElement('div');
    document.body.appendChild(container);

    let app: App<Element> | null = null;
    let done = false;

    const cleanup = (result: boolean) => {
      if (done) return;
      done = true;
      resolve(result);
      // 等关闭动画后再卸载
      window.setTimeout(() => {
        app?.unmount();
        app = null;
        container.remove();
      }, 280);
    };

    app = createApp(AssistantFormFillConfirmDialog, {
      items,
      onConfirm: () => cleanup(true),
      onCancel: () => cleanup(false),
      onClosed: () => cleanup(false),
    });
    app.mount(container);
  });
}
