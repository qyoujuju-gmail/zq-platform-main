import { getDefaultCustomBlockRenderMode } from './featureFlags';

const DEFAULT_CUSTOM_BLOCK_PROPS = {
  renderMode: getDefaultCustomBlockRenderMode(),
  componentKey: '',
  componentProps: {},
  templateHtml: '',
  styleCss: '',
  mountedScript: '',
  updatedScript: '',
  scriptDeps: [] as string[],
  unmountedScript: '',
  minHeight: 80,
  showBorder: true,
  blockClass: '',
};

export function normalizeCustomBlockItem(item: any): void {
  if (item?.type !== 'custom-block') return;
  item.props = {
    ...DEFAULT_CUSTOM_BLOCK_PROPS,
    ...(item.props || {}),
  };
  if (
    !item.props.componentProps ||
    typeof item.props.componentProps !== 'object' ||
    Array.isArray(item.props.componentProps)
  ) {
    item.props.componentProps = {};
  }
  if (!Array.isArray(item.props.scriptDeps)) {
    item.props.scriptDeps = [];
  }
}

export function normalizeCustomBlocksInItems(items: any[]): void {
  if (!items?.length) return;
  const walk = (list: any[]) => {
    for (const item of list) {
      normalizeCustomBlockItem(item);
      if (item.children) walk(item.children);
      if (item.columns) {
        item.columns.forEach((col: any) => walk(col.children || []));
      }
      if (item.items) {
        item.items.forEach((sub: any) => walk(sub.children || []));
      }
    }
  };
  walk(items);
}
