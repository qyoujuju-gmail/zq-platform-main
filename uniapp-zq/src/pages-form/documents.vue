<template>
  <view class="page" :style="themeVars">
    <zq-navbar :title="pageTitle" show-back />

    <view v-if="loading" class="page-loading">
      <zq-loading
        type="zq"
        vertical
        :text="generating ? t('form.generatingDocuments') : t('common.loading')"
      />
    </view>

    <template v-else-if="documents.length">
      <scroll-view class="page-scroll" scroll-y :style="{ height: scrollHeight }">
        <view class="doc-list">
          <view
            v-for="doc in documents"
            :key="doc.id"
            class="doc-card"
            @click="handlePreview(doc)"
          >
            <view class="doc-card__icon">
              <zq-icon name="file-text" :size="28" color="var(--color-primary)" />
            </view>
            <view class="doc-card__content">
              <text class="doc-card__name">{{ doc.document_name || doc.template_name }}</text>
              <text v-if="doc.document_no" class="doc-card__no">
                {{ t('form.documentNo') }}: {{ doc.document_no }}
              </text>
              <text v-else-if="doc.template_name" class="doc-card__no">{{ doc.template_name }}</text>
              <text class="doc-card__time">{{ formatTime(doc.sys_create_datetime) }}</text>
            </view>
            <view class="doc-card__actions">
              <view class="doc-card__action" @click.stop="handleDownload(doc)">
                <zq-icon name="download" :size="20" color="var(--color-primary)" />
              </view>
            </view>
          </view>
        </view>
      </scroll-view>

      <view v-if="activeTemplates.length" class="page-footer">
        <zq-button type="primary" block :loading="generating" @click="handleRegenerate">
          {{ t('form.regenerateDocuments') }}
        </zq-button>
      </view>
    </template>

    <view v-else class="page-empty">
      <zq-empty :description="emptyDescription" />
      <view v-if="activeTemplates.length && !generating" class="page-empty__action">
        <zq-button type="primary" @click="handleRegenerate">{{ t('form.generateDocuments') }}</zq-button>
      </view>
    </view>
  </view>
</template>

<script setup>
import { ref, computed } from 'vue'
import { onLoad } from '@dcloudio/uni-app'
import { useI18n } from 'vue-i18n'
import { useTheme } from '@/composables/useTheme'
import { getContentHeightCSS } from '@/utils/platform'
import {
  getTemplatesByFormCodeApi,
  generateDocumentApi,
  getDocumentListApi,
} from '@/api/document-generator'
import { getFileUrl } from '@/composables/useFileUrl'

const { t } = useI18n()
const { themeVars } = useTheme()

const formCode = ref('')
const formDataId = ref('')
const templateIdFilter = ref([])
const autoRefresh = ref(true)

const loading = ref(true)
const generating = ref(false)
const documents = ref([])
const allTemplates = ref([])

const scrollHeight = getContentHeightCSS(true, false, false, 56)

const activeTemplates = computed(() => {
  const ids = templateIdFilter.value.filter(Boolean)
  if (!ids.length) return allTemplates.value
  const idSet = new Set(ids)
  return allTemplates.value.filter((tpl) => idSet.has(tpl.id))
})

const pageTitle = computed(() => t('form.generateDocumentTitle'))

const emptyDescription = computed(() => {
  if (!allTemplates.value.length) return t('form.noDocumentTemplates')
  if (!activeTemplates.value.length) return t('form.noDocumentTemplatesSelected')
  return t('form.noDocuments')
})

function filterDocumentsByTemplateIds(items) {
  const ids = templateIdFilter.value.filter(Boolean)
  if (!ids.length) return items
  const idSet = new Set(ids)
  return items.filter((d) => idSet.has(d.template_id))
}

async function loadTemplates() {
  if (!formCode.value) {
    allTemplates.value = []
    return
  }
  try {
    allTemplates.value = (await getTemplatesByFormCodeApi(formCode.value)) || []
  } catch (e) {
    console.error('加载单据模板失败:', e)
    allTemplates.value = []
  }
}

async function loadDocuments() {
  if (!formDataId.value) {
    documents.value = []
    return
  }
  try {
    const result = await getDocumentListApi({ formDataId: formDataId.value })
    const items = result?.items || result || []
    documents.value = filterDocumentsByTemplateIds(Array.isArray(items) ? items : [])
  } catch (e) {
    console.error('加载单据列表失败:', e)
    documents.value = []
  }
}

async function generateForTemplates(templates) {
  if (!templates.length || !formDataId.value) return

  generating.value = true
  const generated = []
  try {
    for (const template of templates) {
      try {
        const doc = await generateDocumentApi({
          template_id: template.id,
          form_data_id: formDataId.value,
        })
        if (doc) generated.push(doc)
      } catch (err) {
        console.error(`生成单据失败 [${template.name}]:`, err)
      }
    }
    if (generated.length) {
      documents.value = filterDocumentsByTemplateIds(generated)
      uni.showToast({ title: t('form.generateDocumentsSuccess'), icon: 'success' })
    } else {
      uni.showToast({ title: t('form.generateDocumentsFailed'), icon: 'none' })
    }
  } finally {
    generating.value = false
  }
}

async function handleRegenerate() {
  if (!activeTemplates.value.length) {
    uni.showToast({ title: t('form.noDocumentTemplates'), icon: 'none' })
    return
  }
  await generateForTemplates(activeTemplates.value)
}

async function handlePreview(doc) {
  if (!doc.file_id) {
    uni.showToast({ title: t('form.openDocumentFailed'), icon: 'none' })
    return
  }

  try {
    const url = await getFileUrl(doc.file_id)
    if (!url) {
      uni.showToast({ title: t('form.openDocumentFailed'), icon: 'none' })
      return
    }

    // #ifdef H5
    window.open(url, '_blank')
    // #endif

    // #ifdef MP-WEIXIN
    uni.showLoading({ title: t('common.loading') })
    uni.downloadFile({
      url,
      success: (res) => {
        if (res.statusCode === 200) {
          uni.openDocument({
            filePath: res.tempFilePath,
            fileType: 'pdf',
            fail: () => {
              uni.showToast({ title: t('form.openDocumentFailed'), icon: 'none' })
            },
          })
        } else {
          uni.showToast({ title: t('form.openDocumentFailed'), icon: 'none' })
        }
      },
      fail: () => {
        uni.showToast({ title: t('form.openDocumentFailed'), icon: 'none' })
      },
      complete: () => uni.hideLoading(),
    })
    // #endif

    // #ifdef APP-PLUS
    uni.showLoading({ title: t('common.loading') })
    uni.downloadFile({
      url,
      success: (res) => {
        if (res.statusCode === 200) {
          uni.openDocument({
            filePath: res.tempFilePath,
            fail: () => {
              uni.showToast({ title: t('form.openDocumentFailed'), icon: 'none' })
            },
          })
        } else {
          uni.showToast({ title: t('form.openDocumentFailed'), icon: 'none' })
        }
      },
      fail: () => {
        uni.showToast({ title: t('form.openDocumentFailed'), icon: 'none' })
      },
      complete: () => uni.hideLoading(),
    })
    // #endif
  } catch (error) {
    console.error('预览单据失败:', error)
    uni.showToast({ title: t('form.openDocumentFailed'), icon: 'none' })
  }
}

async function handleDownload(doc) {
  if (!doc.file_id) {
    uni.showToast({ title: t('form.downloadDocumentFailed'), icon: 'none' })
    return
  }

  try {
    const url = await getFileUrl(doc.file_id)
    if (!url) {
      uni.showToast({ title: t('form.downloadDocumentFailed'), icon: 'none' })
      return
    }

    // #ifdef H5
    const a = document.createElement('a')
    a.href = url
    a.download = doc.document_name || 'document.pdf'
    a.click()
    uni.showToast({ title: t('form.downloadDocumentSuccess'), icon: 'success' })
    // #endif

    // #ifdef MP-WEIXIN || APP-PLUS
    uni.showLoading({ title: t('common.loading') })
    uni.downloadFile({
      url,
      success: (res) => {
        if (res.statusCode === 200) {
          uni.saveFile({
            tempFilePath: res.tempFilePath,
            success: () => {
              uni.showToast({ title: t('form.downloadDocumentSuccess'), icon: 'success' })
            },
            fail: () => {
              uni.openDocument({
                filePath: res.tempFilePath,
                fail: () => {
                  uni.showToast({ title: t('form.downloadDocumentFailed'), icon: 'none' })
                },
              })
            },
          })
        } else {
          uni.showToast({ title: t('form.downloadDocumentFailed'), icon: 'none' })
        }
      },
      fail: () => {
        uni.showToast({ title: t('form.downloadDocumentFailed'), icon: 'none' })
      },
      complete: () => uni.hideLoading(),
    })
    // #endif
  } catch (error) {
    console.error('下载单据失败:', error)
    uni.showToast({ title: t('form.downloadDocumentFailed'), icon: 'none' })
  }
}

function formatTime(str) {
  if (!str) return ''
  const d = new Date(str)
  if (isNaN(d.getTime())) return str
  const yyyy = d.getFullYear()
  const mm = String(d.getMonth() + 1).padStart(2, '0')
  const dd = String(d.getDate()).padStart(2, '0')
  const hh = String(d.getHours()).padStart(2, '0')
  const mi = String(d.getMinutes()).padStart(2, '0')
  return `${yyyy}-${mm}-${dd} ${hh}:${mi}`
}

async function initPage() {
  loading.value = true
  try {
    await loadTemplates()
    if (!activeTemplates.value.length) return

    if (autoRefresh.value) {
      await generateForTemplates(activeTemplates.value)
      return
    }

    await loadDocuments()
    if (!documents.value.length) {
      await generateForTemplates(activeTemplates.value)
    }
  } finally {
    loading.value = false
  }
}

onLoad((options) => {
  formCode.value = options?.formCode || options?.code || ''
  formDataId.value = options?.formDataId || options?.id || ''
  const rawIds = options?.templateIds || ''
  templateIdFilter.value = rawIds
    ? String(rawIds)
        .split(',')
        .map((id) => id.trim())
        .filter(Boolean)
    : []
  autoRefresh.value =
    options?.autoRefresh !== '0' && options?.autoRefresh !== 'false'

  if (!formCode.value || !formDataId.value) {
    loading.value = false
    uni.showToast({ title: t('form.generateDocumentParamsInvalid'), icon: 'none' })
    return
  }
  initPage()
})
</script>

<style lang="scss" scoped>
.page {
  min-height: 100vh;
  background-color: var(--color-bg-page);
  display: flex;
  flex-direction: column;
}

.page-loading {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 48rpx;
}

.page-scroll {
  flex: 1;
}

.page-footer {
  padding: 24rpx 32rpx;
  padding-bottom: calc(24rpx + env(safe-area-inset-bottom));
  background-color: var(--color-bg-card);
  border-top: 1px solid var(--color-border);
}

.page-empty {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 48rpx;
}

.page-empty__action {
  margin-top: 32rpx;
  width: 60%;
}

.doc-list {
  padding: 24rpx;
}

.doc-card {
  display: flex;
  align-items: center;
  padding: 24rpx;
  margin-bottom: 16rpx;
  background-color: var(--color-bg-card);
  border-radius: 16rpx;
  box-shadow: 0 2rpx 8rpx rgba(0, 0, 0, 0.04);
}

.doc-card__icon {
  flex-shrink: 0;
  width: 72rpx;
  height: 72rpx;
  display: flex;
  align-items: center;
  justify-content: center;
  background-color: var(--color-primary-bg);
  border-radius: 16rpx;
  margin-right: 20rpx;
}

.doc-card__content {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 8rpx;
}

.doc-card__name {
  font-size: 30rpx;
  font-weight: 500;
  color: var(--color-text-primary);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.doc-card__no {
  font-size: 24rpx;
  color: var(--color-text-secondary);
}

.doc-card__time {
  font-size: 22rpx;
  color: var(--color-text-placeholder);
}

.doc-card__actions {
  flex-shrink: 0;
  margin-left: 16rpx;
}

.doc-card__action {
  width: 64rpx;
  height: 64rpx;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: 50%;
  background-color: transparent;
}

.doc-card__action:active {
  background-color: var(--color-bg-hover);
}
</style>
