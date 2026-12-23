<script setup lang="ts">
import { ZqDialog } from '#/components/zq-dialog';
import { computed, onMounted, ref, watch } from 'vue';

import { $t } from '@vben/locales';

import { AlertCircle } from '@vben/icons';

import { ElButton, ElMessage, ElMessageBox, ElProgress } from 'element-plus';

import {
  downloadBlob,
  getImportExportConfigApi,
} from '#/api/online-dev/form-data-api';
import { requestClient } from '#/api/request';

interface Props {
  modelValue: boolean;
  formCode: string;
  exportConfig: null | {
    exportAsZip?: boolean;
    includeImages?: boolean;
    includeSubTables: boolean;
    queryParams: Record<string, any>;
    selectedFields: string[];
  };
}

interface Emits {
  (e: 'update:modelValue', value: boolean): void;
  (e: 'completed'): void;
  (e: 'error', error: Error): void;
}

const props = defineProps<Props>();
const emit = defineEmits<Emits>();

const visible = computed({
  get: () => props.modelValue,
  set: (value) => emit('update:modelValue', value),
});

type ExportStatus = 'completed' | 'error' | 'exporting' | 'idle';
type ExportStage = 'generating' | 'packing_files' | 'querying';

const status = ref<ExportStatus>('idle');
const stage = ref<ExportStage>('querying');
const processed = ref(0);
const total = ref(0);
const percent = ref(0);
const errorMessage = ref('');
const fileId = ref('');
const downloadFilename = ref('');
// 导图片时的多卷 zip 清单（每卷一个 fileId），见本地补丁 §072/§071
const volumeFiles = ref<Array<{ fileId: string; part: number }>>([]);

const maxRows = ref(0);

onMounted(async () => {
  try {
    const config = await getImportExportConfigApi();
    maxRows.value = config.maxRows;
  } catch {
    maxRows.value = 0;
  }
});

const maxRowsText = computed(() => {
  if (!maxRows.value) return '';
  if (maxRows.value >= 10000) {
    return `${Math.floor(maxRows.value / 10000)}`;
  }
  return `${maxRows.value}`;
});

const statusText = computed(() => {
  switch (status.value) {
    case 'completed': {
      return $t('common.exportCompleted', [total.value]);
    }
    case 'error': {
      return $t('common.exportFailed');
    }
    case 'exporting': {
      if (stage.value === 'packing_files') {
        return $t('common.exportPackingFiles');
      }
      if (stage.value === 'generating') {
        return props.exportConfig?.exportAsZip
          ? $t('common.exportGeneratingZip')
          : $t('common.exportGeneratingExcel');
      }
      if (total.value > 0) {
        return $t('common.exportQuerying', [processed.value, total.value]);
      }
      return $t('common.exportPreparing');
    }
    default: {
      return $t('common.exportReady');
    }
  }
});

const progressStatus = computed(() => {
  switch (status.value) {
    case 'completed': {
      return 'success';
    }
    case 'error': {
      return 'exception';
    }
    default: {
      return undefined;
    }
  }
});

let currentAbort: (() => void) | null = null;
/** 用户关闭/取消后，忽略后续 download 完成，避免误发 completed */
let exportDismissed = false;

function resetState() {
  currentAbort = null;
  exportDismissed = true;
  status.value = 'idle';
  stage.value = 'querying';
  processed.value = 0;
  total.value = 0;
  percent.value = 0;
  errorMessage.value = '';
  fileId.value = '';
  downloadFilename.value = '';
  volumeFiles.value = [];
}

async function startExport() {
  if (!props.exportConfig) return;

  exportDismissed = false;
  status.value = 'exporting';
  stage.value = 'querying';
  processed.value = 0;
  total.value = 0;
  percent.value = 0;
  errorMessage.value = '';
  fileId.value = '';
  downloadFilename.value = '';
  volumeFiles.value = [];

  let sseBuffer = '';
  let pendingEvent = '';
  let pendingData = '';

  function flushPending() {
    if (pendingEvent && pendingData) {
      handleSSEEvent(pendingEvent, pendingData);
    }
    pendingEvent = '';
    pendingData = '';
  }

  function parseSseLines(text: string) {
    const lines = text.split('\n');
    for (const line of lines) {
      if (line.startsWith('event: ')) {
        if (pendingEvent && pendingData) {
          flushPending();
        }
        pendingEvent = line.slice(7).trim();
      } else if (line.startsWith('data: ')) {
        pendingData = line.slice(6);
      } else if (line.trim() === '') {
        flushPending();
      }
    }
  }

  const controller = new AbortController();
  currentAbort = () => controller.abort();

  try {
    await requestClient.postSSE(
      `/api/online_dev/form-data/${props.formCode}/export/sse`,
      {
        selectedFields: props.exportConfig.selectedFields,
        includeSubTables: props.exportConfig.includeSubTables,
        exportAsZip: !!props.exportConfig.exportAsZip,
        includeImages: !!props.exportConfig.includeImages,
        queryParams: props.exportConfig.queryParams,
      },
      {
        signal: controller.signal,
        headers: {
          'Content-Type': 'application/json',
        },
        onMessage(content: string) {
          sseBuffer += content;
          const lastDoubleNewline = sseBuffer.lastIndexOf('\n\n');
          if (lastDoubleNewline !== -1) {
            const completePart = sseBuffer.slice(0, lastDoubleNewline + 2);
            sseBuffer = sseBuffer.slice(lastDoubleNewline + 2);
            parseSseLines(completePart);
          }
        },
        onEnd() {
          if (sseBuffer.trim()) {
            parseSseLines(sseBuffer);
            flushPending();
          }
          sseBuffer = '';
        },
      },
    );
  } catch (error: any) {
    // 用户主动取消时由 close 流程发出 cancel，避免重复 reject
    if (
      error?.name === 'AbortError' ||
      controller.signal.aborted ||
      (status.value as ExportStatus) === 'completed'
    ) {
      return;
    }
    status.value = 'error';
    errorMessage.value = error?.message || $t('common.exportFailed');
    emit(
      'error',
      error instanceof Error
        ? error
        : new Error(errorMessage.value),
    );
  }
}

function handleSSEEvent(event: string, dataStr: string) {
  try {
    const data = JSON.parse(dataStr);

    switch (event) {
      case 'completed': {
        fileId.value = data.fileId || '';
        // 导图片时是多卷：每卷一个 zip，逐个下载（本地补丁 §072）
        volumeFiles.value = Array.isArray(data.fileIds) ? data.fileIds : [];
        downloadFilename.value =
          data.filename ||
          `${props.formCode}_export${data.format === 'zip' ? '.zip' : '.xlsx'}`;
        percent.value = 100;
        // 下载完成前保持 exporting，避免提前 afterClickSuccess，并允许关闭时取消
        void finalizeExportDownload();
        break;
      }
      case 'error': {
        status.value = 'error';
        errorMessage.value = data.message || $t('common.exportFailed');
        emit('error', new Error(errorMessage.value));
        break;
      }
      case 'progress': {
        processed.value = data.processed || 0;
        total.value = data.total || 0;
        percent.value = data.percent || 0;
        if (data.stage) {
          stage.value = data.stage;
        }
        break;
      }
    }
  } catch {
    // ignore parse errors
  }
}

async function finalizeExportDownload() {
  try {
    // 多卷优先（导图片时后端逐卷交付 zip）；没有多卷就回落到单文件老路径
    const parts =
      volumeFiles.value.length > 0
        ? volumeFiles.value.map((v) => ({ fileId: v.fileId, part: v.part }))
        : fileId.value
          ? [{ fileId: fileId.value, part: 0 }]
          : [];
    if (parts.length === 0) {
      throw new Error($t('common.fileDownloadFailed'));
    }
    const multiple = parts.length > 1;
    const ext = props.exportConfig?.includeImages ? 'zip' : 'xlsx';

    for (const [index, part] of parts.entries()) {
      const blob = await requestClient.download<Blob>(
        `/api/online_dev/form-data/${props.formCode}/export/download/${part.fileId}`,
        // 大 ZIP 下载可能超过默认 60s
        { timeout: 0 },
      );
      if (exportDismissed) return;
      downloadBlob(
        blob,
        multiple
          ? `${props.formCode}_export_p${part.part}.${ext}`
          : downloadFilename.value || `${props.formCode}_export.xlsx`,
      );
      // 连点多个下载浏览器可能只落第一个，给点间隔
      if (index < parts.length - 1) {
        await new Promise((resolve) => setTimeout(resolve, 400));
      }
    }
    if (exportDismissed) return;
    ElMessage.success($t('common.exportSuccess'));
    status.value = 'completed';
    emit('completed');
  } catch (error: any) {
    // 用户已关闭/取消：由 close 流程发 cancel，这里不再重复 reject
    if (
      exportDismissed ||
      error?.name === 'AbortError' ||
      (status.value as ExportStatus) === 'idle'
    ) {
      return;
    }
    status.value = 'error';
    errorMessage.value =
      error?.message || $t('common.fileDownloadFailed');
    ElMessage.error(errorMessage.value);
    emit(
      'error',
      error instanceof Error ? error : new Error(errorMessage.value),
    );
  }
}

const isExporting = computed(() => status.value === 'exporting');

function abortCurrentTask() {
  if (currentAbort) {
    currentAbort();
    currentAbort = null;
  }
}

function cancelExportAndClose(done?: () => void) {
  exportDismissed = true;
  abortCurrentTask();
  emit('error', new Error('cancel'));
  resetState();
  if (done) {
    done();
  } else {
    visible.value = false;
  }
}

function handleBeforeClose(done: () => void) {
  if (isExporting.value) {
    ElMessageBox.confirm(
      $t('common.closeConfirmMessage'),
      $t('common.closeConfirmTitle'),
      { type: 'warning' },
    ).then(() => {
      cancelExportAndClose(done);
    }).catch(() => {});
  } else {
    resetState();
    done();
  }
}

function handleClose() {
  if (isExporting.value) {
    ElMessageBox.confirm(
      $t('common.closeConfirmMessage'),
      $t('common.closeConfirmTitle'),
      { type: 'warning' },
    ).then(() => {
      cancelExportAndClose();
    }).catch(() => {});
  } else {
    resetState();
    visible.value = false;
  }
}

watch(
  () => props.modelValue,
  (val) => {
    if (val && props.exportConfig) {
      startExport();
    } else if (!val) {
      resetState();
    }
  },
);
</script>

<template>
  <ZqDialog
    v-model="visible"
    :title="$t('common.exportData')"
    width="480px"
    :show-footer="status === 'completed' || status === 'error'"
    :before-close="handleBeforeClose"
    :showFullscreenButton="false"
  >
    <div class="export-progress">
      <div class="progress-info">
        <div class="status-text">{{ statusText }}</div>
        <div v-if="errorMessage" class="error-text">{{ errorMessage }}</div>
      </div>

      <ElProgress
        :percentage="percent"
        :status="progressStatus"
        :stroke-width="16"
        :text-inside="true"
        class="progress-bar"
      />

      <div v-if="total > 0" class="detail-text">
        <span>{{ processed }} / {{ total }} {{ $t('common.records') }}</span>
        <span v-if="status === 'exporting'" class="processing-hint">
          {{
            stage === 'generating'
              ? $t('common.exportGeneratingExcelShort')
              : $t('common.querying')
          }}
        </span>
      </div>

      <div v-if="maxRows > 0" class="max-rows-hint">
        <AlertCircle class="hint-icon" />
        <span>{{ $t('common.maxExportRows', [maxRowsText]) }}</span>
      </div>
    </div>

    <template #footer>
      <div class="dialog-footer">
        <ElButton v-if="status === 'error'" type="primary" @click="startExport">
          {{ $t('common.retryExport') }}
        </ElButton>
        <!--        <ElButton-->
        <!--          v-if="status === 'completed'"-->
        <!--          type="primary"-->
        <!--          @click="handleDownload"-->
        <!--        >-->
        <!--          再次下载-->
        <!--        </ElButton>-->
        <ElButton @click="handleClose">{{ $t('common.close') }}</ElButton>
      </div>
    </template>
  </ZqDialog>
</template>

<style scoped lang="scss">
.export-progress {
  padding: 16px 0;

  .progress-info {
    margin-bottom: 20px;
    text-align: center;

    .status-text {
      font-size: 15px;
      font-weight: 500;
      color: var(--el-text-color-primary);
    }

    .error-text {
      margin-top: 8px;
      font-size: 13px;
      color: var(--el-color-danger);
    }
  }

  .progress-bar {
    margin-bottom: 12px;
  }

  .detail-text {
    display: flex;
    align-items: center;
    justify-content: space-between;
    font-size: 13px;
    color: var(--el-text-color-secondary);

    .processing-hint {
      animation: blink 1.2s ease-in-out infinite;
    }
  }

  .max-rows-hint {
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 4px;
    margin-top: 12px;
    font-size: 12px;
    color: var(--el-color-warning);

    .hint-icon {
      width: 14px;
      height: 14px;
      flex-shrink: 0;
    }
  }
}

.dialog-footer {
  display: flex;
  justify-content: flex-end;
  gap: 8px;
}

@keyframes blink {
  0%,
  100% {
    opacity: 1;
  }

  50% {
    opacity: 0.4;
  }
}
</style>
