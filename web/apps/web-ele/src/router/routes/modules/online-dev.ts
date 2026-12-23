import type { RouteRecordRaw } from 'vue-router';

const routes: RouteRecordRaw[] = [
  // 表单设计器 - 主应用
  {
    meta: {
      hideInMenu: true,
      title: '表单设计器',
      noBasicLayout: true,
    },
    name: 'FormDesignEditor',
    path: '/online-dev/form-manager/editor/:id',
    component: () =>
      import('#/views/online-dev/form-manager/editor/index.vue'),
  },
  // 表单设计器 - 子应用
  {
    meta: {
      hideInMenu: true,
      title: '表单设计器',
      noBasicLayout: true,
    },
    name: 'SubAppFormDesignEditor',
    path: '/app/:appCode/online-dev/form-manager/editor/:id',
    component: () =>
      import('#/views/online-dev/form-manager/editor/index.vue'),
  },
  // 表单设计器 - 子应用开发模式
  {
    meta: {
      hideInMenu: true,
      title: '表单设计器',
      noBasicLayout: true,
    },
    name: 'SubAppDevFormDesignEditor',
    path: '/app-dev/:appCode/online-dev/form-manager/editor/:id',
    component: () =>
      import('#/views/online-dev/form-manager/editor/index.vue'),
  },
  // 页面设计器 - 主应用
  {
    meta: {
      hideInMenu: true,
      title: '页面设计器',
      noBasicLayout: true,
    },
    name: 'PageDesignEditor',
    path: '/online-dev/page-manager/editor/:id',
    component: () =>
      import('#/views/online-dev/page-manager/editor/index.vue'),
  },
  // 页面设计器 - 子应用
  {
    meta: {
      hideInMenu: true,
      title: '页面设计器',
      noBasicLayout: true,
    },
    name: 'SubAppPageDesignEditor',
    path: '/app/:appCode/online-dev/page-manager/editor/:id',
    component: () =>
      import('#/views/online-dev/page-manager/editor/index.vue'),
  },
  // 页面设计器 - 子应用开发模式
  {
    meta: {
      hideInMenu: true,
      title: '页面设计器',
      noBasicLayout: true,
    },
    name: 'SubAppDevPageDesignEditor',
    path: '/app-dev/:appCode/online-dev/page-manager/editor/:id',
    component: () =>
      import('#/views/online-dev/page-manager/editor/index.vue'),
  },
  {
    meta: {
      hideInMenu: true,
      title: '自定义页面设计器',
      noBasicLayout: true,
    },
    name: 'CustomPageDesignEditor',
    path: '/online-dev/page-manager/custom-editor/:id',
    component: () =>
      import('#/views/online-dev/page-manager/custom-editor/index.vue'),
  },
  {
    meta: {
      hideInMenu: true,
      title: '自定义页面设计器',
      noBasicLayout: true,
    },
    name: 'SubAppCustomPageDesignEditor',
    path: '/app/:appCode/online-dev/page-manager/custom-editor/:id',
    component: () =>
      import('#/views/online-dev/page-manager/custom-editor/index.vue'),
  },
  {
    meta: {
      hideInMenu: true,
      title: '自定义页面设计器',
      noBasicLayout: true,
    },
    name: 'SubAppDevCustomPageDesignEditor',
    path: '/app-dev/:appCode/online-dev/page-manager/custom-editor/:id',
    component: () =>
      import('#/views/online-dev/page-manager/custom-editor/index.vue'),
  },
  {
    meta: {
      hideInMenu: true,
      title: '自定义页面预览',
      noBasicLayout: true,
    },
    name: 'CustomPagePreview',
    path: '/online-dev/page-manager/custom-preview',
    component: () =>
      import('#/views/online-dev/page-manager/custom-preview/index.vue'),
  },
  {
    meta: {
      hideInMenu: true,
      title: '自定义页面预览',
      noBasicLayout: true,
    },
    name: 'SubAppCustomPagePreview',
    path: '/app/:appCode/online-dev/page-manager/custom-preview',
    component: () =>
      import('#/views/online-dev/page-manager/custom-preview/index.vue'),
  },
  {
    meta: {
      hideInMenu: true,
      title: '自定义页面预览',
      noBasicLayout: true,
    },
    name: 'SubAppDevCustomPagePreview',
    path: '/app-dev/:appCode/online-dev/page-manager/custom-preview',
    component: () =>
      import('#/views/online-dev/page-manager/custom-preview/index.vue'),
  },
];

export default routes;
