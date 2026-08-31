import { useAppContextStore } from '#/store/app-context';

/**
 * 从应用上下文读取表单列表过滤用的 applicationId。
 * 子应用返回当前应用 ID；主应用返回 undefined。
 */
export function resolveFormListApplicationId(): string | undefined {
  return useAppContextStore().currentApp?.id;
}

/**
 * 解析表单列表 API 的 applicationId：显式传入优先，否则回退到应用上下文。
 */
export function resolveFormListApplicationIdParam(
  applicationId?: string,
): string | undefined {
  if (applicationId !== undefined) {
    return applicationId || undefined;
  }
  return resolveFormListApplicationId();
}
