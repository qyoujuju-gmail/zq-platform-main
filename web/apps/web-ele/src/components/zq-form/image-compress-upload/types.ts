import type { ImageCompressOutputType } from '#/utils/image-compress';

/** 单张图片在处理流水线上的状态 */
export type ImageCompressStatus =
  | 'compressing' // 压缩中
  | 'done' // 已上传完成
  | 'error' // 出错
  | 'ready' // 压缩完成，待上传
  | 'uploading'; // 上传中

/** 组件内部维护的条目，通过 change 事件抛出 */
export interface ImageCompressItem {
  /** 组件内部唯一标识 */
  uid: string;
  /** 文件名 */
  name: string;
  /** 服务端文件 ID，未上传完成时为空串 */
  id: string;
  /** 服务端访问地址（上传成功后由 getFileUrl 补齐） */
  url?: string;
  /** 本地预览地址（objectURL，组件卸载时自动回收） */
  previewUrl: string;
  status: ImageCompressStatus;
  /** 上传进度 0~100 */
  progress: number;
  /** 原始体积（字节） */
  originalSize: number;
  /** 当前体积（字节），压缩后即压缩结果体积 */
  size: number;
  /** 压缩率 0~1 */
  ratio: number;
  /** 压缩后像素宽 */
  width?: number;
  /** 压缩后像素高 */
  height?: number;
  /** 实际使用的画质 */
  qualityUsed?: number;
  /** 实际输出的 mime */
  mimeType?: string;
  /** 压缩完成后的文件，autoUpload=false 时由父组件自行提交 */
  file?: File;
  /** valueType='base64' 时填充，形如 data:image/jpeg;base64,... */
  base64?: string;
  /** 出错信息 */
  error?: string;
}

export interface ImageCompressUploadProps {
  /** 已上传的文件 ID；multiple 时始终为数组 */
  modelValue?: string | string[];
  /** 是否多选，默认 **false**（与 ImageSelector 一致）；单选时 limit 自动收敛为 1 */
  multiple?: boolean;
  /** 最大张数，默认 9 */
  limit?: number;
  /** 允许的图片格式，默认 ['image/*'] */
  accept?: string[];
  /** 是否禁用 */
  disabled?: boolean;

  /** 是否启用前端压缩，默认 true */
  compress?: boolean;
  /** jpeg/webp 画质 0~1，默认 0.8。仅对 jpeg/webp 生效 */
  quality?: number;
  /** 压缩输出最大宽度（等比缩放，只缩不放），默认 1920 */
  maxWidth?: number;
  /** 压缩输出最大高度（等比缩放，只缩不放），默认 1920 */
  maxHeight?: number;
  /** 压缩目标体积上限（KB），0 表示不限制，默认 0 */
  targetSize?: number;
  /** 输出格式，auto 表示沿用原格式，默认 'auto' */
  outputType?: ImageCompressOutputType;

  /**
   * 原始文件大小上限（MB），默认 10（与 ImageSelector 的 maxSize 语义一致）
   *
   * 与 `targetSize` 区分：本项是「拦在门外」的**原始体积**上限，超了直接报错不处理；
   * `targetSize` 是「压到多小」的**压缩目标**（KB）。
   * 两者单位、方向都不同，故不叫 maxSize，避免与压缩器的 maxSize（字节）混淆。
   *
   * **`compress: true` 时本项不生效**（新照片动辄十几 MB，先按原始体积拒收会架空压缩）。
   * 若确实要卡原始体积，把 compress 关掉。
   *
   * 另外无论 compress 开关，单张都有 **50MB 硬上限**（`HARD_MAX_SIZE_MB`，canvas 解码安全线），
   * 本项设得比 50 大也没有意义。
   */
  fileMaxSize?: number;
  /** 是否自动上传（调 file_manager/upload），默认 true */
  autoUpload?: boolean;
  /** 上传来源标识，用于文件自动归类，默认 'form' */
  source?: string;
  /** 是否监听整页粘贴（截图后 Ctrl+V 直接入列），默认 true */
  listenPaste?: boolean;
  /**
   * 是否展示体积对比 / 分辨率 / 压缩比 / 底部汇总，默认 **false**
   *
   * 这些是**调试压缩效果**用的信息，常态展示会把每张卡片撑成三行、行高翻倍。
   * 调试时在设计器里打开即可。
   */
  showCompressInfo?: boolean;
  /** v-model 输出形态：id 输出文件 ID，base64 输出 dataURL；默认 'id' */
  valueType?: 'base64' | 'id';
  /** 空状态提示文案 */
  placeholder?: string;
  /** 底部提示文案，不传则按参数自动生成 */
  tip?: string;
}

export interface ImageCompressUploadEmits {
  (e: 'update:modelValue', value: null | string | string[]): void;
  (e: 'change', items: ImageCompressItem[], value: string[]): void;
  (e: 'success', item: ImageCompressItem, response: any): void;
  (e: 'error', item: ImageCompressItem, error: Error): void;
  /** 超出 limit 时触发，参数为被丢弃的张数 */
  (e: 'exceed', count: number): void;
}

export interface ImageCompressUploadExpose {
  /** 手动上传所有待上传项 */
  submit: () => Promise<void>;
  /** 清空列表 */
  clear: () => void;
  /** 以 File[] 形式追加（供父组件调用） */
  addFiles: (files: File[]) => Promise<void>;
  /** 当前条目快照 */
  items: ImageCompressItem[];
}
