import type { Router } from 'vue-router';

import { LOGIN_PATH } from '@vben/constants';
import { preferences } from '@vben/preferences';
import { useAccessStore, useTabbarStore, useUserStore } from '@vben/stores';
import { startProgress, stopProgress } from '@vben/utils';

import { getPreferencesConfigApi } from '#/api/core/ui-config';
import { accessRoutes, coreRouteNames } from '#/router/routes';
import {
  getAccessAppKey,
  getSubAppNoHomePath,
  isSubAppRootPath,
  parseSubAppPathContext,
  resolveSubAppHomePath,
} from '#/router/sub-app-home';
import { useAuthStore } from '#/store';
import { useAppContextStore } from '#/store/app-context';
import { syncPreferencesForAppContext } from '#/utils/app-preferences';

import { generateAccess } from './access';

/** 当前动态路由对应的应用上下文（main / {code} / {code}-dev） */
let accessGeneratedFor: null | string = null;

/**
 * 当前已应用的偏好上下文。冷启动时与 URL 对齐，避免首次鉴权重复拉配置。
 */
let preferencesAppliedFor: null | string = getAccessAppKey(
  typeof window === 'undefined' ? '/' : window.location.pathname,
);

async function ensureSubAppContext(path: string) {
  const context = parseSubAppPathContext(path);
  if (!context) {
    return null;
  }

  const appContextStore = useAppContextStore();
  if (
    appContextStore.appCode !== context.appCode ||
    appContextStore.isDevMode !== context.isDevMode
  ) {
    await appContextStore.setAppCode(context.appCode, context.isDevMode);
  } else if (!appContextStore.currentApp?.id) {
    await appContextStore.loadCurrentApp();
  }

  return context;
}

async function syncAppContextForPath(path: string) {
  const context = parseSubAppPathContext(path);
  const appContextStore = useAppContextStore();
  if (!context) {
    if (appContextStore.appCode) {
      appContextStore.clear();
    }
    return;
  }
  await ensureSubAppContext(path);
}

/**
 * SPA 切换主/子应用时同步 UI 偏好（主题、品牌、首页等），无需整页刷新。
 */
async function syncPreferencesForPath(path: string, accessKey: string) {
  if (preferencesAppliedFor === accessKey) {
    return;
  }

  const context = parseSubAppPathContext(path);
  const appContextStore = useAppContextStore();

  await syncPreferencesForAppContext({
    appCode: context?.appCode ?? null,
    applicationId: context ? appContextStore.currentApp?.id : undefined,
    isDevMode: context?.isDevMode ?? false,
  });
  preferencesAppliedFor = accessKey;
}

async function resolveSubAppRootRedirect(toPath: string) {
  const context = await ensureSubAppContext(toPath);
  if (!context || !isSubAppRootPath(toPath)) {
    return null;
  }

  // 开发模式只挂载系统菜单，不含应用菜单；home_path 指向的应用内页面在 /app-dev 下
  // 没有对应路由，直接跳会得到前端 fallback「未找到页面」。因此 dev 根路径固定落 no-home，
  // 由「前往开发设置」按钮进入表单管理。
  if (context.isDevMode) {
    return {
      path: getSubAppNoHomePath(context.rootPath),
      replace: true as const,
    };
  }

  const appContextStore = useAppContextStore();
  const applicationId = appContextStore.currentApp?.id;

  let config = null;
  if (applicationId) {
    try {
      config = await getPreferencesConfigApi(applicationId);
    } catch (error) {
      console.error('Failed to load sub-app home path:', error);
    }
  }

  const subAppTargetPath = resolveSubAppHomePath(context.rootPath, {
    appHomePath: appContextStore.currentApp?.home_path,
    config,
    runtimeHomePath: preferences.app.defaultHomePath,
  });

  return {
    path: subAppTargetPath ?? getSubAppNoHomePath(context.rootPath),
    replace: true as const,
  };
}

/**
 * 通用守卫配置
 * @param router
 */
function setupCommonGuard(router: Router) {
  // 记录已经加载的页面
  const loadedPaths = new Set<string>();

  // 记录当前应用编码，用于检测应用切换
  let currentAppCode: null | string = null;

  // 为每个应用存储 tab 历史
  const tabHistoryByApp = new Map<string, any>();

  router.beforeEach((to) => {
    // 检测应用切换（支持 /app/ 和 /app-dev/ 两种模式）
    const devMatch = to.path.match(/^\/app-dev\/([^/]+)/);
    const appMatch = to.path.match(/^\/app\/([^/]+)/);
    const newAppCode =
      (devMatch && devMatch[1]) || (appMatch && appMatch[1]) || null;
    const isDevMode = !!(devMatch && devMatch[1]);
    const appKey = newAppCode
      ? (isDevMode
        ? `${newAppCode}-dev`
        : newAppCode)
      : 'main';

    // 如果应用切换了，保存当前应用的 tab 历史，加载新应用的 tab 历史
    if (newAppCode !== currentAppCode) {
      const tabbarStore = useTabbarStore();

      // 保存当前应用的 tab 历史到内存
      const currentAppKey = currentAppCode || 'main';
      tabHistoryByApp.set(currentAppKey, {
        tabs: [...tabbarStore.tabs],
        cachedTabs: new Set(tabbarStore.cachedTabs),
      });

      // 从 sessionStorage 加载新应用的 tab 历史
      const storageKey = `vben-admin-tabs-${appKey}`;
      const savedHistory = sessionStorage.getItem(storageKey);

      if (savedHistory) {
        try {
          const parsed = JSON.parse(savedHistory);
          tabbarStore.tabs = parsed.tabs || [];
          tabbarStore.cachedTabs = new Set(parsed.cachedTabs || []);
        } catch (error) {
          console.error('Failed to parse tab history:', error);
          tabbarStore.tabs = [];
          tabbarStore.cachedTabs = new Set();
        }
      } else {
        // 如果没有保存的历史，清空
        tabbarStore.tabs = [];
        tabbarStore.cachedTabs = new Set();
      }

      currentAppCode = newAppCode;
    }

    to.meta.loaded = loadedPaths.has(to.path);

    // 页面加载进度条
    if (!to.meta.loaded && preferences.transition.progress) {
      startProgress();
    }
    return true;
  });

  router.afterEach((to) => {
    // 记录页面是否加载,如果已经加载，后续的页面切换动画等效果不在重复执行
    loadedPaths.add(to.path);

    // 保存当前应用的 tab 历史到 sessionStorage（支持 /app/ 和 /app-dev/ 两种模式）
    const devMatch = to.path.match(/^\/app-dev\/([^/]+)/);
    const appMatch = to.path.match(/^\/app\/([^/]+)/);
    const appCode =
      (devMatch && devMatch[1]) || (appMatch && appMatch[1]) || null;
    const isDevMode = !!(devMatch && devMatch[1]);
    const appKey = appCode ? (isDevMode ? `${appCode}-dev` : appCode) : 'main';
    const storageKey = `vben-admin-tabs-${appKey}`;

    const tabbarStore = useTabbarStore();
    const tabHistory = {
      tabs: tabbarStore.tabs,
      cachedTabs: [...tabbarStore.cachedTabs],
    };
    sessionStorage.setItem(storageKey, JSON.stringify(tabHistory));

    // 关闭页面加载进度条
    if (preferences.transition.progress) {
      stopProgress();
    }
  });
}

/**
 * 权限访问守卫配置
 * @param router
 */
function setupAccessGuard(router: Router) {
  router.beforeEach(async (to, from) => {
    const accessStore = useAccessStore();
    const userStore = useUserStore();
    const authStore = useAuthStore();

    // 基本路由，这些路由不需要进入权限拦截
    if (coreRouteNames.includes(to.name as string)) {
      if (to.path === LOGIN_PATH && accessStore.accessToken) {
        return decodeURIComponent(
          (to.query?.redirect as string) ||
            userStore.userInfo?.homePath ||
            preferences.app.defaultHomePath,
        );
      }
      return true;
    }

    // accessToken 检查
    if (!accessStore.accessToken) {
      accessGeneratedFor = null;
      // 明确声明忽略权限访问权限，则可以访问
      if (to.meta.ignoreAccess) {
        return true;
      }

      // 没有访问权限，跳转登录页面
      if (to.fullPath !== LOGIN_PATH) {
        return {
          path: LOGIN_PATH,
          // 如不需要，直接删除 query
          query:
            to.fullPath === preferences.app.defaultHomePath
              ? {}
              : { redirect: encodeURIComponent(to.fullPath) },
          // 携带当前跳转的页面，登录后重新跳转该页面
          replace: true,
        };
      }
      return to;
    }

    // 登录回跳可能落在主应用首页，但 redirect 指向子应用
    const redirectParam = from.query.redirect as string | undefined;
    const contextPath = redirectParam
      ? decodeURIComponent(redirectParam)
      : to.path;
    const targetAccessKey = getAccessAppKey(contextPath);
    const accessContextSwitched =
      accessStore.isAccessChecked &&
      accessGeneratedFor !== null &&
      accessGeneratedFor !== targetAccessKey;

    if (accessStore.isAccessChecked && !accessContextSwitched) {
      const subAppRedirect = await resolveSubAppRootRedirect(to.path);
      if (subAppRedirect) {
        return subAppRedirect;
      }
      return true;
    }

    await syncAppContextForPath(contextPath);
    await syncPreferencesForPath(contextPath, targetAccessKey);

    // 生成路由表
    // 当前登录用户拥有的角色标识列表
    const userInfo = userStore.userInfo || (await authStore.fetchUserInfo());
    const userRoles = userInfo.roles ?? [];

    // 生成菜单和路由
    const { accessibleMenus, accessibleRoutes } = await generateAccess({
      roles: userRoles,
      router,
      // 则会在菜单中显示，但是访问会被重定向到403
      routes: accessRoutes,
    });

    // 保存菜单信息和路由信息
    accessStore.setAccessMenus(accessibleMenus);
    accessStore.setAccessRoutes(accessibleRoutes);
    accessStore.setIsAccessChecked(true);
    accessGeneratedFor = targetAccessKey;

    const subAppRedirect = await resolveSubAppRootRedirect(to.path);
    if (subAppRedirect) {
      return subAppRedirect;
    }

    // 同页切换应用：用新路由表重新匹配目标 path（含原先落到 404 的字面量菜单）
    if (accessContextSwitched) {
      return {
        ...router.resolve(to.fullPath),
        replace: true,
      };
    }

    // 首次进入：兼容登录 redirect / 默认首页
    const redirectPath = (from.query.redirect ??
      (to.path === preferences.app.defaultHomePath
        ? userInfo.homePath || preferences.app.defaultHomePath
        : to.fullPath)) as string;

    return {
      ...router.resolve(decodeURIComponent(redirectPath)),
      replace: true,
    };
  });
}

/**
 * 项目守卫配置
 * @param router
 */
function createRouterGuard(router: Router) {
  /** 通用 */
  setupCommonGuard(router);
  /** 权限访问 */
  setupAccessGuard(router);
}

export { createRouterGuard };
