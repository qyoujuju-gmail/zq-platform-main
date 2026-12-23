import { describe, expect, it } from 'vitest';

import {
  getAccessAppKey,
  getSubAppNoHomePath,
  isSubAppRootPath,
  parseSubAppPathContext,
  resolveSubAppHomePath,
} from './sub-app-home';

describe('parseSubAppPathContext', () => {
  it('parses published sub-app path', () => {
    expect(parseSubAppPathContext('/app/crm/form-render/order')).toEqual({
      appCode: 'crm',
      isDevMode: false,
      rootPath: '/app/crm',
    });
  });

  it('parses dev sub-app path', () => {
    expect(parseSubAppPathContext('/app-dev/crm/online-dev/form-manager')).toEqual({
      appCode: 'crm',
      isDevMode: true,
      rootPath: '/app-dev/crm',
    });
  });
});

describe('isSubAppRootPath', () => {
  it('matches root with or without trailing slash', () => {
    expect(isSubAppRootPath('/app/crm')).toBe(true);
    expect(isSubAppRootPath('/app/crm/')).toBe(true);
    expect(isSubAppRootPath('/app/crm/dashboard')).toBe(false);
  });
});

describe('resolveSubAppHomePath', () => {
  const subAppRootPath = '/app/crm';

  it('returns configured sub-app home from UI preferences', () => {
    expect(
      resolveSubAppHomePath(subAppRootPath, {
        config: { app: { defaultHomePath: '/app/crm/form-render/order' } },
      }),
    ).toBe('/app/crm/form-render/order');
  });

  it('uses runtime preferences loaded during app init', () => {
    expect(
      resolveSubAppHomePath(subAppRootPath, {
        runtimeHomePath: '/app/crm/page-render/dashboard',
      }),
    ).toBe('/app/crm/page-render/dashboard');
  });

  it('prefixes relative home path from UI preferences', () => {
    expect(
      resolveSubAppHomePath(subAppRootPath, {
        config: { app: { defaultHomePath: '/form-render/order' } },
      }),
    ).toBe('/app/crm/form-render/order');
  });

  it('returns null for bare platform default home paths', () => {
    expect(
      resolveSubAppHomePath(subAppRootPath, {
        config: { app: { defaultHomePath: '/page-render/main_home' } },
      }),
    ).toBeNull();
    expect(
      resolveSubAppHomePath(subAppRootPath, {
        config: { app: { defaultHomePath: '/analytics' } },
      }),
    ).toBeNull();
  });

  it('treats sub-app scoped analytics page as configured', () => {
    expect(
      resolveSubAppHomePath(subAppRootPath, {
        config: { app: { defaultHomePath: '/app/crm/analytics' } },
      }),
    ).toBe('/app/crm/analytics');
  });

  it('prefers application.home_path when configured', () => {
    expect(
      resolveSubAppHomePath(subAppRootPath, {
        appHomePath: '/form-render/custom',
        config: { app: { defaultHomePath: '/page-render/main_home' } },
      }),
    ).toBe('/app/crm/form-render/custom');
  });

  it('returns null when home path belongs to another sub-app', () => {
    expect(
      resolveSubAppHomePath(subAppRootPath, {
        config: { app: { defaultHomePath: '/app/other/form-render/order' } },
      }),
    ).toBeNull();
  });
});

describe('getAccessAppKey', () => {
  it('uses main for platform paths', () => {
    expect(getAccessAppKey('/system/user')).toBe('main');
    expect(getAccessAppKey('/form-render/order')).toBe('main');
  });

  it('distinguishes published and dev sub-app', () => {
    expect(getAccessAppKey('/app/crm/form-render/order')).toBe('crm');
    expect(getAccessAppKey('/app-dev/crm/online-dev/form-manager')).toBe(
      'crm-dev',
    );
  });
});

describe('getSubAppNoHomePath', () => {
  it('builds no-home path under sub-app root', () => {
    expect(getSubAppNoHomePath('/app/crm')).toBe('/app/crm/no-home');
  });
});
