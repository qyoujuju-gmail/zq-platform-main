import type { Component } from 'vue';

export type CustomBlockRenderMode = 'registered' | 'script';

export type CustomBlockPropFieldType =
  | 'boolean'
  | 'json'
  | 'number'
  | 'string';

export interface CustomBlockPropField {
  key: string;
  label: string;
  type: CustomBlockPropFieldType;
  defaultValue?: any;
  description?: string;
}

export interface CustomBlockProps {
  renderMode: CustomBlockRenderMode;
  componentKey?: string;
  componentProps?: Record<string, any>;
  templateHtml?: string;
  styleCss?: string;
  mountedScript?: string;
  updatedScript?: string;
  scriptDeps?: string[];
  unmountedScript?: string;
  minHeight?: number;
  showBorder?: boolean;
  blockClass?: string;
}

export interface CustomBlockComponentProps {
  model: Record<string, any>;
  blockProps: Record<string, any>;
  readonly: boolean;
  previewMode?: boolean;
  formCode?: string;
  editId?: string;
}

export interface CustomBlockContext extends CustomBlockComponentProps {
  $root: Record<string, any>;
  $setValue: (field: string, value: any) => void;
  $setValues: (obj: Record<string, any>) => void;
  $getValue: (field: string) => any;
  $getSubTable: (field: string) => any[];
  $setSubTable: (field: string, rows: any[]) => void;
  $addRow: (field: string, row: any) => void;
  $removeRow: (field: string, index: number) => void;
  $updateRow: (field: string, index: number, data: any) => void;
  $clearSubTable: (field: string) => void;
  $show: (field: string) => void;
  $hide: (field: string) => void;
  $disable: (field: string) => void;
  $enable: (field: string) => void;
  $setFieldProp: (field: string, key: string, value: any) => void;
  $getFieldProp: (field: string, key: string) => any;
  $setFieldProps: (field: string, propsObj: Record<string, any>) => void;
  $resetFieldProp: (field: string, key?: string) => void;
  $setRequired: (field: string, required: boolean) => void;
  $runDataSource: (code: string, params?: Record<string, any>) => Promise<any>;
  $runWorkflow: (
    workflowIdOrCode: string,
    inputs?: Record<string, any>,
  ) => Promise<any>;
  $request: {
    get: (url: string, config?: Record<string, any>) => Promise<any>;
    post: (url: string, data?: any, config?: Record<string, any>) => Promise<any>;
    put: (url: string, data?: any, config?: Record<string, any>) => Promise<any>;
    delete: (url: string, config?: Record<string, any>) => Promise<any>;
    patch: (url: string, data?: any, config?: Record<string, any>) => Promise<any>;
  };
  /** 当前是否暗色主题（与平台 html.dark 一致） */
  $isDark: () => boolean;
  /** 当前配色方案：light | dark */
  $getColorScheme: () => 'dark' | 'light';
  /** 订阅主题变化，返回取消订阅函数 */
  $onThemeChange: (callback: (scheme: 'dark' | 'light') => void) => () => void;
  ElMessage: typeof import('element-plus').ElMessage;
  ElMessageBox: typeof import('element-plus').ElMessageBox;
  $container?: HTMLElement | null;
}

export interface CustomBlockDefinition {
  key: string;
  label: string;
  description?: string;
  component: () => Promise<{ default: Component }>;
  defaultProps?: Record<string, any>;
  propsSchema?: CustomBlockPropField[];
}

export const CUSTOM_BLOCK_CONTEXT_KEY = Symbol('customBlockContext');
