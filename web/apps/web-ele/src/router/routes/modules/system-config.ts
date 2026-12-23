import type { RouteRecordRaw } from 'vue-router';

const SYSTEM_CONFIG_TAB_KEY = '/system-config';

const routes: RouteRecordRaw[] = [
  {
    meta: {
      hideInBreadcrumb: true,
      hideInMenu: true,
      hideInTab: true,
    },
    path: '/system-config/:group',
    redirect: (to) => ({
      path: SYSTEM_CONFIG_TAB_KEY,
      query: {
        group: String(to.params.group || ''),
        pageKey: SYSTEM_CONFIG_TAB_KEY,
      },
    }),
  },
];

export default routes;
