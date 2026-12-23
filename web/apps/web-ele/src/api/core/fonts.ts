import { requestClient } from '#/api/request';

export interface FontOption {
  label: string;
  value: string;
}

function normalizeFontOptions(raw: unknown): FontOption[] {
  let list: { label?: string; value?: string }[] = [];
  if (Array.isArray(raw)) {
    list = raw;
  } else if (
    raw &&
    typeof raw === 'object' &&
    Array.isArray((raw as { data?: unknown }).data)
  ) {
    list = (raw as { data: { label?: string; value?: string }[] }).data;
  }
  return list
    .filter((item) => item && typeof item.label === 'string')
    .map((item) => ({
      label: item.label as string,
      value: typeof item.value === 'string' ? item.value.trim() : '',
    }));
}

/**
 * 获取服务器支持的字体列表（始终返回规范化后的数组）
 */
export async function getAvailableFontsApi(config?: {
  skipErrorMessage?: boolean;
}): Promise<FontOption[]> {
  const fonts = await requestClient.get<unknown>('/api/core/fonts', config);
  return normalizeFontOptions(fonts);
}

/** 拉取可用字体；失败时静默返回空数组 */
export async function listAvailableFonts(): Promise<FontOption[]> {
  try {
    return await getAvailableFontsApi({ skipErrorMessage: true });
  } catch {
    return [];
  }
}
