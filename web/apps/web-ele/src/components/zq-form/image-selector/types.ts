import type { SelectProps } from 'element-plus';

export interface ImageSelectorFile {
  id: string;
  name: string;
  path: string;
  url?: string;
  size?: number;
  mime_type?: string;
  sys_create_datetime?: string;
  // 图片特有属性
  width?: number;
  height?: number;
  previewUrl?: string; // 本地预览URL
}

// 继承 ElSelect 的所有属性，但排除我们自定义处理的属性
export interface ImageSelectorProps extends Partial<
  Omit<SelectProps, 'modelValue' | 'onChange' | 'size'>
> {
  modelValue?: string | string[];
  multiple?: boolean;
  placeholder?: string;
  disabled?: boolean;
  clearable?: boolean;
  /** 最大文件大小（MB） */
  maxSize?: number;
  /** 最大图片宽度（像素），0表示不限制 */
  maxWidth?: number;
  /** 最大图片高度（像素），0表示不限制 */
  maxHeight?: number;
  /** 最小图片宽度（像素），0表示不限制 */
  minWidth?: number;
  /** 最小图片高度（像素），0表示不限制 */
  minHeight?: number;
  /** 允许的图片格式 */
  accept?: string[];
  /** 网格列数 */
  gridColumns?: number;
  /** 是否显示图片信息 */
  showImageInfo?: boolean;
  /** 是否支持拖拽排序（仅多选时有效） */
  sortable?: boolean;
  /** 是否启用裁剪功能 */
  enableCrop?: boolean;
  /** 裁剪宽高比，例如 16/9, 4/3, 1 (正方形), undefined (自由裁剪) */
  cropAspectRatio?: number;
  /** 比例预设（表单设计器配置） */
  aspectRatioPreset?: '' | '1:1' | '16:9' | '3:4' | '4:3' | '9:16' | 'custom';
  /** 自定义比例宽 */
  aspectRatioWidth?: number;
  /** 自定义比例高 */
  aspectRatioHeight?: number;
  /** 比例限制方式：validate-上传校验 crop-裁剪强制 */
  aspectRatioMode?: 'crop' | 'validate';
  /** 比例容差（相对误差），默认 0.02 */
  aspectRatioTolerance?: number;
  /** 裁剪形状：'rect' - 矩形 | 'circle' - 圆形 */
  cropShape?: 'circle' | 'rect';
  /** 触发器大小（像素），用于控制图片预览和上传按钮的尺寸（正方形） */
  size?: number;
  /**
   * 触发器宽度（像素），优先级高于 size。
   * 兼容 string：表单设计器可能把 CSS 布局 width（如 "100%"）误传入，运行时会忽略非纯数字。
   */
  width?: number | string;
  /**
   * 触发器高度（像素），优先级高于 size。
   * 兼容 string：同上，非纯数字会被忽略。
   */
  height?: number | string;
  /** 上传文件的来源标识，用于文件自动归类，默认 'form' */
  source?: string;
  /** 上传弹窗是否显示左侧「最近上传」列表，默认 true */
  showRecentFiles?: boolean;
  /** 所属表单编码（有 recordPk 时跟随表单数据权限读附件） */
  formCode?: string;
  /** 所属表单记录主键 */
  recordPk?: string;
}

export interface ImageSelectorEmits {
  (e: 'update:modelValue', value: string | string[] | null | undefined): void;
  (e: 'change', value: string | string[] | null | undefined): void;
}
