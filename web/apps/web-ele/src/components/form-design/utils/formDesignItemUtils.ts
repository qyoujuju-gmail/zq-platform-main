import type { FormItemSchema } from '../store/formDesignStore';

/** ElSwitch 默认轨道宽度（px），与物料/属性面板默认一致 */
const SWITCH_DEFAULT_TRACK_WIDTH = 40;

/**
 * 规范化开关轨道宽度：ElSwitch.width 仅为 number(px)。
 * 历史配置可能残留 CSS 布局值（如 "100%"），会把开关拉成整行。
 */
export function normalizeSwitchTrackWidth(
  width: unknown,
  fallback = SWITCH_DEFAULT_TRACK_WIDTH,
): number {
  if (typeof width === 'number' && Number.isFinite(width) && width > 0) {
    return width;
  }
  if (typeof width === 'string') {
    const trimmed = width.trim();
    // 百分比等布局值一律回退默认
    if (!trimmed || trimmed.includes('%')) {
      return fallback;
    }
    const n = Number.parseFloat(trimmed);
    if (Number.isFinite(n) && n > 0) {
      return n;
    }
  }
  return fallback;
}

/**
 * 表单设计 schema.props.width/height 多为 CSS 布局值（如 "100%"），
 * 与部分组件自身的像素尺寸 props（ImageSelector.width: number）同名冲突。
 * 绑定到组件时需剔除非数值的布局宽高，布局仍通过 :style 生效。
 */
export function getComponentBindProps(
  type: string | undefined,
  props: Record<string, any> | undefined | null,
): Record<string, any> {
  const bindProps = { ...(props || {}) };
  if (type === 'image-selector') {
    if (typeof bindProps.width === 'string') {
      delete bindProps.width;
    }
    if (typeof bindProps.height === 'string') {
      delete bindProps.height;
    }
  }
  // 布局 width（如 "100%"）不是编辑器自身 props
  if (
    (type === 'code-editor' || type === 'json-visual-editor' || type === 'zq-mark') &&
    typeof bindProps.width === 'string'
  ) {
    delete bindProps.width;
  }
  // ElSwitch.width 是轨道像素宽；禁止把 "100%" 等布局值传给组件
  if (type === 'switch') {
    bindProps.width = normalizeSwitchTrackWidth(bindProps.width);
  }
  return bindProps;
}

/** 递归查找并删除表单项 */
export function deleteItemFromList(
  items: FormItemSchema[],
  id: string,
): boolean {
  const index = items.findIndex((item) => item.id === id);
  if (index !== -1) {
    items.splice(index, 1);
    return true;
  }

  for (const item of items) {
    if (item.columns) {
      for (const col of item.columns) {
        if (deleteItemFromList(col.children, id)) {
          return true;
        }
      }
    }
    if (item.items) {
      for (const subItem of item.items) {
        if (subItem.children && deleteItemFromList(subItem.children, id)) {
          return true;
        }
      }
    }
    if (item.children && deleteItemFromList(item.children, id)) {
      return true;
    }
  }
  return false;
}
