import type { RouteRecordRaw } from 'vue-router';

import { LOGIN_PATH } from '@vben/constants';
import { preferences } from '@vben/preferences';

import { $t } from '#/locales';

const BasicLayout = () => import('#/layouts/basic.vue');
const AuthPageLayout = () => import('#/layouts/auth.vue');
/** 全局404页面 */
const fallbackNotFoundRoute: RouteRecordRaw = {
  component: () => import('#/views/_core/fallback/not-found.vue'),
  meta: {
    hideInBreadcrumb: true,
    hideInMenu: true,
    hideInTab: true,
    title: '404',
  },
  name: 'FallbackNotFound',
  path: '/:path(.*)*',
};

/** 基本路由，这些路由是必须存在的 */
const coreRoutes: RouteRecordRaw[] = [
  /**
   * 根路由
   * 使用基础布局，作为所有页面的父级容器，子级就不必配置BasicLayout。
   * 此路由必须存在，且不应修改
   */
  {
    component: BasicLayout,
    meta: {
      hideInBreadcrumb: true,
      title: 'Root',
    },
    name: 'Root',
    path: '/',
    redirect: preferences.app.defaultHomePath,
    children: [
      // 文件全局搜索（需 BasicLayout；与动态菜单 /tool/file 并存）
      {
        name: 'FileSearch',
        path: '/tool/file/search',
        component: () => import('#/views/_core/file-manager/search.vue'),
        meta: {
          hideInBreadcrumb: true,
          hideInMenu: true,
          title: $t('file-manager.globalSearch'),
        },
      },
    ],
  },
  {
    component: AuthPageLayout,
    meta: {
      hideInTab: true,
      title: 'Authentication',
    },
    name: 'Authentication',
    path: '/auth',
    redirect: LOGIN_PATH,
    children: [
      {
        name: 'Login',
        path: 'login',
        component: () => import('#/views/_core/authentication/login.vue'),
        meta: {
          title: $t('page.auth.login'),
        },
      },
      {
        name: 'CodeLogin',
        path: 'code-login',
        component: () => import('#/views/_core/authentication/code-login.vue'),
        meta: {
          title: $t('page.auth.codeLogin'),
        },
      },
      {
        name: 'QrCodeLogin',
        path: 'qrcode-login',
        component: () =>
          import('#/views/_core/authentication/qrcode-login.vue'),
        meta: {
          title: $t('page.auth.qrcodeLogin'),
        },
      },
      {
        name: 'ForgetPassword',
        path: 'forget-password',
        component: () =>
          import('#/views/_core/authentication/forget-password.vue'),
        meta: {
          title: $t('page.auth.forgetPassword'),
        },
      },
      {
        name: 'Register',
        path: 'register',
        component: () => import('#/views/_core/authentication/register.vue'),
        meta: {
          title: $t('page.auth.register'),
        },
      },
    ],
  },
  // OAuth 回调路由（独立路由，不在 auth 布局下，支持多个提供商）
  {
    name: 'OAuthCallback',
    path: '/oauth/:provider/callback',
    component: () => import('#/views/_core/authentication/oauth-callback.vue'),
    meta: {
      hideInBreadcrumb: true,
      hideInMenu: true,
      hideInTab: true,
      title: 'OAuth 登录回调',
    },
  },
  // 移动端合同签署页面（无需登录）
  {
    name: 'MobileSign',
    path: '/mobile-sign/:token',
    component: () =>
      import('#/views/online-dev/contract/mobile-sign/index.vue'),
    meta: {
      hideInBreadcrumb: true,
      hideInMenu: true,
      hideInTab: true,
      title: '合同签署',
    },
  },
  // 移动端表单签名页面（无需登录）
  {
    name: 'MobileSignature',
    path: '/mobile-signature/:token',
    component: () => import('#/views/_core/mobile-signature/index.vue'),
    meta: {
      hideInBreadcrumb: true,
      hideInMenu: true,
      hideInTab: true,
      title: '手写签名',
    },
  },
  // 表单公开分享填写（无需登录）
  {
    name: 'FormPublicShare',
    path: '/form-share/:token',
    component: () =>
      import('#/views/online-dev/form-render/form-public-share.vue'),
    meta: {
      hideInBreadcrumb: true,
      hideInMenu: true,
      hideInTab: true,
      title: '表单填写',
    },
  },
  // 文件分享链接（无需登录，可选提取码）
  {
    name: 'FileShare',
    path: '/file-share/:token',
    component: () => import('#/views/_core/file-share/index.vue'),
    meta: {
      hideInBreadcrumb: true,
      hideInMenu: true,
      hideInTab: true,
      title: '文件分享',
    },
  },
  // 表单设计预览 - 主应用
  {
    name: 'FormDesignPreview',
    path: '/form-design/preview',
    component: () => import('#/views/online-dev/form-design/preview.vue'),
    meta: {
      hideInBreadcrumb: true,
      hideInMenu: true,
      hideInTab: true,
      title: '表单预览',
    },
  },
  // 表单设计预览 - 子应用
  {
    name: 'SubAppFormDesignPreview',
    path: '/app/:appCode/form-design/preview',
    component: () => import('#/views/online-dev/form-design/preview.vue'),
    meta: {
      hideInBreadcrumb: true,
      hideInMenu: true,
      hideInTab: true,
      title: '表单预览',
    },
  },
  // 表单设计预览 - 子应用开发模式
  {
    name: 'SubAppDevFormDesignPreview',
    path: '/app-dev/:appCode/form-design/preview',
    component: () => import('#/views/online-dev/form-design/preview.vue'),
    meta: {
      hideInBreadcrumb: true,
      hideInMenu: true,
      hideInTab: true,
      title: '表单预览',
    },
  },
  // 文件预览
  {
    name: 'FilePreview',
    path: '/file-preview/:id',
    component: () => import('#/views/_core/file-preview/index.vue'),
    meta: {
      hideInBreadcrumb: true,
      hideInMenu: true,
      hideInTab: true,
      title: '文件预览',
    },
  },
  // 代码文件在线编辑
  {
    name: 'FileCodeEditor',
    path: '/file-code-editor/:id',
    component: () => import('#/views/_core/file-code-editor/index.vue'),
    meta: {
      hideInBreadcrumb: true,
      hideInMenu: true,
      hideInTab: true,
      title: '代码编辑',
    },
  },
  // Markdown（ZQ Mark）在线编辑
  {
    name: 'FileMarkdownEditor',
    path: '/file-markdown-editor/:id',
    component: () => import('#/views/_core/file-markdown-editor/index.vue'),
    meta: {
      hideInBreadcrumb: true,
      hideInMenu: true,
      hideInTab: true,
      title: 'Markdown 编辑',
    },
  },
  // 全文件工作区（左侧全文件树 + 右侧按类型预览/编辑）
  {
    name: 'FileWorkspacePreview',
    path: '/file-workspace/:id',
    component: () => import('#/views/_core/file-workspace-preview/index.vue'),
    meta: {
      hideInBreadcrumb: true,
      hideInMenu: true,
      hideInTab: true,
      title: '文件预览',
    },
  },
  {
    path: '/file-workspace-preview/:id',
    redirect: (to) => ({
      path: `/file-workspace/${String(to.params.id)}`,
      query: to.query,
      hash: to.hash,
    }),
  },
  // 音视频在线预览
  {
    name: 'FileMediaPreview',
    path: '/file-media-preview/:id',
    component: () => import('#/views/_core/file-media-preview/index.vue'),
    meta: {
      hideInBreadcrumb: true,
      hideInMenu: true,
      hideInTab: true,
      title: '媒体预览',
    },
  },
  // 表单页面 - 新增（主应用）
  {
    name: 'FormPageAdd',
    path: '/form-render/:code/add',
    component: () => import('#/views/online-dev/form-render/form-page.vue'),
    meta: {
      hideInBreadcrumb: true,
      hideInMenu: true,
      title: '新增表单',
    },
  },
  // 表单页面 - 编辑（主应用）
  {
    name: 'FormPageEdit',
    path: '/form-render/:code/edit/:id',
    component: () => import('#/views/online-dev/form-render/form-page.vue'),
    meta: {
      hideInBreadcrumb: true,
      hideInMenu: true,
      title: '编辑表单',
    },
  },
  // 表单页面 - 查看（主应用）
  {
    name: 'FormPageView',
    path: '/form-render/:code/view/:id',
    component: () => import('#/views/online-dev/form-render/form-page.vue'),
    meta: {
      hideInBreadcrumb: true,
      hideInMenu: true,
      title: '查看表单',
    },
  },
  // 表单页面 - 新增（子应用）
  {
    name: 'SubAppFormPageAdd',
    path: '/app/:appCode/form-render/:code/add',
    component: () => import('#/views/online-dev/form-render/form-page.vue'),
    meta: {
      hideInBreadcrumb: true,
      hideInMenu: true,
      title: '新增表单',
    },
  },
  // 表单页面 - 编辑（子应用）
  {
    name: 'SubAppFormPageEdit',
    path: '/app/:appCode/form-render/:code/edit/:id',
    component: () => import('#/views/online-dev/form-render/form-page.vue'),
    meta: {
      hideInBreadcrumb: true,
      hideInMenu: true,
      title: '编辑表单',
    },
  },
  // 表单页面 - 查看（子应用）
  {
    name: 'SubAppFormPageView',
    path: '/app/:appCode/form-render/:code/view/:id',
    component: () => import('#/views/online-dev/form-render/form-page.vue'),
    meta: {
      hideInBreadcrumb: true,
      hideInMenu: true,
      title: '查看表单',
    },
  },
  // 表单页面 - 新增（子应用开发模式）
  {
    name: 'SubAppDevFormPageAdd',
    path: '/app-dev/:appCode/form-render/:code/add',
    component: () => import('#/views/online-dev/form-render/form-page.vue'),
    meta: {
      hideInBreadcrumb: true,
      hideInMenu: true,
      title: '新增表单',
    },
  },
  // 表单页面 - 编辑（子应用开发模式）
  {
    name: 'SubAppDevFormPageEdit',
    path: '/app-dev/:appCode/form-render/:code/edit/:id',
    component: () => import('#/views/online-dev/form-render/form-page.vue'),
    meta: {
      hideInBreadcrumb: true,
      hideInMenu: true,
      title: '编辑表单',
    },
  },
  // 表单页面 - 查看（子应用开发模式）
  {
    name: 'SubAppDevFormPageView',
    path: '/app-dev/:appCode/form-render/:code/view/:id',
    component: () => import('#/views/online-dev/form-render/form-page.vue'),
    meta: {
      hideInBreadcrumb: true,
      hideInMenu: true,
      title: '查看表单',
    },
  },
];

export { coreRoutes, fallbackNotFoundRoute };
