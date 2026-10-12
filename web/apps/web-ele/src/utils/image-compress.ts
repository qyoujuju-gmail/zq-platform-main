/**
 * 图片前端压缩工具（零依赖）
 *
 * 思路参考钉钉宜搭「低代码压缩组件」（其内部为 compressorjs）：
 * 上传前先在浏览器用 Canvas 重编码，把体积降下来再发请求。
 *
 * 在 compressorjs 的语义之上补了三件事：
 * 1. maxSize —— 目标体积上限，二分迭代降质 + 必要时二次缩边，压到指定大小以内；
 * 2. 严格回退 —— 压完反而更大就退回原图（compressorjs 的 strict，默认开）；
 * 3. 画布面积保护 —— 规避 iOS 上 16,777,216 像素的画布上限，防止出白图。
 *
 * 与 compressorjs 一致的参数语义：
 * - maxWidth / maxHeight 等比缩放，只缩不放；
 * - quality 仅对 jpeg / webp 生效，对 png 无效。
 */

/** 画布面积上限：iOS Safari 长期卡在 16,777,216 像素，超了会静默出白图 */
const MAX_CANVAS_AREA = 16_777_216;

export type ImageCompressOutputType =
  | 'auto'
  | 'image/jpeg'
  | 'image/png'
  | 'image/webp';

export interface ImageCompressOptions {
  /** 输出最大宽度（等比，只缩不放），默认 1920 */
  maxWidth?: number;
  /** 输出最大高度（等比，只缩不放），默认 1920 */
  maxHeight?: number;
  /** jpeg/webp 画质 0~1，默认 0.8。注意 1 有概率让体积变大 */
  quality?: number;
  /** 目标体积上限（字节）。设置后启用迭代压缩，压到达标或触底为止 */
  maxSize?: number;
  /** 迭代降质的画质下限，默认 0.4 */
  minQuality?: number;
  /** 输出格式。auto = 沿用原格式（png/gif 保持原样，其余转 jpeg） */
  outputType?: ImageCompressOutputType;
  /** 豁免阈值：原图小于该字节数且尺寸未超限时，直接返回原文件。默认 0（总是压） */
  skipBelow?: number;
  /** 是否按 EXIF 校正方向，默认 true（手机竖拍照片必需） */
  checkOrientation?: boolean;
  /** 画布底色。png 透明区域转 jpeg 时默认填白，否则会变黑 */
  background?: string;
  /** 中断信号 */
  signal?: AbortSignal;
}

export interface ImageCompressResult {
  /** 可直接丢进 FormData 上传的文件（已按需改扩展名） */
  file: File;
  blob: Blob;
  /** 压缩后的真实像素尺寸 */
  width: number;
  height: number;
  originalSize: number;
  compressedSize: number;
  /** 压缩率，0.84 表示省掉 84% */
  ratio: number;
  /** 是否真的走了压缩（false = 命中原图豁免或严格回退） */
  compressed: boolean;
  /** 实际使用的画质，便于调试 */
  qualityUsed: number;
  mimeType: string;
  /** 耗时（毫秒） */
  duration: number;
}

/* ------------------------------------------------------------------ */
/* 基础工具                                                            */
/* ------------------------------------------------------------------ */

/**
 * 格式化文件体积
 * @param bytes 字节数
 * @param digits 小数位，默认 2
 */
export function formatFileSize(bytes?: number, digits = 2): string {
  if (!bytes || bytes <= 0) {
    return '0 B';
  }
  const units = ['B', 'KB', 'MB', 'GB'];
  const index = Math.min(
    units.length - 1,
    Math.floor(Math.log(bytes) / Math.log(1024)),
  );
  const value = bytes / 1024 ** index;
  return `${value.toFixed(index === 0 ? 0 : digits)} ${units[index]}`;
}

/**
 * 判断是否为图片文件
 * 部分来源（剪贴板、拖拽）的 File.type 为空，此时退回按扩展名判断
 */
export function isImageFile(file: Blob | File): boolean {
  if (file.type) {
    return file.type.startsWith('image/');
  }
  const name = (file as File).name || '';
  return /\.(?:avif|bmp|gif|heic|heif|jpe?g|png|webp)$/i.test(name);
}

/** 扩展名 → mime，供 File.type 为空（剪贴板 / 部分拖拽来源）时兜底 */
const EXTENSION_MIME_MAP: Record<string, string> = {
  '.avif': 'image/avif',
  '.bmp': 'image/bmp',
  '.gif': 'image/gif',
  '.heic': 'image/heic',
  '.heif': 'image/heif',
  '.jpeg': 'image/jpeg',
  '.jpg': 'image/jpeg',
  '.png': 'image/png',
  '.webp': 'image/webp',
};

/**
 * 判断文件是否命中 accept 白名单
 *
 * 写法与 `<input accept>` 一致，支持三种：`image/*`（前缀）、`image/png`（mime）、`.png`（扩展名）。
 * `accept` 为空视为不限。
 *
 * 注意：`<input accept>` 只约束「点选」这一条路径，拖拽 / 粘贴都不受它管，
 * 所以组件侧必须自己再过一遍，否则 accept 形同虚设。
 */
export function matchesAccept(file: Blob | File, accept?: string[]): boolean {
  const patterns = (accept ?? [])
    .map((item) => (item || '').trim())
    .filter(Boolean);
  if (patterns.length === 0) {
    return true;
  }

  const name = (file as File).name || '';
  const dotIndex = name.lastIndexOf('.');
  const extension = dotIndex === -1 ? '' : name.slice(dotIndex).toLowerCase();
  const mime = (file.type || EXTENSION_MIME_MAP[extension] || '').toLowerCase();

  return patterns.some((pattern) => {
    const target = pattern.toLowerCase();
    if (target.startsWith('.')) {
      return extension === target;
    }
    if (target.endsWith('/*')) {
      return mime.startsWith(target.slice(0, -1));
    }
    return mime === target;
  });
}

/** Blob 转 base64 dataURL */
export function blobToDataURL(blob: Blob): Promise<string> {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.addEventListener('load', () => resolve(reader.result as string));
    reader.addEventListener('error', () =>
      reject(reader.error ?? new Error('FileReader 读取失败')),
    );
    reader.readAsDataURL(blob);
  });
}

function clamp01(value: number): number {
  return Math.min(1, Math.max(0, value));
}

function abortIfNeeded(signal?: AbortSignal): void {
  if (signal?.aborted) {
    throw new DOMException('已取消', 'AbortError');
  }
}

/* ------------------------------------------------------------------ */
/* 解码：优先 createImageBitmap（能同时拿到 EXIF 方向 + 不解码到 DOM） */
/* ------------------------------------------------------------------ */

interface DecodedSource {
  drawable: CanvasImageSource;
  width: number;
  height: number;
  release: () => void;
}

function loadViaImageElement(file: Blob): Promise<DecodedSource> {
  return new Promise((resolve, reject) => {
    const url = URL.createObjectURL(file);
    const image = new Image();
    image.addEventListener('load', () => {
      resolve({
        drawable: image,
        width: image.naturalWidth,
        height: image.naturalHeight,
        release: () => URL.revokeObjectURL(url),
      });
    });
    image.addEventListener('error', () => {
      URL.revokeObjectURL(url);
      reject(
        new Error(
          '浏览器无法解析该图片，可能是 HEIC 等不支持的格式，请转成 JPG / PNG 后重试',
        ),
      );
    });
    image.src = url;
  });
}

async function loadSource(
  file: Blob,
  checkOrientation: boolean,
): Promise<DecodedSource> {
  if (typeof createImageBitmap === 'function') {
    try {
      const bitmap = await createImageBitmap(
        file,
        checkOrientation ? { imageOrientation: 'from-image' } : {},
      );
      return {
        drawable: bitmap,
        width: bitmap.width,
        height: bitmap.height,
        release: () => bitmap.close(),
      };
    } catch {
      // 老浏览器不认 imageOrientation 的枚举值，落到 <img> 分支
    }
  }
  return loadViaImageElement(file);
}

/* ------------------------------------------------------------------ */
/* 尺寸与格式                                                          */
/* ------------------------------------------------------------------ */

function fitSize(
  width: number,
  height: number,
  maxWidth: number,
  maxHeight: number,
  shrink = 1,
): [number, number] {
  const ratio = Math.min(1, maxWidth / width, maxHeight / height) * shrink;
  let targetWidth = Math.max(1, Math.round(width * ratio));
  let targetHeight = Math.max(1, Math.round(height * ratio));

  const area = targetWidth * targetHeight;
  if (area > MAX_CANVAS_AREA) {
    const scale = Math.sqrt(MAX_CANVAS_AREA / area);
    targetWidth = Math.max(1, Math.round(targetWidth * scale));
    targetHeight = Math.max(1, Math.round(targetHeight * scale));
  }
  return [targetWidth, targetHeight];
}

function resolveMimeType(
  sourceMime: string,
  outputType: ImageCompressOutputType,
): string {
  if (outputType !== 'auto') {
    return outputType;
  }
  // png / gif 保持原样，其余统一走 jpeg（兼容性最好，压缩收益也最大）
  if (sourceMime === 'image/gif' || sourceMime === 'image/png') {
    return sourceMime;
  }
  return 'image/jpeg';
}

function extensionForMimeType(mimeType: string): string {
  if (mimeType === 'image/png') {
    return 'png';
  }
  return mimeType === 'image/webp' ? 'webp' : 'jpg';
}

/** png / gif 的体积不受 quality 控制 */
function supportsQuality(mimeType: string): boolean {
  return mimeType === 'image/jpeg' || mimeType === 'image/webp';
}

function toFile(blob: Blob, mimeType: string): File {
  const originName = (blob as File).name;
  const baseName = originName
    ? originName.replace(/\.[^.]*$/, '')
    : `image-${Date.now()}`;
  const name = `${baseName}.${extensionForMimeType(mimeType)}`;
  if (blob instanceof File && blob.type === mimeType && blob.name === name) {
    return blob;
  }
  return new File([blob], name, { lastModified: Date.now(), type: mimeType });
}

/* ------------------------------------------------------------------ */
/* 编码                                                                */
/* ------------------------------------------------------------------ */

function canvasToBlob(
  canvas: HTMLCanvasElement,
  mimeType: string,
  quality: number,
): Promise<Blob> {
  return new Promise((resolve, reject) => {
    canvas.toBlob(
      (blob) => {
        if (blob) {
          resolve(blob);
        } else {
          reject(new Error('canvas.toBlob 返回空，可能是画布超限'));
        }
      },
      mimeType,
      quality,
    );
  });
}

function encode(
  source: DecodedSource,
  width: number,
  height: number,
  mimeType: string,
  quality: number,
  background?: string,
): Promise<Blob> {
  const canvas = document.createElement('canvas');
  canvas.width = width;
  canvas.height = height;

  const context = canvas.getContext('2d');
  if (!context) {
    throw new Error('无法获取 2d 上下文');
  }

  context.imageSmoothingEnabled = true;
  context.imageSmoothingQuality = 'high';

  // 转 jpeg 且原图可能带透明通道时先铺底色，避免透明变黑
  if (background && mimeType === 'image/jpeg') {
    context.fillStyle = background;
    context.fillRect(0, 0, width, height);
  }

  context.drawImage(source.drawable, 0, 0, width, height);

  const result = canvasToBlob(canvas, mimeType, quality);
  // 及时释放，别让大画布挂着占内存
  canvas.width = 0;
  canvas.height = 0;
  return result;
}

/* ------------------------------------------------------------------ */
/* 主流程                                                              */
/* ------------------------------------------------------------------ */

/**
 * 压缩单张图片
 *
 * @example
 * ```ts
 * const result = await compressImage(file, { maxSize: 2 * 1024 * 1024 });
 * formData.append('file', result.file);
 * ```
 */
export async function compressImage(
  input: Blob | File,
  options: ImageCompressOptions = {},
): Promise<ImageCompressResult> {
  const {
    background = '#ffffff',
    checkOrientation = true,
    maxHeight = 1920,
    maxSize = 0,
    maxWidth = 1920,
    minQuality = 0.4,
    outputType = 'auto',
    quality = 0.8,
    signal,
    skipBelow = 0,
  } = options;

  const startedAt = Date.now();
  const originalSize = input.size;
  abortIfNeeded(signal);

  if (!isImageFile(input)) {
    throw new Error(`不是图片文件：${input.type || 'unknown'}`);
  }

  const source = await loadSource(input, checkOrientation);
  abortIfNeeded(signal);

  const naturalWidth = source.width;
  const naturalHeight = source.height;

  try {
    const [targetWidth, targetHeight] = fitSize(
      naturalWidth,
      naturalHeight,
      maxWidth,
      maxHeight,
    );
    const resized =
      targetWidth !== naturalWidth || targetHeight !== naturalHeight;

    let mimeType = resolveMimeType(input.type, outputType);
    let mimeTypeChanged = mimeType !== input.type;
    let canTuneQuality = supportsQuality(mimeType);

    // 关键补丁（对应 compressorjs 的 convertSize）：
    // png / gif 的体积不受 quality 控制，设了 maxSize 却转不动格式 = 静默失效。
    // 所以带 maxSize 时把 png 自动转成 jpeg —— 这一步通常能再省 60%~90%。
    if (maxSize > 0 && !canTuneQuality && mimeType !== 'image/gif') {
      mimeType = 'image/jpeg';
      mimeTypeChanged = true;
      canTuneQuality = true;
    }

    /** 组装最终结果 */
    const build = (
      blob: Blob,
      width: number,
      height: number,
      usedQuality: number,
    ): ImageCompressResult => ({
      blob,
      compressed: true,
      compressedSize: blob.size,
      duration: Date.now() - startedAt,
      file: toFile(blob, mimeType),
      height,
      mimeType,
      originalSize,
      qualityUsed: usedQuality,
      ratio: originalSize > 0 ? 1 - blob.size / originalSize : 0,
      width,
    });

    /** 严格回退：既没缩边也没换格式，结果反而更大 —— 用原图 */
    const finalize = (
      blob: Blob,
      width: number,
      height: number,
      usedQuality: number,
    ): ImageCompressResult => {
      const forceResult = resized || mimeTypeChanged;
      if (!forceResult && blob.size >= originalSize) {
        return {
          blob: input,
          compressed: false,
          compressedSize: originalSize,
          duration: Date.now() - startedAt,
          file: toFile(input, input.type || mimeType),
          height: naturalHeight,
          mimeType: input.type || mimeType,
          originalSize,
          qualityUsed: 1,
          ratio: 0,
          width: naturalWidth,
        };
      }
      return build(blob, width, height, usedQuality);
    };

    // 豁免：尺寸没超、体积本来就小、格式也没变 —— 别做无用功
    if (
      !resized &&
      !mimeTypeChanged &&
      skipBelow > 0 &&
      originalSize <= skipBelow
    ) {
      return {
        blob: input,
        compressed: false,
        compressedSize: originalSize,
        duration: Date.now() - startedAt,
        file: toFile(input, mimeType),
        height: naturalHeight,
        mimeType,
        originalSize,
        qualityUsed: 1,
        ratio: 0,
        width: naturalWidth,
      };
    }

    let usedQuality = canTuneQuality ? clamp01(quality) : 1;
    let blob = await encode(
      source,
      targetWidth,
      targetHeight,
      mimeType,
      usedQuality,
      background,
    );
    abortIfNeeded(signal);

    // ---- 第一段：二分迭代降质，逼近 maxSize ----
    if (maxSize > 0 && canTuneQuality && blob.size > maxSize) {
      let low = clamp01(minQuality);
      let high = usedQuality;
      let best = blob;
      let bestQuality = usedQuality;

      for (let i = 0; i < 6 && best.size > maxSize; i += 1) {
        const mid = (low + high) / 2;
        const trial = await encode(
          source,
          targetWidth,
          targetHeight,
          mimeType,
          mid,
          background,
        );
        abortIfNeeded(signal);
        if (trial.size > maxSize) {
          high = mid; // 还是太大，继续往下压
        } else {
          low = mid;
          best = trial; // 达标了，记住它，再试试能不能保住画质
          bestQuality = mid;
        }
        if (high - low < 0.03) {
          break;
        }
      }

      if (best.size > maxSize) {
        bestQuality = clamp01(minQuality);
        best = await encode(
          source,
          targetWidth,
          targetHeight,
          mimeType,
          bestQuality,
          background,
        );
      }
      blob = best;
      usedQuality = bestQuality;
    }

    // ---- 第二段：降质触底还不达标，就按面积反推缩边再来一轮 ----
    if (maxSize > 0 && canTuneQuality && blob.size > maxSize) {
      const shrink = Math.max(0.2, Math.sqrt(maxSize / blob.size) * 0.92);
      const [shrinkWidth, shrinkHeight] = fitSize(
        naturalWidth,
        naturalHeight,
        maxWidth,
        maxHeight,
        shrink,
      );
      if (shrinkWidth < targetWidth || shrinkHeight < targetHeight) {
        const shrinkQuality = clamp01(minQuality);
        const trial = await encode(
          source,
          shrinkWidth,
          shrinkHeight,
          mimeType,
          shrinkQuality,
          background,
        );
        abortIfNeeded(signal);
        if (trial.size < blob.size) {
          return finalize(trial, shrinkWidth, shrinkHeight, shrinkQuality);
        }
      }
    }

    return finalize(blob, targetWidth, targetHeight, usedQuality);
  } finally {
    source.release();
  }
}

/**
 * 压缩并直接产出 base64 dataURL
 * 对应宜搭那套「512px + q0.5 再转 base64 塞 JSON 发给大模型」的用法
 */
export async function compressToDataURL(
  input: Blob | File,
  options: ImageCompressOptions = {},
): Promise<{ dataURL: string; result: ImageCompressResult }> {
  const result = await compressImage(input, options);
  const dataURL = await blobToDataURL(result.blob);
  return { dataURL, result };
}

/**
 * 多张并发压缩
 *
 * @param files 待压缩文件
 * @param options 压缩参数
 * @param concurrency 并发数，避免大图把主线程和内存打爆
 * @param onProgress 进度回调 (已完成, 总数)
 */
export async function compressImages(
  files: Array<Blob | File>,
  options: ImageCompressOptions = {},
  concurrency = 3,
  onProgress?: (done: number, total: number) => void,
): Promise<Array<Error | ImageCompressResult>> {
  const results: Array<Error | ImageCompressResult> = Array.from({
    length: files.length,
  });
  let cursor = 0;
  let done = 0;

  const worker = async () => {
    while (cursor < files.length) {
      const index = cursor;
      cursor += 1;
      const target = files[index] as Blob | File;
      try {
        results[index] = await compressImage(target, options);
      } catch (error) {
        results[index] =
          error instanceof Error ? error : new Error(String(error));
      }
      done += 1;
      onProgress?.(done, files.length);
    }
  };

  await Promise.all(
    Array.from(
      { length: Math.max(1, Math.min(concurrency, files.length)) },
      worker,
    ),
  );
  return results;
}
