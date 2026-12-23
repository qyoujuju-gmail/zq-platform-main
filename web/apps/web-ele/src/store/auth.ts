import type { Recordable, UserInfo } from '@vben/types';

import { ref } from 'vue';
import { useRouter } from 'vue-router';

import { LOGIN_PATH } from '@vben/constants';
import { preferences } from '@vben/preferences';
import { resetAllStores, useAccessStore, useUserStore } from '@vben/stores';

import { ElNotification } from 'element-plus';
import { defineStore } from 'pinia';

import { getAccessCodesApi, getUserInfoApi, loginApi, logoutApi, smsLoginApi } from '#/api';
import { $t } from '#/locales';

export const useAuthStore = defineStore('auth', () => {
  const accessStore = useAccessStore();
  const userStore = useUserStore();
  const router = useRouter();

  const loginLoading = ref(false);

  async function handleLoginSuccess(
    accessToken: string,
    refreshToken: string | undefined,
    onSuccess?: () => Promise<void> | void,
  ) {
    let userInfo: null | UserInfo = null;

    accessStore.setAccessToken(accessToken);
    if (refreshToken) {
      accessStore.setRefreshToken(refreshToken);
    }

    const [fetchUserInfoResult, accessCodes] = await Promise.all([
      fetchUserInfo(),
      getAccessCodesApi(),
    ]);

    userInfo = fetchUserInfoResult;
    userStore.setUserInfo(userInfo);
    accessStore.setAccessCodes(accessCodes);

    if (accessStore.loginExpired) {
      accessStore.setLoginExpired(false);
    } else {
      onSuccess
        ? await onSuccess?.()
        : await router.push(
            userInfo.homePath || preferences.app.defaultHomePath,
          );
    }

    if (userInfo?.realName) {
      ElNotification({
        message: `${$t('authentication.loginSuccessDesc')}:${userInfo?.realName}`,
        title: $t('authentication.loginSuccess'),
        type: 'success',
      });
    }

    return userInfo;
  }

  /**
   * 异步处理登录操作
   * Asynchronously handle the login process
   * @param params 登录表单数据
   * @param onSuccess
   */
  async function authLogin(
    params: Recordable<any>,
    onSuccess?: () => Promise<void> | void,
  ) {
    try {
      loginLoading.value = true;
      const response = await loginApi(params);

      const accessToken = response.accessToken;
      const refreshToken = response.refreshToken;

      if (accessToken) {
        const userInfo = await handleLoginSuccess(
          accessToken,
          refreshToken,
          onSuccess,
        );
        return { userInfo };
      }
    } catch (error) {
      throw error;
    } finally {
      loginLoading.value = false;
    }

    return { userInfo: null };
  }

  /**
   * 短信验证码登录
   */
  async function authSmsLogin(
    params: Recordable<any>,
    onSuccess?: () => Promise<void> | void,
  ) {
    try {
      loginLoading.value = true;
      const response = await smsLoginApi({
        mobile: params.mobile,
        code: params.code,
      });

      const accessToken = response.accessToken;
      const refreshToken = response.refreshToken;

      if (accessToken) {
        const userInfo = await handleLoginSuccess(
          accessToken,
          refreshToken,
          onSuccess,
        );
        return { userInfo };
      }
    } catch (error) {
      throw error;
    } finally {
      loginLoading.value = false;
    }

    return { userInfo: null };
  }

  async function logout(redirect: boolean = true, callApi: boolean = true) {
    // 只有在 callApi 为 true 时才调用后端接口
    // 当被强制登出（401）时，不需要再调用后端接口
    if (callApi) {
      try {
        await logoutApi();
      } catch {
        // 不做任何处理
      }
    }

    // 必须通过 action 清除 token，同步清理 localStorage 共享存储。
    // resetAllStores 的 $reset 不会触发 setAccessToken，导致刷新后 token 被 bootstrap 恢复。
    accessStore.setAccessToken(null);
    accessStore.setRefreshToken(null);

    try {
      resetAllStores();
    } catch (error) {
      console.error('Reset stores failed:', error);
    }

    accessStore.setLoginExpired(false);

    // 回登录页带上当前路由地址
    await router.replace({
      path: LOGIN_PATH,
      query: redirect
        ? {
            redirect: encodeURIComponent(router.currentRoute.value.fullPath),
          }
        : {},
    });
  }

  async function fetchUserInfo() {
    let userInfo: null | UserInfo = null;
    const backendUser = await getUserInfoApi();
    userInfo = {
      ...backendUser,
      userId: (backendUser as any).id || backendUser.userId,
      realName: (backendUser as any).name || backendUser.realName || '',
      avatar: backendUser.avatar || '',
      roles: (backendUser as any).is_superuser ? ['super'] : ['user'],
    } as UserInfo;
    userStore.setUserInfo(userInfo);
    return userInfo;
  }

  function $reset() {
    loginLoading.value = false;
  }

  return {
    $reset,
    authLogin,
    authSmsLogin,
    fetchUserInfo,
    loginLoading,
    logout,
  };
});
