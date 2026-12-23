import type { RouteRecordRaw } from 'vue-router';

const routes: RouteRecordRaw[] = [
  {
    meta: {
      hideInMenu: true,
      title: 'application.noHome.title',
    },
    name: 'SubAppNoHome',
    path: '/app/:appCode/no-home',
    component: () =>
      import('#/views/_core/application/no-home-configured.vue'),
  },
  {
    meta: {
      hideInMenu: true,
      title: 'application.noHome.title',
    },
    name: 'SubAppDevNoHome',
    path: '/app-dev/:appCode/no-home',
    component: () =>
      import('#/views/_core/application/no-home-configured.vue'),
  },
];

export default routes;
