export const ACCOUNT_SETTING_BASE_PATH = '/user-center/account-setting';

export const ACCOUNT_SETTING_SECTIONS = [
  'profile',
  'password',
  'device',
  'api-token',
] as const;

export type AccountSettingSectionSlug =
  (typeof ACCOUNT_SETTING_SECTIONS)[number];

export type AccountSettingMenuId =
  | 'apiToken'
  | 'device'
  | 'password'
  | 'profile';

export const DEFAULT_ACCOUNT_SETTING_SECTION: AccountSettingSectionSlug =
  'profile';

const SECTION_SET = new Set<string>(ACCOUNT_SETTING_SECTIONS);

const SLUG_TO_MENU_ID: Record<AccountSettingSectionSlug, AccountSettingMenuId> =
  {
    profile: 'profile',
    password: 'password',
    device: 'device',
    'api-token': 'apiToken',
  };

const MENU_ID_TO_SLUG: Record<AccountSettingMenuId, AccountSettingSectionSlug> =
  {
    profile: 'profile',
    password: 'password',
    device: 'device',
    apiToken: 'api-token',
  };

export function isValidAccountSettingSection(
  section: string,
): section is AccountSettingSectionSlug {
  return SECTION_SET.has(section);
}

export function menuIdToSectionSlug(menuId: string): AccountSettingSectionSlug {
  if (menuId in MENU_ID_TO_SLUG) {
    return MENU_ID_TO_SLUG[menuId as AccountSettingMenuId];
  }
  return DEFAULT_ACCOUNT_SETTING_SECTION;
}

export function sectionSlugToMenuId(section: string): AccountSettingMenuId {
  if (isValidAccountSettingSection(section)) {
    return SLUG_TO_MENU_ID[section];
  }
  return SLUG_TO_MENU_ID[DEFAULT_ACCOUNT_SETTING_SECTION];
}

export function buildAccountSettingPath(section: string) {
  const slug = isValidAccountSettingSection(section)
    ? section
    : menuIdToSectionSlug(section);
  return `${ACCOUNT_SETTING_BASE_PATH}/${slug}`;
}

export function getCurrentSectionFromUrl(): null | string {
  const match = window.location.pathname.match(
    /\/user-center\/account-setting\/([^/]+)\/?$/,
  );
  if (match?.[1]) {
    return decodeURIComponent(match[1]);
  }
  return new URLSearchParams(window.location.search).get('section');
}

/** 更新地址栏路径，不触发 Vue Router 导航 */
export function updateAccountSettingUrl(menuId: string) {
  const url = new URL(window.location.href);
  url.pathname = buildAccountSettingPath(menuId);
  url.searchParams.delete('section');
  url.searchParams.delete('pageKey');
  if (window.location.href !== url.href) {
    window.history.replaceState(history.state, '', url.href);
  }
}

export function resolveAccountSettingMenuId(
  section: string | undefined | null,
): AccountSettingMenuId {
  if (section) {
    return sectionSlugToMenuId(section);
  }
  return SLUG_TO_MENU_ID[DEFAULT_ACCOUNT_SETTING_SECTION];
}
