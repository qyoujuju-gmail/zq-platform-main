import type { CustomBlockScriptParts } from './customBlockScriptDocument';

export interface FormDesignPreviewPayload {
  formConf: Record<string, unknown>;
  formCode?: string;
  formName?: string;
}

export const FORM_DESIGN_PREVIEW_CHANNEL = 'form-design-preview';

const STORAGE_PREFIX = 'form-design-preview:';

export function getFormDesignPreviewStorageKey(sessionId: string) {
  return `${STORAGE_PREFIX}${sessionId}`;
}

function forEachFormItem(
  items: unknown[] | undefined,
  visitor: (item: Record<string, unknown>) => boolean | void,
): boolean {
  if (!Array.isArray(items) || items.length === 0) {
    return false;
  }

  for (const raw of items) {
    const item = raw as Record<string, unknown>;
    if (visitor(item) === true) {
      return true;
    }

    const columns = item.columns as Array<{ children?: unknown[] }> | undefined;
    if (columns?.length) {
      for (const col of columns) {
        if (forEachFormItem(col.children, visitor)) {
          return true;
        }
      }
    }

    const nestedItems = item.items as Array<{ children?: unknown[] }> | undefined;
    if (nestedItems?.length) {
      for (const nested of nestedItems) {
        if (forEachFormItem(nested.children, visitor)) {
          return true;
        }
      }
    }

    if (forEachFormItem(item.children as unknown[] | undefined, visitor)) {
      return true;
    }
  }

  return false;
}

export function patchCustomBlockInFormConf(
  formConf: Record<string, unknown>,
  blockItemId: string,
  parts: CustomBlockScriptParts,
) {
  const items = formConf.items as unknown[] | undefined;
  forEachFormItem(items, (item) => {
    if (item.id === blockItemId && item.type === 'custom-block') {
      const props = (item.props as Record<string, unknown> | undefined) || {};
      props.templateHtml = parts.templateHtml;
      props.styleCss = parts.styleCss;
      props.mountedScript = parts.mountedScript;
      props.updatedScript = parts.updatedScript;
      props.unmountedScript = parts.unmountedScript;
      item.props = props;
      return true;
    }
  });
}

export function publishFormDesignPreview(
  sessionId: string,
  payload: FormDesignPreviewPayload,
) {
  localStorage.setItem(
    getFormDesignPreviewStorageKey(sessionId),
    JSON.stringify(payload),
  );

  try {
    const channel = new BroadcastChannel(
      `${FORM_DESIGN_PREVIEW_CHANNEL}:${sessionId}`,
    );
    channel.postMessage(payload);
    channel.close();
  } catch {
    // BroadcastChannel unavailable — preview page reads localStorage on load
  }
}

export function readFormDesignPreviewPayload(
  sessionId: string,
): FormDesignPreviewPayload | null {
  const raw = localStorage.getItem(getFormDesignPreviewStorageKey(sessionId));
  if (!raw) {
    return null;
  }
  try {
    return JSON.parse(raw) as FormDesignPreviewPayload;
  } catch {
    return null;
  }
}

export function clearFormDesignPreviewPayload(sessionId: string) {
  localStorage.removeItem(getFormDesignPreviewStorageKey(sessionId));
}

export function subscribeFormDesignPreview(
  sessionId: string,
  listener: (payload: FormDesignPreviewPayload) => void,
) {
  const channel = new BroadcastChannel(
    `${FORM_DESIGN_PREVIEW_CHANNEL}:${sessionId}`,
  );
  channel.onmessage = (event: MessageEvent<FormDesignPreviewPayload>) => {
    if (event.data?.formConf) {
      listener(event.data);
    }
  };
  return () => channel.close();
}
