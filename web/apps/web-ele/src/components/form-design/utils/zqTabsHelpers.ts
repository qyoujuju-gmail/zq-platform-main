import type { Component } from 'vue';

import { h, markRaw } from 'vue';

import { IconifyIcon } from '@vben/icons';

import type { ZqTabItem } from '@zq/ui';

const iconComponentCache = new Map<string, Component>();

/** 统一 tab key（与 ZqTabs items[].key 一致） */
export function normalizeZqTabKey(name: string | number | undefined | null): string {
  if (name === undefined || name === null || name === '') return '';
  return String(name);
}

/** 判断页签是否为当前激活项 */
export function isZqTabActive(
  activeKey: string | number | undefined | null,
  tabName: string | number | undefined | null,
): boolean {
  return normalizeZqTabKey(activeKey) === normalizeZqTabKey(tabName);
}

/** 将 lucide 图标字符串解析为 ZqTabs 可用的 Vue 组件 */
export function resolveZqTabIconComponent(icon?: string): Component | undefined {
  if (!icon) return undefined;
  const cached = iconComponentCache.get(icon);
  if (cached) return cached;
  const component = markRaw({
    name: `ZqTabIcon_${icon.replace(/[^a-zA-Z0-9]/g, '_')}`,
    render() {
      return h(IconifyIcon, { icon, class: 'size-4' });
    },
  });
  iconComponentCache.set(icon, component);
  return component;
}

/** 补齐 zq-tabs 页签项默认值 */
export function ensureZqTabItem(tab: {
  children?: unknown[];
  icon?: string;
  label?: string;
  name?: string | number;
}) {
  if (!Array.isArray(tab.children)) {
    tab.children = [];
  }
  if (tab.icon === undefined) {
    tab.icon = '';
  }
}

/** 补齐 zq-tabs 容器 props 默认值 */
export function ensureZqTabsProps(props: Record<string, any> | undefined) {
  const next = props ?? {};
  if (next.vertical === undefined) next.vertical = false;
  if (next.width === undefined || next.width === '') next.width = 'fit-content';
  if (next.itemWidth === undefined || next.itemWidth === '') {
    next.itemWidth = undefined;
  }
  return next;
}

/** 构建 Web ZqTabs items（form_config 中的 tab 项 → ZqTabItem） */
export function buildZqTabItems(
  items: Array<{ icon?: string; label?: string; name: string | number }> = [],
): ZqTabItem[] {
  return items.map((tab) => ({
    key: normalizeZqTabKey(tab.name),
    label: tab.label || normalizeZqTabKey(tab.name),
    icon: resolveZqTabIconComponent(tab.icon),
  }));
}

/** 移动端 zq-icon 名称（去掉 lucide: 前缀） */
export function toMobileTabIconName(icon?: string): string {
  if (!icon) return '';
  return icon.replace(/^lucide:/, '').trim();
}

/** 构建移动端 zq-tabs 的 tabs 数据 */
export function buildMobileZqTabItems(
  items: Array<{ icon?: string; label?: string; name?: string | number; title?: string }> = [],
) {
  return items.map((tab, index) => {
    const entry: Record<string, any> = {
      name: index,
      title: tab.title || tab.label || `Tab ${index + 1}`,
    };
    const iconName = toMobileTabIconName(tab.icon);
    if (iconName) entry.icon = iconName;
    return entry;
  });
}
