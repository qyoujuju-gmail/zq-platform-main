<template>
  <view class="page" :style="themeVars">
    <zq-navbar :title="t('workflow.documentList')" show-back />

    <view v-if="loading" class="page-loading">
      <zq-loading type="zq" vertical :text="generating ? t('workflow.generatingDocuments') : t('common.loading')" />
    </view>

    <template v-else-if="documents.length">
      <scroll-view
        class="page-scroll"
        scroll-y
        :style="{ height: scrollHeight }"
      >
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
              <text class="doc-card__name">{{ doc.document_name }}</text>
              <text v-if="doc.document_no" class="doc-card__no">{{ t('workflow.documentNo') }}: {{ doc.document_no }}</text>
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
    </template>

    <view v-else class="page-empty">
      <zq-empty :description="t('workflow.noDocuments')" />
    </view>
  </view>
</template>

<script setup>
import { ref } from 'vue'
import { onLoad } from '@dcloudio/uni-app'
import { useI18n } from 'vue-i18n'
import { useTheme } from '@/composables/useTheme'
import { getContentHeightCSS } from '@/utils/platform'
import {
  getInstanceDocumentsApi,
  generateInstanceDocumentsApi,
} from '@/api/workflow'
import { getFileUrl } from '@/composables/useFileUrl'

const { t } = useI18n()
const { themeVars } = useTheme()

const instanceId = ref('')
const loading = ref(true)
const generating = ref(false)
const documents = ref([])

const scrollHeight = getContentHeightCSS(true, false, false, 0)

async function loadDocuments() {
  if (!instanceId.value) return
  
  loading.value = true
  try {
    // 先获取已有单据
    let docs = await getInstanceDocumentsApi(instanceId.value)
    
    // 如果没有单据，自动生成
    if (!docs || docs.length === 0) {
      generating.value = true
      try {
        await generateInstanceDocumentsApi(instanceId.value)
        // 重新获取单据列表
        docs = await getInstanceDocumentsApi(instanceId.value)
      } catch (genError) {
        console.error('生成单据失败:', genError)
        uni.showToast({ title: t('workflow.generateDocumentsFailed'), icon: 'none' })
      } finally {
        generating.value = false
      }
    }
    
    documents.value = docs || []
  } catch (e) {
    console.error('加载单据失败:', e)
    uni.showToast({ title: t('common.fail'), icon: 'none' })
  } finally {
    loading.value = false
  }
}

async function handlePreview(doc) {
  if (!doc.file_id) {
    uni.showToast({ title: t('workflow.openFailed'), icon: 'none' })
    return
  }
  
  try {
    // 使用 getFileUrl 获取带临时令牌的 URL（自动缓存）
    const url = await getFileUrl(doc.file_id)
    
    if (!url) {
      uni.showToast({ title: t('workflow.openFailed'), icon: 'none' })
      return
    }
    
    // #ifdef H5
    // H5 直接打开新窗口
    window.open(url, '_blank')
    // #endif
    
    // #ifdef MP-WEIXIN
    // 微信小程序使用 downloadFile + openDocument
    uni.showLoading({ title: t('common.loading') })
    uni.downloadFile({
      url,
      success: (res) => {
        if (res.statusCode === 200) {
          uni.openDocument({
            filePath: res.tempFilePath,
            fileType: 'pdf',
            success: () => {},
            fail: (err) => {
              console.error('打开文档失败:', err)
              uni.showToast({ title: t('workflow.openFailed'), icon: 'none' })
            },
          })
        } else {
          uni.showToast({ title: t('workflow.openFailed'), icon: 'none' })
        }
      },
      fail: (err) => {
        console.error('下载文档失败:', err)
        uni.showToast({ title: t('workflow.downloadFailed'), icon: 'none' })
      },
      complete: () => {
        uni.hideLoading()
      },
    })
    // #endif
    
    // #ifdef APP-PLUS
    // App 使用 downloadFile + openDocument
    uni.showLoading({ title: t('common.loading') })
    uni.downloadFile({
      url,
      success: (res) => {
        if (res.statusCode === 200) {
          uni.openDocument({
            filePath: res.tempFilePath,
            success: () => {},
            fail: (err) => {
              console.error('打开文档失败:', err)
              uni.showToast({ title: t('workflow.openFailed'), icon: 'none' })
            },
          })
        } else {
          uni.showToast({ title: t('workflow.openFailed'), icon: 'none' })
        }
      },
      fail: (err) => {
        console.error('下载文档失败:', err)
        uni.showToast({ title: t('workflow.downloadFailed'), icon: 'none' })
      },
      complete: () => {
        uni.hideLoading()
      },
    })
    // #endif
  } catch (error) {
    console.error('获取文件URL失败:', error)
    uni.showToast({ title: t('workflow.openFailed'), icon: 'none' })
  }
}

async function handleDownload(doc) {
  if (!doc.file_id) {
    uni.showToast({ title: t('workflow.downloadFailed'), icon: 'none' })
    return
  }
  
  try {
    // 使用 getFileUrl 获取带临时令牌的 URL（自动缓存）
    const url = await getFileUrl(doc.file_id)
    
    if (!url) {
      uni.showToast({ title: t('workflow.downloadFailed'), icon: 'none' })
      return
    }
    
    // #ifdef H5
    // H5 使用 a 标签下载
    const a = document.createElement('a')
    a.href = url
    a.download = doc.document_name || 'document.pdf'
    a.click()
    uni.showToast({ title: t('workflow.downloadSuccess'), icon: 'success' })
    // #endif
    
    // #ifdef MP-WEIXIN || APP-PLUS
    // 小程序和 App 使用 saveFile
    uni.showLoading({ title: t('common.loading') })
    uni.downloadFile({
      url,
      success: (res) => {
        if (res.statusCode === 200) {
          uni.saveFile({
            tempFilePath: res.tempFilePath,
            success: () => {
              uni.showToast({ title: t('workflow.downloadSuccess'), icon: 'success' })
            },
            fail: () => {
              // 保存失败时直接打开
              uni.openDocument({
                filePath: res.tempFilePath,
                success: () => {},
                fail: () => {
                  uni.showToast({ title: t('workflow.downloadFailed'), icon: 'none' })
                },
              })
            },
          })
        } else {
          uni.showToast({ title: t('workflow.downloadFailed'), icon: 'none' })
        }
      },
      fail: () => {
        uni.showToast({ title: t('workflow.downloadFailed'), icon: 'none' })
      },
      complete: () => {
        uni.hideLoading()
      },
    })
    // #endif
  } catch (error) {
    console.error('获取文件URL失败:', error)
    uni.showToast({ title: t('workflow.downloadFailed'), icon: 'none' })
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

onLoad((options) => {
  instanceId.value = options?.instanceId || ''
  if (instanceId.value) {
    loadDocuments()
  }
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
  justify-content: center;
  align-items: center;
}

.page-empty {
  flex: 1;
  display: flex;
  justify-content: center;
  align-items: center;
}

.page-scroll {
  flex: 1;
}

.doc-list {
  padding: 24rpx;
}

.doc-card {
  display: flex;
  align-items: center;
  background-color: var(--color-bg-card);
  border-radius: 24rpx;
  padding: 24rpx;
  margin-bottom: 16rpx;
  gap: 20rpx;
}

.doc-card__icon {
  width: 72rpx;
  height: 72rpx;
  border-radius: 16rpx;
  background-color: var(--color-primary-bg);
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.doc-card__content {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 6rpx;
}

.doc-card__name {
  font-size: 28rpx;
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
  display: flex;
  align-items: center;
  gap: 16rpx;
  flex-shrink: 0;
}

.doc-card__action {
  width: 64rpx;
  height: 64rpx;
  border-radius: 50%;
  background-color: transparent;
  display: flex;
  align-items: center;
  justify-content: center;
}

.doc-card__action:active {
  background-color: var(--color-bg-hover);
}
</style>
