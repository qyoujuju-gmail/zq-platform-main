import { useUserStore } from '@vben/stores';

/**
 * 打印系统上下文：来自 useUserStore（core-user）。
 * - realName → 当前用户名（显示名）→ {{userRealName}}
 * - username → 用户账号 → {{username}}
 */
export function getPrintSystemContext(): Record<string, unknown> {
  const info = useUserStore().userInfo;
  const displayName = (info?.realName || info?.username || '').trim();
  const account = (info?.username || '').trim();
  const userId = info?.userId || '';
  return {
    userRealName: displayName,
    // 兼容旧模板 {{userName}}
    userName: displayName,
    realName: displayName,
    currentUserName: displayName,
    username: account,
    userAccount: account,
    currentUserId: userId,
    userId,
  };
}

/** 将系统上下文合并进绑定数据（业务 data 覆盖同名键） */
export function mergePrintBindData(
  data?: Record<string, unknown> | null,
): Record<string, unknown> {
  return {
    ...getPrintSystemContext(),
    ...(data || {}),
  };
}
