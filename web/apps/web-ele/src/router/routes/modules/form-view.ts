import type { RouteRecordRaw } from 'vue-router';

import { BasicLayout } from '#/layouts';

/**
 * 参数化视图宿主路由：保证切 Tab 到未单独发菜单的 view 时仍可达。
 * 已发布菜单的字面量 path（/form-render/{code}/v/{viewId}）优先匹配。
 */
const routes: RouteRecordRaw[] = [
  {
    component: BasicLayout,
    meta: {
      hideInBreadcrumb: true,
      hideInMenu: true,
      hideInTab: true,
      title: 'FormViewHost',
    },
    name: 'FormViewHostRoot',
    path: '/form-render',
    children: [
      {
        name: 'FormViewHost',
        path: ':code/v/:viewId',
        component: () =>
          import('#/views/online-dev/form-render/form-view-host.vue'),
        meta: {
          hideInBreadcrumb: true,
          hideInMenu: true,
          title: '表单视图',
        },
      },
    ],
  },
  {
    component: BasicLayout,
    meta: {
      hideInBreadcrumb: true,
      hideInMenu: true,
      hideInTab: true,
      title: 'SubAppFormViewHost',
    },
    name: 'SubAppFormViewHostRoot',
    path: '/app/:appCode/form-render',
    children: [
      {
        name: 'SubAppFormViewHost',
        path: ':code/v/:viewId',
        component: () =>
          import('#/views/online-dev/form-render/form-view-host.vue'),
        meta: {
          hideInBreadcrumb: true,
          hideInMenu: true,
          title: '表单视图',
        },
      },
    ],
  },
  {
    component: BasicLayout,
    meta: {
      hideInBreadcrumb: true,
      hideInMenu: true,
      hideInTab: true,
      title: 'SubAppDevFormViewHost',
    },
    name: 'SubAppDevFormViewHostRoot',
    path: '/app-dev/:appCode/form-render',
    children: [
      {
        name: 'SubAppDevFormViewHost',
        path: ':code/v/:viewId',
        component: () =>
          import('#/views/online-dev/form-render/form-view-host.vue'),
        meta: {
          hideInBreadcrumb: true,
          hideInMenu: true,
          title: '表单视图',
        },
      },
    ],
  },
];

export default routes;
