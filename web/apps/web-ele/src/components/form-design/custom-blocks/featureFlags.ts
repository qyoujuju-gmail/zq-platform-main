/** 设计器是否展示「注册组件」渲染模式（暂时隐藏 UI，运行时逻辑保留） */
export const CUSTOM_BLOCK_REGISTERED_MODE_UI_ENABLED = false;

export function getDefaultCustomBlockRenderMode(): 'registered' | 'script' {
  return CUSTOM_BLOCK_REGISTERED_MODE_UI_ENABLED ? 'registered' : 'script';
}
