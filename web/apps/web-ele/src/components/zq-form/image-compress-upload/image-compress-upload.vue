<script setup lang="ts">
import type {
  ImageCompressItem,
  ImageCompressUploadEmits,
  ImageCompressUploadProps,
} from './types';

import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue';

import {
  Check,
  CloudUploadOutlined,
  DeleteOutlined,
  EyeOutlined,
} from '@vben/icons';

import { ElButton, ElImageViewer, ElMessage, ElProgress } from 'element-plus';

import { getFilesInfo, uploadFile } from '#/api/core/file';
import { getFileUrl } from '#/composables/useFileUrl';
import {
  blobToDataURL,
  compressImage,
  formatFileSize,
  isImageFile,
  matchesAccept,
} from '#/utils/image-compress';

import { parseListLikeValue } from '../shared/parseListLikeValue';

defineOptions({
  name: 'ImageCompressUpload',
  inheritAttrs: false,
});

const props = withDefaults(defineProps<Props>(), {
  accept: () => ['image/*'],
  autoUpload: true,
  compress: true,
  disabled: false,
  // 单位 MB。仅在 compress=false 时作为原始体积上限；
  // 开了压缩就不拦——压缩本来就是用来吃掉大图的，先按原始体积拒收等于白做。
  fileMaxSize: 10,
  limit: 9,
  listenPaste: true,
  maxHeight: 1920,
  maxWidth: 1920,
  modelValue: undefined,
  // 默认单选：与平台 ImageSelector 一致。要传多张必须在设计器里显式打开「多选」。
  multiple: false,
  outputType: 'auto',
  placeholder: '点击选择 / 拖拽到此处 / Ctrl+V 粘贴截图',
  quality: 0.8,
  // 默认关闭：分辨率 / 压缩比 / 体积对比只有调试压缩效果时才需要看，
  // 表单里常态显示会把每个卡片撑成三行。设计器可开。
  showCompressInfo: false,
  source: 'form',
  targetSize: 0,
  tip: undefined,
  valueType: 'id',
});

const emit = defineEmits<ImageCompressUploadEmits>();

type Props = ImageCompressUploadProps;

/* ------------------------------------------------------------------ */
/* 状态                                                                */
/* ------------------------------------------------------------------ */

const items = ref<ImageCompressItem[]>([]);
const isDragging = ref(false);
const previewVisible = ref(false);
const previewUrls = ref<string[]>([]);
const previewIndex = ref(0);
const inputRef = ref<HTMLInputElement>();

let uidSeed = 0;
let suppressWatch = false;

const instanceId = Symbol('image-compress-upload');

function claimPaste() {
  if (!props.disabled) {
    pasteOwner = instanceId;
  }
}

const uid = () => `icu_${Date.now().toString(36)}_${(uidSeed += 1)}`;

const acceptString = computed(() =>
  props.accept && props.accept.length > 0 ? props.accept.join(',') : 'image/*',
);

/** 单选时 limit 收敛为 1：否则多出的图照样上传，却进不了 v-model（只取第一张） */
const effectiveLimit = computed(() => (props.multiple ? props.limit : 1));

/**
 * 投放区标题：字段没配 `placeholder` 时用组件自带文案。
 * ⚠️ 平台可能把 placeholder 存成**空串**（设计器已不再自动生成，见 `本地修改记录.md` §069），
 * 而 prop 默认值只在 `undefined` 时生效、空串不算 —— 所以这里显式回落一次。
 */
const dropzoneTitle = computed(
  () => props.placeholder || '点击选择 / 拖拽到此处 / Ctrl+V 粘贴截图',
);

const canAdd = computed(
  () => !props.disabled && items.value.length < effectiveLimit.value,
);

/** 统计条：压缩前 / 压缩后 / 省下多少 */
const summary = computed(() => {
  const valid = items.value.filter((item) => item.status !== 'error');
  const before = valid.reduce((sum, item) => sum + item.originalSize, 0);
  const after = valid.reduce((sum, item) => sum + item.size, 0);
  return {
    after,
    before,
    count: valid.length,
    saved: before > 0 ? Math.round(Math.max(0, 1 - after / before) * 100) : 0,
  };
});

const isWildcardAccept = computed(() => {
  const list = (props.accept ?? [])
    .map((item) => (item || '').trim())
    .filter(Boolean);
  return (
    list.length === 0 ||
    list.some((item) => item === 'image/*' || item === '*/*')
  );
});

/** 按 accept 生成格式清单，避免文案与实际白名单对不上 */
function acceptLabel(): string {
  if (isWildcardAccept.value) {
    return 'png / jpg / webp / gif';
  }
  return (props.accept ?? [])
    .map((item) => (item || '').replace('image/', '').replace(/^\./, ''))
    .join(' / ');
}

/**
 * 投放区**悬浮**说明（默认一个字都不显示，避免占版面）：鼠标停在整块投放区上才出现。
 * 内容 = 格式全清单（含 HEIC 说明）/ 张数 / 体积上限（按实际生效档位）/ 压缩尺寸 / 目标体积。
 */
function tipFullText(): string {
  if (props.tip) {
    return props.tip;
  }
  const heicNote = isWildcardAccept.value ? '（HEIC 取决于浏览器）' : '';
  const parts = [
    `支持 ${acceptLabel()}${heicNote}，最多 ${effectiveLimit.value} 张`,
  ];
  const capMb = props.compress ? HARD_MAX_SIZE_MB : props.fileMaxSize;
  if (capMb > 0) {
    parts.push(`单张不超过 ${capMb}MB`);
  }
  if (props.compress) {
    parts.push(`上传前自动压缩至 ${props.maxWidth}×${props.maxHeight} 以内`);
    if (props.targetSize > 0) {
      parts.push(`目标 ≤ ${formatFileSize(props.targetSize * 1024)}`);
    }
  }
  return parts.join(' · ');
}

/* ------------------------------------------------------------------ */
/* 与 v-model 同步                                                     */
/* ------------------------------------------------------------------ */

function syncModelValue() {
  const values: string[] =
    props.valueType === 'base64'
      ? items.value
          .filter((item) => item.status !== 'error' && item.base64)
          .map((item) => item.base64 as string)
      : items.value
          .filter((item) => item.status !== 'error' && item.id)
          .map((item) => item.id);

  const payload: null | string | string[] = props.multiple
    ? values
    : (values[0] ?? null);

  suppressWatch = true;
  emit('update:modelValue', payload);
  emit('change', [...items.value], values);
  // 下一轮再放开监听，避免自己触发的 watch 反查服务端
  Promise.resolve().then(() => {
    suppressWatch = false;
  });
}

/** 外部传入 ID 时，回查文件信息与访问地址 */
async function loadFromIds(ids: string[]) {
  items.value.forEach((item) => {
    if (item.previewUrl) {
      URL.revokeObjectURL(item.previewUrl);
    }
  });
  items.value = ids.map((id) => ({
    id,
    name: '',
    previewUrl: '',
    progress: 100,
    ratio: 0,
    size: 0,
    originalSize: 0,
    status: 'done' as const,
    uid: uid(),
  }));

  if (ids.length === 0) {
    return;
  }

  getFilesInfo(ids)
    .then((infos) => {
      for (const info of infos) {
        if (!info) {
          continue;
        }
        const target = items.value.find((item) => item.id === String(info.id));
        if (target) {
          target.name = info.name || target.name;
          target.size = info.file_size ?? info.size ?? target.size;
          target.originalSize = target.size;
          target.mimeType = info.mime_type;
        }
      }
      items.value = [...items.value];
    })
    .catch(() => {});

  for (const id of ids) {
    getFileUrl(id)
      .then((url) => {
        const target = items.value.find((item) => item.id === id);
        if (target) {
          target.url = url;
        }
      })
      .catch(() => {});
  }
}

watch(
  () => props.modelValue,
  (value) => {
    // base64 形态无法还原为文件，只响应 ID 形态的外部赋值
    if (suppressWatch || props.valueType !== 'id') {
      return;
    }
    // ⚠️ 平台把多值字段统一存成 **JSON 数组字符串**（`["a","b"]`），不是真数组。
    // 直接当字符串用会把整串 JSON 当成一个 id → getFileUrl 换不来地址 → 图片显示不出来。
    // （单选是纯字符串，所以这个坑只在多选时暴露。）
    // 用平台自己的归一函数兜住四种形态：真数组 / JSON 数组字符串（含 `[]`）/ 单个 id / 空值。
    const ids: string[] = parseListLikeValue(value);
    const currentIds = items.value
      .filter((item) => item.id)
      .map((item) => item.id);
    const same =
      ids.length === currentIds.length &&
      ids.every((id, index) => id === currentIds[index]);
    if (same) {
      return;
    }
    loadFromIds(ids.map(String));
  },
  { immediate: true },
);

/* ------------------------------------------------------------------ */
/* 添加 → 压缩 → 上传                                                  */
/* ------------------------------------------------------------------ */

async function addFiles(files: File[]) {
  if (props.disabled) {
    return;
  }

  // accept 只约束 <input> 的点选路径，拖拽 / 粘贴都不受它管，这里统一再过一遍
  const accepted: File[] = [];
  let notImage = 0;
  for (const file of files) {
    if (!isImageFile(file)) {
      notImage += 1;
    } else if (matchesAccept(file, props.accept)) {
      accepted.push(file);
    }
  }

  if (accepted.length === 0) {
    ElMessage.warning(
      notImage > 0 ? '仅支持图片文件' : `仅支持 ${acceptLabel()}`,
    );
    return;
  }
  if (accepted.length < files.length) {
    const dropped = files.length - accepted.length;
    ElMessage.warning(
      notImage > 0
        ? `已忽略 ${dropped} 个非图片文件`
        : `已忽略 ${dropped} 个文件（仅支持 ${acceptLabel()}）`,
    );
  }

  let images = accepted;
  const room = effectiveLimit.value - items.value.length;
  if (room <= 0) {
    emit('exceed', images.length);
    ElMessage.warning(`最多只能上传 ${effectiveLimit.value} 张图片`);
    return;
  }
  if (images.length > room) {
    emit('exceed', images.length - room);
    ElMessage.warning(
      `最多只能上传 ${effectiveLimit.value} 张，已自动截取前 ${room} 张`,
    );
    images = images.slice(0, room);
  }

  // 先插入占位项，用户立刻能看到「压缩中」，而不是干等
  const pending = images.map((file) => {
    const item: ImageCompressItem = {
      id: '',
      name: file.name || 'clipboard.png',
      originalSize: file.size,
      previewUrl: URL.createObjectURL(file),
      progress: 0,
      ratio: 0,
      size: file.size,
      status: 'compressing',
      uid: uid(),
    };
    return { file, item };
  });
  items.value.push(...pending.map(({ item }) => item));

  const concurrency = Math.min(3, pending.length);
  let cursor = 0;
  const worker = async () => {
    while (cursor < pending.length) {
      const current = pending[cursor];
      cursor += 1;
      if (current) {
        await processOne(current.file, current.item);
      }
    }
  };

  await Promise.all(Array.from({ length: concurrency }, worker));
  syncModelValue();
}

async function processOne(file: File, item: ImageCompressItem) {
  try {
    // 体积上限两档，都要过：
    // ① 硬上限 50MB，与 compress 无关。压缩的前提是能解码，超大图会把内存吃爆、
    //    手机端直接卡死，超过就拒收（提示用户先自己压）。
    if (file.size > HARD_MAX_SIZE_MB * 1024 * 1024) {
      throw new Error(
        `单张图片不能超过 ${HARD_MAX_SIZE_MB}MB，请先压缩后再上传`,
      );
    }
    // ② 业务上限 fileMaxSize（MB，别与压缩目标 targetSize（KB）混用），仅 compress=false 时生效。
    //    开着压缩就不按原始体积拦：压缩存在的意义就是吃掉大图，
    //    先拒收 10MB 以上的等于把压缩功能架空（压完往往只剩几百 KB）。
    if (
      !props.compress &&
      props.fileMaxSize > 0 &&
      file.size > props.fileMaxSize * 1024 * 1024
    ) {
      throw new Error(`超过最大文件大小 ${props.fileMaxSize}MB`);
    }

    if (props.compress) {
      const result = await compressImage(file, {
        maxHeight: props.maxHeight,
        maxSize: props.targetSize > 0 ? props.targetSize * 1024 : 0,
        maxWidth: props.maxWidth,
        outputType: props.outputType,
        quality: props.quality,
      });
      Object.assign(item, {
        height: result.height,
        mimeType: result.mimeType,
        qualityUsed: result.qualityUsed,
        ratio: result.ratio,
        size: result.compressedSize,
        width: result.width,
        file: result.file,
      });
    } else {
      Object.assign(item, {
        file,
        mimeType: file.type,
        qualityUsed: 1,
        ratio: 0,
        size: file.size,
      });
    }

    if (props.valueType === 'base64' && item.file) {
      item.base64 = await blobToDataURL(item.file);
    }

    item.status = 'ready';

    if (props.autoUpload) {
      await uploadItem(item);
    } else {
      items.value = [...items.value];
    }
  } catch (error) {
    const err = error instanceof Error ? error : new Error(String(error));
    item.status = 'error';
    item.error = err.message;
    items.value = [...items.value];
    emit('error', item, err);
  }
}

async function uploadItem(item: ImageCompressItem) {
  if (!item.file) {
    return;
  }
  item.status = 'uploading';
  item.progress = 0;
  items.value = [...items.value];

  try {
    const response = await uploadFile(item.file, {
      onProgress: (event) => {
        item.progress = event.percentage;
      },
      source: props.source,
    });

    if (!response?.id) {
      throw new Error('上传接口未返回文件 ID');
    }

    item.id = String(response.id);
    item.size = response.file_size ?? response.size ?? item.size;
    item.mimeType = response.mime_type ?? item.mimeType;
    item.status = 'done';
    item.progress = 100;
    items.value = [...items.value];
    syncModelValue();

    getFileUrl(item.id)
      .then((url) => {
        item.url = url;
      })
      .catch(() => {});

    emit('success', item, response);
  } catch (error) {
    const err = error instanceof Error ? error : new Error(String(error));
    item.status = 'error';
    item.error = err.message;
    item.progress = 0;
    items.value = [...items.value];
    emit('error', item, err);
    ElMessage.error(`${item.name} 上传失败`);
  }
}

function retry(item: ImageCompressItem) {
  item.error = undefined;
  if (item.file) {
    uploadItem(item);
  } else {
    ElMessage.error('原始文件已丢失，无法重试');
  }
}

/* ------------------------------------------------------------------ */
/* 删除 / 预览 / 交互                                                  */
/* ------------------------------------------------------------------ */

function removeItem(item: ImageCompressItem, event?: Event) {
  event?.stopPropagation();
  if (item.previewUrl) {
    URL.revokeObjectURL(item.previewUrl);
  }
  items.value = items.value.filter((row) => row.uid !== item.uid);
  syncModelValue();
}

function openPreview(item: ImageCompressItem) {
  if (item.status === 'compressing' || item.status === 'error') {
    return;
  }
  const list = items.value
    .filter((row) => row.status === 'done' || row.status === 'ready')
    .map((row) => row.url || row.previewUrl)
    .filter(Boolean);
  previewUrls.value = list;
  previewIndex.value = Math.max(list.indexOf(item.url || item.previewUrl), 0);
  previewVisible.value = true;
}

function pick() {
  if (canAdd.value) {
    inputRef.value?.click();
  }
}

function onInputChange(event: Event) {
  const target = event.target as HTMLInputElement;
  if (target.files && target.files.length > 0) {
    addFiles([...target.files]);
  }
  // 清空 input，允许重复选择同一文件
  target.value = '';
}

function onDragEnter(event: DragEvent) {
  event.preventDefault();
  if (!props.disabled) {
    isDragging.value = true;
  }
}

function onDrop(event: DragEvent) {
  event.preventDefault();
  event.stopPropagation();
  isDragging.value = false;
  if (props.disabled) {
    return;
  }
  const files = event.dataTransfer?.files;
  if (files && files.length > 0) {
    addFiles([...files]);
  }
}

function onPaste(event: ClipboardEvent) {
  if (!props.listenPaste || props.disabled) {
    return;
  }
  // 多实例共存时只让「当前活跃」的那个接住，避免同一张图进多个组件
  if (pasteOwner && pasteOwner !== instanceId) {
    return;
  }
  // 剪贴板里可能是截图，也可能是复制的文本，这里只挑出图片文件
  const files = [...(event.clipboardData?.items ?? [])].flatMap((entry) => {
    if (entry.kind !== 'file' || !entry.type.startsWith('image/')) {
      return [];
    }
    const file = entry.getAsFile();
    return file ? [file] : [];
  });

  if (files.length > 0) {
    event.preventDefault();
    addFiles(files);
  }
}

/* ------------------------------------------------------------------ */
/* 生命周期                                                            */
/* ------------------------------------------------------------------ */

function cleanupPreviewUrls() {
  items.value.forEach((item) => {
    if (item.previewUrl) {
      URL.revokeObjectURL(item.previewUrl);
    }
  });
}

onMounted(() => {
  if (props.listenPaste) {
    // 最先挂载的实例先占位兜底，保证「单实例 + 整页粘贴」照旧可用
    if (!pasteOwner && !props.disabled) {
      pasteOwner = instanceId;
    }
    window.addEventListener('paste', onPaste);
  }
});

onBeforeUnmount(() => {
  if (props.listenPaste) {
    window.removeEventListener('paste', onPaste);
    if (pasteOwner === instanceId) {
      pasteOwner = null;
    }
  }
  cleanupPreviewUrls();
});

defineExpose({
  addFiles,
  clear: () => {
    cleanupPreviewUrls();
    items.value = [];
    syncModelValue();
  },
  items,
  submit: async () => {
    const waiting = items.value.filter(
      (item) => item.status === 'ready' && item.file,
    );
    await Promise.all(waiting.map((item) => uploadItem(item)));
  },
});
</script>

<script lang="ts">
/**
 * 模块级共享状态。
 *
 * ⚠️ 必须放在普通 `<script>` 块里：`<script setup>` 的顶层代码会被编译进 setup()，
 * 变量是「每个组件实例一份」，做不了跨实例协调。
 * 块的位置也得在 setup 之后，否则 eslint 的 import/first 会报 import 被语句挤到后面。
 *
 * 用途：「整页 Ctrl+V」的归属登记 —— 粘贴监听挂在 window 上，同一页面若挂多个实例
 * （典型：身份证正反面），一次粘贴会被每个实例各收一遍，同一张图重复入列、重复上传。
 * 约定：鼠标进入 / 聚焦 / 点过哪个实例，粘贴就归谁；都没碰过则最先挂载的兜底，
 * 这样「单实例 + 整页粘贴」的既有体验不变。
 */
let pasteOwner: null | symbol = null;

/**
 * 单张图片**硬上限**（MB），与 `compress` 无关，任何配置都过不去。
 *
 * 兜底的安全线：canvas 解码超大图极吃内存，手机端尤其容易直接把页面拖崩，
 * 所以超过就拒收，让用户先自行压缩。
 *
 * 与 `props.fileMaxSize` 的分工：那是「业务上限」（默认 10MB，只在 compress=false 时生效），
 * 本项是安全底线，两档都要过。
 */
const HARD_MAX_SIZE_MB = 50;
</script>

<template>
  <div
    class="image-compress-upload"
    :class="{ 'is-disabled': disabled }"
    @mouseenter="claimPaste"
    @focusin="claimPaste"
    @pointerdown="claimPaste"
  >
    <!-- 投放区 -->
    <div
      v-if="items.length === 0"
      class="icu-dropzone"
      :class="{ 'is-drag': isDragging }"
      tabindex="0"
      role="button"
      @click="pick"
      @keydown.enter.prevent="pick"
      @keydown.space.prevent="pick"
      @dragenter="onDragEnter"
      @dragover.prevent
      @dragleave.prevent="isDragging = false"
      @drop="onDrop"
      :title="tipFullText()"
    >
      <CloudUploadOutlined class="icu-dropzone-icon" />
      <div class="icu-dropzone-title">{{ dropzoneTitle }}</div>
      <!-- 说明默认不显示：格式清单 / 体积上限 / 压缩尺寸等完整说明，悬浮在整块投放区上看 -->
    </div>

    <template v-else>
      <!-- 卡片网格 -->
      <div
        class="icu-grid"
        @dragenter="onDragEnter"
        @dragover.prevent
        @dragleave.prevent="isDragging = false"
        @drop="onDrop"
      >
        <div
          v-for="item in items"
          :key="item.uid"
          class="icu-card"
          :class="`is-${item.status}`"
        >
          <div class="icu-card-media">
            <img
              v-if="item.url || item.previewUrl"
              class="icu-card-img"
              :src="item.url || item.previewUrl"
              :alt="item.name"
              @click="openPreview(item)"
            />
            <div v-else class="icu-card-img is-blank"></div>

            <!-- 压缩中 -->
            <div v-if="item.status === 'compressing'" class="icu-mask">
              <span class="icu-spinner"></span>
              <span class="icu-mask-text">压缩中…</span>
            </div>

            <!-- 上传中 -->
            <div v-else-if="item.status === 'uploading'" class="icu-mask">
              <ElProgress
                type="circle"
                :percentage="item.progress || 0"
                :width="72"
                :stroke-width="6"
                color="var(--el-color-success)"
              />
            </div>

            <!-- 失败 -->
            <div v-else-if="item.status === 'error'" class="icu-mask is-error">
              <div class="icu-error-text" :title="item.error">
                {{ item.error || '处理失败' }}
              </div>
              <!-- 压缩阶段就失败的没有原始文件可重传，不摆无效按钮 -->
              <ElButton
                v-if="item.file"
                size="small"
                type="primary"
                @click.stop="retry(item)"
              >
                重试
              </ElButton>
            </div>

            <span v-else-if="item.status === 'done'" class="icu-badge">
              <Check class="size-3" />
            </span>

            <!-- 操作 -->
            <div v-if="item.status !== 'uploading'" class="icu-actions">
              <ElButton circle size="small" @click.stop="openPreview(item)">
                <EyeOutlined />
              </ElButton>
              <!-- 查看态（disabled）不摆无效的删图按钮 -->
              <ElButton
                v-if="!disabled"
                circle
                size="small"
                type="danger"
                @click="removeItem(item, $event)"
              >
                <DeleteOutlined />
              </ElButton>
            </div>
          </div>

          <div class="icu-card-info">
            <div class="icu-card-name" :title="item.name">{{ item.name }}</div>
            <div v-if="showCompressInfo" class="icu-card-size">
              <template
                v-if="
                  compress && item.status !== 'compressing' && item.ratio > 0.01
                "
              >
                <s>{{ formatFileSize(item.originalSize, 1) }}</s>
                <b>{{ formatFileSize(item.size, 1) }}</b>
                <i>-{{ Math.round(item.ratio * 100) }}%</i>
              </template>
              <template v-else>{{ formatFileSize(item.size, 1) }}</template>
            </div>
            <div v-if="showCompressInfo && item.width" class="icu-card-dim">
              {{ item.width }}×{{ item.height }} · q{{
                (item.qualityUsed ?? 1).toFixed(2)
              }}
            </div>
          </div>
        </div>

        <!-- 继续添加 -->
        <div v-if="canAdd" class="icu-card is-add" @click="pick">
          <CloudUploadOutlined class="icu-add-icon" />
          <span class="icu-add-text">继续添加</span>
        </div>
      </div>

      <div v-if="showCompressInfo && summary.count > 0" class="icu-summary">
        共 {{ summary.count }} 张：{{ formatFileSize(summary.before) }} →
        {{ formatFileSize(summary.after) }}
        <b v-if="summary.saved > 0">省下 {{ summary.saved }}%</b>
      </div>
    </template>

    <input
      ref="inputRef"
      type="file"
      :accept="acceptString"
      :multiple="multiple"
      :disabled="disabled"
      style="display: none"
      @change="onInputChange"
    />

    <Teleport to="body">
      <ElImageViewer
        v-if="previewVisible"
        :url-list="previewUrls"
        :initial-index="previewIndex"
        :z-index="3000"
        :hide-on-click-modal="true"
        @close="previewVisible = false"
      />
    </Teleport>
  </div>
</template>

<style lang="scss" scoped>
.image-compress-upload {
  width: 100%;

  /*
   * 查看态（disabled）：图片就是数据本身 —— 要看得清、要能点开大图。
   *
   * 原先是整块 `pointer-events: none` + `opacity: .6`：把「点图预览」这个**只读**操作
   * 一起吞掉了（点了没反应），整块还发灰（图片看着就是灰的）。
   * 现在只关「编辑」能力：选图投放区禁掉 + 调淡（加图卡片有 `v-if="canAdd"`、删图按钮有
   * `v-if="!disabled"`，各自在模板里就没了，不用 CSS 兜）；
   * 图片与「眼睛」预览按钮保持原样（openPreview 只挡 compressing/error，与 disabled 无关）。
   */
  &.is-disabled {
    .icu-dropzone {
      pointer-events: none;
      opacity: 0.6;
    }
  }
}

.icu-dropzone {
  display: flex;
  flex-direction: column;
  gap: 6px;
  align-items: center;
  justify-content: center;
  padding: 24px 16px;
  text-align: center;
  cursor: pointer;
  background-color: hsl(var(--background) / 50%);
  border: 1.5px dashed hsl(var(--border));
  border-radius: 8px;
  transition: all 0.2s;

  &:hover,
  &:focus-visible,
  &.is-drag {
    background-color: hsl(var(--primary) / 5%);
    border-color: hsl(var(--primary));
    outline: none;

    .icu-dropzone-icon {
      transform: scale(1.08);
    }
  }

  .icu-dropzone-icon {
    font-size: 32px;
    color: hsl(var(--primary));
    transition: transform 0.2s;
  }

  .icu-dropzone-title {
    font-size: 14px;
    font-weight: 500;
    color: hsl(var(--foreground));
  }
}

.icu-grid {
  display: grid;
  // 96px 起：一屏能多排 2~3 张，9 张图不再把表单行撑成 3 排
  grid-template-columns: repeat(auto-fill, minmax(96px, 1fr));
  gap: 8px;
}

.icu-card {
  position: relative;
  display: flex;
  flex-direction: column;
  overflow: hidden;
  background-color: hsl(var(--background));
  border: 1px solid hsl(var(--border));
  border-radius: 8px;
  transition: all 0.2s;

  &.is-error {
    border-color: hsl(var(--destructive) / 60%);
  }

  &.is-add {
    align-items: center;
    justify-content: center;
    min-height: 110px;
    cursor: pointer;
    border-style: dashed;

    &:hover {
      border-color: hsl(var(--primary));

      .icu-add-icon {
        transform: scale(1.08);
      }
    }

    .icu-add-icon {
      font-size: 22px;
      color: hsl(var(--primary));
      transition: transform 0.2s;
    }

    .icu-add-text {
      margin-top: 6px;
      font-size: 12px;
      color: hsl(var(--muted-foreground));
    }
  }
}

.icu-card-media {
  position: relative;
  height: 88px;
  overflow: hidden;

  &:hover .icu-actions {
    pointer-events: auto;
    opacity: 1;
  }
}

.icu-card-img {
  display: block;
  width: 100%;
  height: 100%;
  cursor: zoom-in;
  object-fit: cover;
  background-color: hsl(var(--muted));

  &.is-blank {
    cursor: default;
  }
}

.icu-card.is-uploading .icu-card-img {
  cursor: default;
}

.icu-mask {
  position: absolute;
  inset: 0;
  z-index: 10;
  display: flex;
  flex-direction: column;
  gap: 8px;
  align-items: center;
  justify-content: center;
  padding: 8px;
  text-align: center;
  background-color: rgb(0 0 0 / 70%);

  &.is-error {
    background-color: rgb(0 0 0 / 82%);
  }

  :deep(.el-progress__text) {
    font-size: 13px !important;
    font-weight: 600;
    color: #fff !important;
  }

  .icu-mask-text {
    font-size: 12px;
    color: #fff;
  }

  .icu-error-text {
    display: -webkit-box;
    overflow: hidden;
    font-size: 12px;
    color: #fff;
    word-break: break-all;
    -webkit-box-orient: vertical;
    -webkit-line-clamp: 3;
  }
}

.icu-spinner {
  width: 18px;
  height: 18px;
  border: 2px solid rgb(255 255 255 / 25%);
  border-top-color: #fff;
  border-radius: 50%;
  animation: icu-spin 0.8s linear infinite;
}

@keyframes icu-spin {
  to {
    transform: rotate(360deg);
  }
}

.icu-badge {
  position: absolute;
  top: 6px;
  left: 6px;
  z-index: 5;
  display: flex;
  align-items: center;
  justify-content: center;
  width: 18px;
  height: 18px;
  font-size: 12px;
  color: #fff;
  background-color: hsl(var(--primary));
  border-radius: 50%;
}

.icu-actions {
  position: absolute;
  top: 50%;
  left: 50%;
  z-index: 6;
  display: flex;
  gap: 8px;
  /* 隐藏时必须一并关掉命中测试，否则点图片中央会误触「删除」 */
  pointer-events: none;
  opacity: 0;
  transform: translate(-50%, -50%);
  transition: opacity 0.2s;
}

/* 触屏没有 hover：按钮常显，否则删除 / 预览永远点不到 */
@media (hover: none) {
  .icu-actions {
    pointer-events: auto;
    opacity: 1;
  }
}

.icu-card-info {
  display: flex;
  flex-direction: column;
  gap: 2px;
  padding: 5px 6px;
  background-color: hsl(var(--background));
}

.icu-card-name {
  overflow: hidden;
  font-size: 12px;
  color: hsl(var(--foreground));
  text-overflow: ellipsis;
  white-space: nowrap;
}

.icu-card-size {
  display: flex;
  gap: 5px;
  align-items: baseline;
  font-size: 11px;
  color: hsl(var(--muted-foreground));

  s {
    opacity: 0.65;
  }

  b {
    font-size: 12px;
    color: var(--el-color-success);
  }

  i {
    padding: 0 3px;
    font-style: normal;
    color: var(--el-color-success);
    background-color: var(--el-color-success-light-9);
    border-radius: 3px;
  }
}

.icu-card-dim {
  font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
  font-size: 10px;
  color: hsl(var(--muted-foreground) / 80%);
}

.icu-summary {
  margin-top: 8px;
  font-size: 12px;
  color: hsl(var(--muted-foreground));

  b {
    margin-left: 4px;
    color: var(--el-color-success);
  }
}
</style>
