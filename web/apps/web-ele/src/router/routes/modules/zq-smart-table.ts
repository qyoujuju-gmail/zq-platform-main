import type { RouteRecordRaw } from 'vue-router';

const routes: RouteRecordRaw[] = [
  {
    meta: {
      hideInMenu: true,
      title: '数据表',
      noBasicLayout: true,
    },
    name: 'ZqSmartTableRoot',
    path: '/zq-smart-table',
    component: () => import('#/views/zq-smart-table/index.vue'),
  },
  {
    meta: {
      hideInMenu: true,
      title: '数据表',
      noBasicLayout: true,
    },
    name: 'ZqSmartTablePage',
    path: '/zq-smart-table/:tableId',
    component: () => import('#/views/zq-smart-table/index.vue'),
  },
  {
    meta: {
      hideInMenu: true,
      title: '仪表盘',
      noBasicLayout: true,
    },
    name: 'ZqSmartTableDashboard',
    path: '/zq-smart-table/dashboard',
    component: () => import('#/views/zq-smart-table/dashboard.vue'),
  },
];

export default routes;
