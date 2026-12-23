import type { CustomPageConfig, PageType } from './types';

export interface CustomPagePreviewPayload {
  pageType?: PageType | string;
  pageConfig: CustomPageConfig | Record<string, any>;
  pageCode?: string;
  pageName?: string;
}

export const CUSTOM_PAGE_PREVIEW_CHANNEL = 'custom-page-preview';

export const PAGE_PREVIEW_WINDOW_FEATURES =
  'width=1280,height=800,menubar=no,toolbar=no,location=no,status=no';

const STORAGE_PREFIX = 'custom-page-preview:';

export function getCustomPagePreviewStorageKey(sessionId: string) {
  return `${STORAGE_PREFIX}${sessionId}`;
}

export function buildPagePreviewUrl(
  getContextPath: (path: string) => string,
  sessionId: string,
) {
  if (typeof window === 'undefined') return '';
  return `${window.location.origin}${getContextPath('/online-dev/page-manager/custom-preview')}?sid=${sessionId}`;
}

export function openPagePreviewWindow(
  getContextPath: (path: string) => string,
  sessionId: string,
  existingWindow?: Window | null,
): Window | null {
  const url = buildPagePreviewUrl(getContextPath, sessionId);
  const windowName = `page-preview-${sessionId}`;

  if (existingWindow && !existingWindow.closed) {
    existingWindow.focus();
    return existingWindow;
  }

  return window.open(url, windowName, PAGE_PREVIEW_WINDOW_FEATURES);
}

export function publishCustomPagePreview(
  sessionId: string,
  payload: CustomPagePreviewPayload,
) {
  if (typeof window === 'undefined') return;
  const key = getCustomPagePreviewStorageKey(sessionId);
  window.localStorage.setItem(key, JSON.stringify(payload));
  try {
    const channel = new BroadcastChannel(
      `${CUSTOM_PAGE_PREVIEW_CHANNEL}:${sessionId}`,
    );
    channel.postMessage(payload);
    channel.close();
  } catch {
    // BroadcastChannel unavailable — preview reads localStorage via storage event
  }
}

export function readCustomPagePreviewPayload(
  sessionId: string,
): CustomPagePreviewPayload | null {
  if (typeof window === 'undefined' || !sessionId) return null;
  const raw = window.localStorage.getItem(getCustomPagePreviewStorageKey(sessionId));
  if (!raw) return null;
  try {
    return JSON.parse(raw) as CustomPagePreviewPayload;
  } catch {
    return null;
  }
}

export function clearCustomPagePreviewPayload(sessionId: string) {
  if (typeof window === 'undefined' || !sessionId) return;
  window.localStorage.removeItem(getCustomPagePreviewStorageKey(sessionId));
}

export function subscribeCustomPagePreview(
  sessionId: string,
  callback: (payload: CustomPagePreviewPayload) => void,
) {
  if (typeof window === 'undefined') return () => {};
  const channel = new BroadcastChannel(
    `${CUSTOM_PAGE_PREVIEW_CHANNEL}:${sessionId}`,
  );
  channel.onmessage = (event: MessageEvent<CustomPagePreviewPayload>) => {
    if (event.data?.pageConfig) {
      callback(event.data);
    }
  };
  return () => channel.close();
}
