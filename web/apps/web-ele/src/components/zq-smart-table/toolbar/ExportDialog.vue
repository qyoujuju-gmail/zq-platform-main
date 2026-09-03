<script setup lang="ts">
import { ref, onUnmounted, computed } from 'vue'
import { useI18n } from '@vben/locales'
import { useAccessStore } from '@vben/stores'
import { ElButton, ElCheckbox, ElMessage, ElProgress } from 'element-plus'
import { Download, CircleCheckFilled, CircleCloseFilled } from '@element-plus/icons-vue'
import ZqDrawer from '#/components/zq-drawer/zq-drawer.vue'
import { useTableStore } from '#/store/zq-smart-table'
import {
  createExportTaskApi,
  getExportTaskApi,
  getExportTaskDownloadUrl,
} from '#/api/smart-table'

const { t } = useI18n()
const tableStore = useTableStore()

const emit = defineEmits<{
  (e: 'update:visible', val: boolean): void
}>()

const props = defineProps<{
  visible: boolean
}>()

const includeAttachments = ref(true)
const taskId = ref<string | null>(null)
const taskStatus = ref<'idle' | 'pending' | 'running' | 'done' | 'fail'>('idle')
const taskProgress = ref(0)
const fileList = ref<Array<{ name: string; size: number; download_url: string }>>([])
const taskError = ref('')

let pollTimer: ReturnType<typeof setInterval> | null = null
let isExporting = false

const statusText = computed(() => {
  if (taskStatus.value === 'pending') return t('toolbar.exportTaskPending')
  if (taskStatus.value === 'running') return t('toolbar.exportTaskRunning', { progress: taskProgress.value })
  return ''
})

function resetState() {
  taskId.value = null
  taskStatus.value = 'idle'
  taskProgress.value = 0
  fileList.value = []
  taskError.value = ''
  isExporting = false
  stopPolling()
}

function stopPolling() {
  if (pollTimer) {
    clearInterval(pollTimer)
    pollTimer = null
  }
}

onUnmounted(stopPolling)

async function handleStartExport() {
  const table = tableStore.activeTable
  if (!table) return
  isExporting = true
  taskStatus.value = 'pending'
  try {
    const res = await createExportTaskApi(table.id, includeAttachments.value)
    taskId.value = res.task_id
    taskStatus.value = 'running'
    startPolling(res.task_id)
  } catch (error: any) {
    console.error('[ExportDialog] start export failed', error)
    ElMessage.error(t('toolbar.exportTaskStartError'))
    taskStatus.value = 'fail'
    taskError.value = error?.message || ''
    isExporting = false
  }
}

function startPolling(id: string) {
  pollTimer = setInterval(async () => {
    try {
      const res = await getExportTaskApi(id)
      taskProgress.value = res.progress
      fileList.value = (res.file_list || []).map((f: any) => ({
        name: f.name || '',
        size: f.size || 0,
        download_url: f.download_url || '',
      }))
      if (res.status === 'done') {
        taskStatus.value = 'done'
        taskProgress.value = 100
        stopPolling()
        isExporting = false
        // 任务完成后自动触发下载，让浏览器下载管理器捕获文件
        setTimeout(() => triggerAutoDownload(), 500)
      } else if (res.status === 'fail') {
        taskStatus.value = 'fail'
        taskError.value = res.error || ''
        stopPolling()
        isExporting = false
      } else if (res.status === 'running') {
        taskStatus.value = 'running'
      }
    } catch (error) {
      console.warn('[ExportDialog] poll failed', error)
    }
  }, 2000)
}

function handleDownload(index: number) {
  if (!taskId.value) return
  const file = fileList.value[index]
  if (!file) return
  const accessStore = useAccessStore()
  let url = getExportTaskDownloadUrl(taskId.value, index)
  // 追加 token 以通过 auth 中间件的 query token 校验
  if (accessStore.accessToken) {
    url += `?token=${encodeURIComponent(accessStore.accessToken)}`
  }
  const a = document.createElement('a')
  a.href = url
  a.download = file.name
  a.click()
}

async function handleDownloadAll() {
  for (let i = 0; i < fileList.value.length; i++) {
    handleDownload(i)
    await new Promise((r) => setTimeout(r, 500))
  }
}

/** 任务完成后自动触发所有文件下载，让浏览器下载管理器捕获 */
function triggerAutoDownload() {
  // 使用小延时逐个触发，浏览器会合并为批量下载
  for (let i = 0; i < fileList.value.length; i++) {
    setTimeout(() => handleDownload(i), i * 300)
  }
}

function formatSize(bytes: number): string {
  if (!bytes) return '0 B'
  const units = ['B', 'KB', 'MB', 'GB']
  let i = 0
  let size = bytes
  while (size >= 1024 && i < units.length - 1) {
    size /= 1024
    i++
  }
  return `${size.toFixed(1)} ${units[i]}`
}

function handleClose() {
  if (isExporting) return
  resetState()
  emit('update:visible', false)
}
</script>

<template>
  <ZqDrawer
    :model-value="props.visible"
    :title="t('toolbar.exportAsyncTitle')"
    :width="460"
    @update:model-value="(val: boolean) => { if (!isExporting) emit('update:visible', val) }"
    @close="handleClose"
  >
    <!-- idle: show options -->
    <div v-if="taskStatus === 'idle'" class="export-options">
      <div class="option-item">
        <el-checkbox v-model="includeAttachments">
          {{ t('toolbar.exportIncludeAttachments') }}
        </el-checkbox>
        <p class="option-hint">{{ t('toolbar.exportAttachPackaging') }}</p>
      </div>
    </div>

    <!-- running: show progress -->
    <div v-else-if="taskStatus === 'pending' || taskStatus === 'running'" class="export-progress">
      <el-progress
        :percentage="taskProgress"
        :stroke-width="12"
        :text-inside="true"
      />
      <p class="progress-label">{{ statusText }}</p>
    </div>

    <!-- done: show files -->
    <div v-else-if="taskStatus === 'done'" class="export-done">
      <div class="done-icon">
        <el-icon :size="48" color="#67c23a"><CircleCheckFilled /></el-icon>
      </div>
      <p class="done-label">{{ t('toolbar.exportTaskDone') }}</p>
      <div v-if="fileList.length" class="file-list">
        <div
          v-for="(file, idx) in fileList"
          :key="idx"
          class="file-item"
          @click="handleDownload(idx)"
        >
          <el-icon class="file-icon"><Download /></el-icon>
          <span class="file-name">{{ file.name }}</span>
          <span class="file-size">{{ formatSize(file.size) }}</span>
        </div>
      </div>
    </div>

    <!-- fail: show error -->
    <div v-else-if="taskStatus === 'fail'" class="export-fail">
      <div class="fail-icon">
        <el-icon :size="48" color="#f56c6c"><CircleCloseFilled /></el-icon>
      </div>
      <p class="fail-label">{{ t('toolbar.exportTaskFail') }}</p>
      <p v-if="taskError" class="fail-msg">{{ taskError }}</p>
    </div>

    <!-- footer slot must be direct child of ZqDrawer -->
    <template #footer>
      <div v-if="taskStatus === 'idle'" class="footer-buttons">
        <el-button @click="handleClose">{{ t('common.cancel') }}</el-button>
        <el-button type="primary" :loading="isExporting" @click="handleStartExport">
          {{ t('common.export') }}
        </el-button>
      </div>
      <div v-else-if="taskStatus === 'done'" class="footer-buttons">
        <el-button v-if="fileList.length > 1" @click="handleDownloadAll">
          {{ t('toolbar.exportDownloadAll') }}
        </el-button>
        <el-button type="primary" @click="handleClose">
          {{ t('common.close') }}
        </el-button>
      </div>
      <div v-else-if="taskStatus === 'fail'" class="footer-buttons">
        <el-button @click="resetState">{{ t('toolbar.retry') }}</el-button>
        <el-button @click="handleClose">{{ t('common.close') }}</el-button>
      </div>
    </template>
  </ZqDrawer>
</template>

<style scoped>
.export-options {
  padding: 8px 0;
}
.option-item {
  margin-bottom: 16px;
}
.option-hint {
  margin: 6px 0 0 24px;
  font-size: 12px;
  color: var(--el-text-color-secondary);
}
.export-progress {
  padding: 40px 20px;
  text-align: center;
}
.progress-label {
  margin-top: 16px;
  font-size: 14px;
  color: var(--el-text-color-secondary);
}
.export-done {
  text-align: center;
  padding: 16px 0;
}
.done-icon {
  margin-bottom: 8px;
}
.done-label {
  font-size: 16px;
  font-weight: 500;
  margin-bottom: 16px;
}
.file-list {
  text-align: left;
  margin: 0 8px;
  max-height: 300px;
  overflow-y: auto;
}
.file-item {
  display: flex;
  align-items: center;
  padding: 8px 12px;
  border-radius: 6px;
  cursor: pointer;
  transition: background 0.15s;
}
.file-item:hover {
  background: var(--el-fill-color-light);
}
.file-icon {
  margin-right: 8px;
  flex-shrink: 0;
}
.file-name {
  flex: 1;
  font-size: 13px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.file-size {
  margin-left: 8px;
  font-size: 12px;
  color: var(--el-text-color-secondary);
  flex-shrink: 0;
}
.export-fail {
  text-align: center;
  padding: 24px 0;
}
.fail-icon {
  margin-bottom: 8px;
}
.fail-label {
  font-size: 16px;
  font-weight: 500;
}
.fail-msg {
  margin-top: 8px;
  font-size: 13px;
  color: var(--el-text-color-secondary);
}
.footer-buttons {
  display: flex;
  justify-content: flex-end;
  gap: 8px;
}
</style>
