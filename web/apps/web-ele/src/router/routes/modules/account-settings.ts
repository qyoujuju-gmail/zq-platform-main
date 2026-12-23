import type { RouteRecordRaw } from 'vue-router';

import { ACCOUNT_SETTING_BASE_PATH } from '#/views/_core/account-settings/account-settings-nav';

const routes: RouteRecordRaw[] = [
  {
    meta: {
      hideInBreadcrumb: true,
      hideInMenu: true,
      hideInTab: true,
    },
    path: `${ACCOUNT_SETTING_BASE_PATH}/:section`,
    redirect: (to) => ({
      path: ACCOUNT_SETTING_BASE_PATH,
      query: {
        section: String(to.params.section || ''),
        pageKey: ACCOUNT_SETTING_BASE_PATH,
      },
    }),
  },
];

export default routes;
