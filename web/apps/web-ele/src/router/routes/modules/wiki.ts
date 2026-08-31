import type { RouteRecordRaw } from 'vue-router';

const routes: RouteRecordRaw[] = [
  {
    meta: {
      hideInMenu: true,
      title: '文档库',
      noBasicLayout: true,
    },
    name: 'WikiHome',
    path: '/wiki',
    component: () => import('#/views/wiki/index.vue'),
  },
  {
    meta: {
      hideInMenu: true,
      title: '我的文档',
      noBasicLayout: true,
    },
    name: 'WikiMyDoc',
    path: '/wiki/doc/:tableId',
    component: () => import('#/views/wiki/index.vue'),
  },
  {
    meta: {
      hideInMenu: true,
      title: '文档库',
      noBasicLayout: true,
    },
    name: 'WikiSpace',
    path: '/wiki/:spaceId',
    component: () => import('#/views/zq-smart-table/index.vue'),
  },
  {
    meta: {
      hideInMenu: true,
      title: '文档库',
      noBasicLayout: true,
    },
    name: 'WikiDocument',
    path: '/wiki/:spaceId/:tableId',
    component: () => import('#/views/zq-smart-table/index.vue'),
  },
];

export default routes;
