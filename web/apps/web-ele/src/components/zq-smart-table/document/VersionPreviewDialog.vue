<script setup lang="ts">
import { ref, watch, computed } from 'vue'
import { useI18n } from '@vben/locales'
import { ElDialog, ElButton, ElMessage, ElMessageBox } from 'element-plus'
import { RotateCcw } from '@vben/icons'
import { ZqEditor } from '#/components/zq-editor'
import { getDocumentVersionDetailApi, restoreDocumentVersionApi } from '#/api/smart-table'
import type { DocumentVersionDetail } from '#/api/smart-table'
import type { JSONContent } from '@tiptap/vue-3'
import dayjs from 'dayjs'

const props = defineProps<{
  modelValue: boolean
  versionId: string
  tableId: string
}>()

const emit = defineEmits<{
  'update:modelValue': [value: boolean]
  restored: []
}>()

const { t } = useI18n()
const loading = ref(false)
const versionDetail = ref<DocumentVersionDetail | null>(null)

const dialogVisible = computed({
  get: () => props.modelValue,
  set: (v) => emit('update:modelValue', v),
})

watch(() => props.modelValue, async (v) => {
  if (v && props.versionId) {
    loading.value = true
    try {
      const res = await getDocumentVersionDetailApi(props.versionId)
      versionDetail.value = (res as any)?.data ?? res
    } catch (e) {
      console.error('[VersionPreview] load failed', e)
    } finally {
      loading.value = false
    }
  } else {
    versionDetail.value = null
  }
})

async function handleRestore() {
  if (!versionDetail.value) return
  try {
    await ElMessageBox.confirm(
      t('version.restoreConfirmMsg', { version: versionDetail.value.version }),
      t('version.restoreConfirm'),
      { confirmButtonText: t('common.confirm'), cancelButtonText: t('common.cancel'), type: 'warning' },
    )
    await restoreDocumentVersionApi(props.tableId, versionDetail.value.id)
    ElMessage.success(t('version.restoreSuccess'))
    dialogVisible.value = false
    emit('restored')
  } catch (e: any) {
    if (e !== 'cancel' && e?.message !== 'cancel') {
      ElMessage.error(t('version.restoreFailed'))
    }
  }
}
</script>

<template>
  <ElDialog
    v-model="dialogVisible"
    :title="`${t('version.preview')} - v${versionDetail?.version ?? ''}`"
    width="900px"
    :close-on-click-modal="false"
    destroy-on-close
    class="version-preview-dialog"
  >
    <div v-loading="loading" class="version-preview__content">
      <template v-if="versionDetail && !loading">
        <div class="version-preview__meta">
          <span v-if="versionDetail.creator_name" class="version-preview__creator">
            {{ versionDetail.creator_name }}
          </span>
          <span class="version-preview__time">
            {{ versionDetail.sys_create_datetime ? dayjs(versionDetail.sys_create_datetime).format('YYYY-MM-DD HH:mm:ss') : '' }}
          </span>
          <span v-if="versionDetail.change_summary" class="version-preview__summary">
            {{ versionDetail.change_summary }}
          </span>
        </div>
        <div class="version-preview__editor">
          <ZqEditor
            :model-value="versionDetail.content as JSONContent"
            mode="full"
            :readonly="true"
          />
        </div>
      </template>
    </div>
    <template #footer>
      <ElButton @click="dialogVisible = false">{{ t('common.cancel') }}</ElButton>
      <ElButton type="primary" :icon="RotateCcw" @click="handleRestore">
        {{ t('version.restore') }}
      </ElButton>
    </template>
  </ElDialog>
</template>

<style scoped>
.version-preview__content {
  min-height: 400px;
  max-height: 65vh;
  overflow-y: auto;
}

.version-preview__meta {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 12px;
  margin-bottom: 12px;
  background: var(--el-fill-color-light);
  border-radius: 6px;
  font-size: 13px;
}

.version-preview__creator {
  font-weight: 500;
  color: var(--zq-text-secondary);
}

.version-preview__time {
  color: var(--zq-text-tertiary);
}

.version-preview__summary {
  color: var(--zq-text-secondary);
  font-style: italic;
}

.version-preview__editor {
  border: 1px solid var(--el-border-color-lighter);
  border-radius: 6px;
  overflow: hidden;
}
</style>
