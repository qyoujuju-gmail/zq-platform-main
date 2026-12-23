import type { RouteRecordRaw } from 'vue-router';

const routes: RouteRecordRaw[] = [
  // 数据源编辑器 - 主应用
  {
    meta: {
      hideInMenu: true,
      title: '数据源编辑器',
      noBasicLayout: true,
    },
    name: 'DataSourceEditor',
    path: '/_core/data-source/editor/:id',
    component: () => import('#/views/_core/data-source/editor/index.vue'),
  },
  // 数据源编辑器 - 子应用
  {
    meta: {
      hideInMenu: true,
      title: '数据源编辑器',
      noBasicLayout: true,
    },
    name: 'SubAppDataSourceEditor',
    path: '/app/:appCode/_core/data-source/editor/:id',
    component: () => import('#/views/_core/data-source/editor/index.vue'),
  },
  // 数据源编辑器 - 子应用开发模式
  {
    meta: {
      hideInMenu: true,
      title: '数据源编辑器',
      noBasicLayout: true,
    },
    name: 'SubAppDevDataSourceEditor',
    path: '/app-dev/:appCode/_core/data-source/editor/:id',
    component: () => import('#/views/_core/data-source/editor/index.vue'),
  },
];

export default routes;
