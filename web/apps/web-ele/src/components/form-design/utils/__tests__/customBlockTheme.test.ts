// @vitest-environment happy-dom
import { afterEach, describe, expect, it, vi } from 'vitest';

import {
  applyCustomBlockHostTheme,
  getAppColorScheme,
  isAppDarkTheme,
  subscribeAppThemeChange,
} from '../customBlockTheme';

describe('customBlockTheme', () => {
  afterEach(() => {
    document.documentElement.classList.remove('dark');
  });

  it('reads light/dark from html.dark', () => {
    expect(getAppColorScheme()).toBe('light');
    expect(isAppDarkTheme()).toBe(false);

    document.documentElement.classList.add('dark');
    expect(getAppColorScheme()).toBe('dark');
    expect(isAppDarkTheme()).toBe(true);
  });

  it('applies host theme attributes and classes', () => {
    const el = document.createElement('div');
    applyCustomBlockHostTheme(el, 'dark');
    expect(el.dataset.colorScheme).toBe('dark');
    expect(el.style.colorScheme).toBe('dark');
    expect(el.classList.contains('custom-block-host--dark')).toBe(true);
    expect(el.classList.contains('custom-block-host--light')).toBe(false);

    applyCustomBlockHostTheme(el, 'light');
    expect(el.dataset.colorScheme).toBe('light');
    expect(el.classList.contains('custom-block-host--light')).toBe(true);
    expect(el.classList.contains('custom-block-host--dark')).toBe(false);
  });

  it('notifies subscribers when html.dark toggles', async () => {
    const spy = vi.fn();
    const unsubscribe = subscribeAppThemeChange(spy);

    document.documentElement.classList.add('dark');
    await vi.waitFor(() => {
      expect(spy).toHaveBeenCalledWith('dark');
    });

    document.documentElement.classList.remove('dark');
    await vi.waitFor(() => {
      expect(spy).toHaveBeenCalledWith('light');
    });

    unsubscribe();
  });
});
