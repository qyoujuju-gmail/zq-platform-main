<script setup lang="ts">
import { ref, watch, computed } from 'vue'
import { useI18n } from '@vben/locales'
import { History, RotateCcw, Trash2, Eye, Save, X } from '@vben/icons'
import { ElMessage, ElMessageBox, ElScrollbar, ElSkeleton, ElEmpty, ElButton } from 'element-plus'
import {
  getDocumentVersionsApi,
  createDocumentVersionApi,
  restoreDocumentVersionApi,
  deleteDocumentVersionApi,
} from '#/api/smart-table'
import type { DocumentVersionItem } from '#/api/smart-table'
import dayjs from 'dayjs'
import relativeTime from 'dayjs/plugin/relativeTime'
import 'dayjs/locale/zh-cn'

dayjs.extend(relativeTime)

const props = defineProps<{
  tableId: string
  visible: boolean
}>()

const emit = defineEmits<{
  close: []
  preview: [versionId: string]
  restored: []
}>()

const { t, locale } = useI18n()
const loading = ref(false)
const versions = ref<DocumentVersionItem[]>([])
const total = ref(0)
const page = ref(1)
const pageSize = 20
const savingVersion = ref(false)

const dayjsLocale = computed(() =>
  locale.value === 'zh' || locale.value === 'zh-CN' ? 'zh-cn' : 'en',
)

async function loadVersions(reset = false) {
  if (!props.tableId) return
  if (reset) page.value = 1
  loading.value = true
  try {
    const res = await getDocumentVersionsApi(props.tableId, page.value, pageSize)
    const data = (res as any)?.data ?? res
    versions.value = reset ? (data.items || []) : [...versions.value, ...(data.items || [])]
    total.value = data.total || 0
  } catch (e) {
    console.error('[VersionHistory] load failed', e)
  } finally {
    loading.value = false
  }
}

watch(() => props.visible, (v) => {
  if (v && props.tableId) loadVersions(true)
})

watch(() => props.tableId, () => {
  if (props.visible) loadVersions(true)
})

function loadMore() {
  if (versions.value.length < total.value) {
    page.value++
    loadVersions()
  }
}

async function handleCreateVersion() {
  savingVersion.value = true
  try {
    await createDocumentVersionApi(props.tableId, t('version.manualSnapshot'))
    ElMessage.success(t('version.createSuccess'))
    await loadVersions(true)
  } catch (e) {
    ElMessage.error(t('version.createFailed'))
  } finally {
    savingVersion.value = false
  }
}

async function handleRestore(version: DocumentVersionItem) {
  try {
    await ElMessageBox.confirm(
      t('version.restoreConfirmMsg', { version: version.version }),
      t('version.restoreConfirm'),
      { confirmButtonText: t('common.confirm'), cancelButtonText: t('common.cancel'), type: 'warning' },
    )
    await restoreDocumentVersionApi(props.tableId, version.id)
    ElMessage.success(t('version.restoreSuccess'))
    emit('restored')
    await loadVersions(true)
  } catch (e: any) {
    if (e !== 'cancel' && e?.message !== 'cancel') {
      ElMessage.error(t('version.restoreFailed'))
    }
  }
}

async function handleDelete(version: DocumentVersionItem) {
  try {
    await ElMessageBox.confirm(
      t('version.deleteConfirmMsg'),
      t('version.deleteConfirm'),
      { confirmButtonText: t('common.confirm'), cancelButtonText: t('common.cancel'), type: 'warning' },
    )
    await deleteDocumentVersionApi(version.id)
    ElMessage.success(t('common.deleteSuccess'))
    await loadVersions(true)
  } catch (e: any) {
    if (e !== 'cancel' && e?.message !== 'cancel') {
      ElMessage.error(t('common.deleteFailed'))
    }
  }
}

function handlePreview(version: DocumentVersionItem) {
  emit('preview', version.id)
}

function formatTime(dt?: string) {
  if (!dt) return ''
  return dayjs(dt).locale(dayjsLocale.value).fromNow()
}

function formatSize(bytes: number) {
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`
}
</script>

<template>
  <transition name="version-panel-slide">
    <div v-if="visible" class="version-panel">
      <div class="version-panel__header">
        <div class="version-panel__header-left">
          <History class="w-4 h-4" />
          <span class="version-panel__title">{{ t('version.title') }}</span>
          <span v-if="total > 0" class="version-panel__count">{{ total }}</span>
        </div>
        <div class="version-panel__header-right">
          <button
            class="version-panel__save-btn"
            :disabled="savingVersion"
            @click="handleCreateVersion"
          >
            <Save class="w-3.5 h-3.5" />
            {{ t('version.createSnapshot') }}
          </button>
          <button class="version-panel__close" @click="emit('close')">
            <X class="w-4 h-4" />
          </button>
        </div>
      </div>

      <ElScrollbar class="version-panel__body">
        <template v-if="loading && versions.length === 0">
          <div v-for="i in 5" :key="i" class="version-item version-item--skeleton">
            <ElSkeleton :rows="2" animated />
          </div>
        </template>

        <template v-else-if="versions.length === 0">
          <ElEmpty :description="t('version.empty')" :image-size="80" />
        </template>

        <template v-else>
          <div
            v-for="version in versions"
            :key="version.id"
            class="version-item"
          >
            <div class="version-item__header">
              <span class="version-item__version">v{{ version.version }}</span>
              <span class="version-item__time">{{ formatTime(version.sys_create_datetime) }}</span>
            </div>
            <div v-if="version.change_summary" class="version-item__summary">
              {{ version.change_summary }}
            </div>
            <div class="version-item__footer">
              <div class="version-item__creator">
                <span v-if="version.creator_name" class="version-item__creator-name">
                  {{ version.creator_name }}
                </span>
                <span class="version-item__size">{{ formatSize(version.content_size) }}</span>
              </div>
              <div class="version-item__actions">
                <button class="version-item__action" :title="t('version.preview')" @click="handlePreview(version)">
                  <Eye class="w-3.5 h-3.5" />
                </button>
                <button class="version-item__action" :title="t('version.restore')" @click="handleRestore(version)">
                  <RotateCcw class="w-3.5 h-3.5" />
                </button>
                <button class="version-item__action version-item__action--danger" :title="t('common.delete')" @click="handleDelete(version)">
                  <Trash2 class="w-3.5 h-3.5" />
                </button>
              </div>
            </div>
          </div>

          <div v-if="versions.length < total" class="version-panel__load-more">
            <ElButton text :loading="loading" @click="loadMore">
              {{ t('version.loadMore') }}
            </ElButton>
          </div>
        </template>
      </ElScrollbar>
    </div>
  </transition>
</template>

<style scoped>
.version-panel {
  width: 320px;
  min-width: 320px;
  display: flex;
  flex-direction: column;
  border-left: 1px solid var(--el-border-color-lighter);
  background: var(--zq-bg-primary);
  overflow: hidden;
}

.version-panel__header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 12px 14px;
  border-bottom: 1px solid var(--el-border-color-lighter);
  flex-shrink: 0;
}

.version-panel__header-left {
  display: flex;
  align-items: center;
  gap: 6px;
  color: var(--zq-text-primary);
}

.version-panel__title {
  font-size: 14px;
  font-weight: 600;
}

.version-panel__count {
  font-size: 11px;
  color: var(--zq-text-tertiary);
  background: var(--el-fill-color);
  padding: 1px 6px;
  border-radius: 10px;
}

.version-panel__header-right {
  display: flex;
  align-items: center;
  gap: 4px;
}

.version-panel__save-btn {
  display: flex;
  align-items: center;
  gap: 4px;
  padding: 4px 10px;
  font-size: 12px;
  color: var(--el-color-primary);
  background: var(--el-color-primary-light-9);
  border: 1px solid var(--el-color-primary-light-5);
  border-radius: 4px;
  cursor: pointer;
  transition: all 0.15s;
}

.version-panel__save-btn:hover:not(:disabled) {
  background: var(--el-color-primary-light-7);
}

.version-panel__save-btn:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.version-panel__close {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 28px;
  height: 28px;
  border-radius: 6px;
  border: none;
  background: transparent;
  color: var(--zq-text-tertiary);
  cursor: pointer;
  transition: all 0.15s;
}

.version-panel__close:hover {
  background: var(--el-fill-color-light);
  color: var(--zq-text-secondary);
}

.version-panel__body {
  flex: 1;
  overflow: hidden;
}

.version-item {
  padding: 12px 14px;
  border-bottom: 1px solid var(--el-border-color-extra-light);
  transition: background 0.15s;
}

.version-item:hover {
  background: var(--el-fill-color-light);
}

.version-item--skeleton {
  padding: 16px 14px;
}

.version-item__header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 4px;
}

.version-item__version {
  font-size: 13px;
  font-weight: 600;
  color: var(--zq-text-primary);
}

.version-item__time {
  font-size: 12px;
  color: var(--zq-text-tertiary);
}

.version-item__summary {
  font-size: 12px;
  color: var(--zq-text-secondary);
  margin-bottom: 6px;
  line-height: 1.4;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.version-item__footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.version-item__creator {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 12px;
  color: var(--zq-text-tertiary);
}

.version-item__creator-name {
  color: var(--zq-text-secondary);
}

.version-item__size {
  color: var(--zq-text-placeholder);
}

.version-item__actions {
  display: flex;
  align-items: center;
  gap: 2px;
  opacity: 0;
  transition: opacity 0.15s;
}

.version-item:hover .version-item__actions {
  opacity: 1;
}

.version-item__action {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 26px;
  height: 26px;
  border-radius: 4px;
  border: none;
  background: transparent;
  color: var(--zq-text-secondary);
  cursor: pointer;
  transition: all 0.15s;
}

.version-item__action:hover {
  background: var(--el-fill-color);
  color: var(--el-color-primary);
}

.version-item__action--danger:hover {
  color: var(--el-color-danger);
}

.version-panel__load-more {
  display: flex;
  justify-content: center;
  padding: 12px;
}

/* Slide transition */
.version-panel-slide-enter-active,
.version-panel-slide-leave-active {
  transition: all 0.25s ease;
  overflow: hidden;
}

.version-panel-slide-enter-from,
.version-panel-slide-leave-to {
  width: 0;
  min-width: 0;
  opacity: 0;
}
</style>
