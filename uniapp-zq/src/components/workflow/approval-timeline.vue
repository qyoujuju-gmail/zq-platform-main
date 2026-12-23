<template>
  <view class="ap-timeline">
    <view v-if="loading" class="ap-timeline__loading">
      <zq-loading />
    </view>
    <view v-else-if="!logs.length" class="ap-timeline__empty">
      <zq-empty :description="t('workflow.noLogs')" />
    </view>
    <view v-else class="ap-timeline__list">
      <view
        v-for="(log, index) in logs"
        :key="log.id || index"
        class="ap-timeline__item"
      >
        <view class="ap-timeline__dot-wrap">
          <view class="ap-timeline__dot" :class="[`ap-timeline__dot--${getDotType(log)}`]">
            <zq-icon :name="getDotIcon(log)" :size="12" color="#ffffff" />
          </view>
          <view v-if="index < logs.length - 1" class="ap-timeline__line" />
        </view>

        <view class="ap-timeline__content">
          <view class="ap-timeline__header">
            <text class="ap-timeline__operator">{{ log.operator_name || t('workflow.system') }}</text>
            <text class="ap-timeline__action">{{ getActionLabel(log.action) }}</text>
          </view>
          <text v-if="log.node_name" class="ap-timeline__node">{{ log.node_name }}</text>
          <text v-if="log.comment" class="ap-timeline__comment">{{ log.comment }}</text>
          <!-- 签名图片 -->
          <view v-if="log.extra_data?.signature_file_id && signatureUrls[log.extra_data.signature_file_id]" class="ap-timeline__signature">
            <text class="ap-timeline__signature-label">{{ t('workflow.signature') }}:</text>
            <image
              class="ap-timeline__signature-image"
              :src="signatureUrls[log.extra_data.signature_file_id] || ''"
              mode="aspectFit"
              @click="previewSignature(log.extra_data.signature_file_id)"
            />
          </view>
          <text class="ap-timeline__time">{{ formatDateTime(log.sys_create_datetime) }}</text>
        </view>
      </view>
    </view>
  </view>
</template>

<script setup>
import { ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { getFileUrl } from '@/composables/useFileUrl'

const { t } = useI18n()

const props = defineProps({
  logs: { type: Array, default: () => [] },
  loading: { type: Boolean, default: false },
})

// 签名图片URL缓存
const signatureUrls = ref({})

// 加载签名图片URL
async function loadSignatureUrls(logs) {
  const fileIds = logs
    .filter(log => log.extra_data?.signature_file_id)
    .map(log => log.extra_data.signature_file_id)
  
  if (fileIds.length === 0) return
  
  const results = await Promise.all(
    fileIds.map(async (fileId) => {
      try {
        const url = await getFileUrl(fileId)
        return { fileId, url }
      } catch {
        return { fileId, url: '' }
      }
    })
  )
  
  const urls = { ...signatureUrls.value }
  for (const { fileId, url } of results) {
    if (url) {
      urls[fileId] = url
    }
  }
  signatureUrls.value = urls
}

// 预览签名图片
function previewSignature(fileId) {
  const url = signatureUrls.value[fileId]
  if (url) {
    uni.previewImage({
      urls: [url],
      current: url,
    })
  }
}

// 监听日志变化
watch(
  () => props.logs,
  (logs) => {
    if (logs && logs.length) {
      loadSignatureUrls(logs)
    }
  },
  { immediate: true }
)

function getDotType(log) {
  const map = {
    submit: 'primary',
    approve: 'success',
    reject: 'danger',
    return: 'warning',
    cancel: 'default',
    transfer: 'primary',
    delegate: 'primary',
    add_sign: 'primary',
    handle: 'success',
    read: 'default',
    urge: 'warning',
    start: 'primary',
    delay_start: 'default',
    delay_complete: 'success',
    delay_skip: 'default',
    copy: 'default',
  }
  return map[log.action] || 'default'
}

function getDotIcon(log) {
  const map = {
    submit: 'send',
    approve: 'check',
    reject: 'x',
    return: 'corner-down-left',
    cancel: 'x-circle',
    transfer: 'arrow-right',
    delegate: 'users',
    add_sign: 'user-plus',
    handle: 'check-circle',
    read: 'eye',
    urge: 'bell',
    start: 'play',
    copy: 'copy',
  }
  return map[log.action] || 'circle'
}

function getActionLabel(action) {
  const key = `workflow.actions.${action}`
  const result = t(key)
  return result === key ? action : result
}

function formatDateTime(time) {
  if (!time) return ''
  const d = new Date(time)
  const m = String(d.getMonth() + 1).padStart(2, '0')
  const day = String(d.getDate()).padStart(2, '0')
  const h = String(d.getHours()).padStart(2, '0')
  const min = String(d.getMinutes()).padStart(2, '0')
  return `${m}-${day} ${h}:${min}`
}
</script>

<style lang="scss" scoped>
.ap-timeline__loading,
.ap-timeline__empty {
  padding: 48rpx 0;
  display: flex;
  justify-content: center;
}

.ap-timeline__item {
  display: flex;
  padding-bottom: 4rpx;
}

.ap-timeline__dot-wrap {
  display: flex;
  flex-direction: column;
  align-items: center;
  flex-shrink: 0;
  width: 48rpx;
}

.ap-timeline__dot {
  width: 36rpx;
  height: 36rpx;
  border-radius: 50%;
  display: flex;
  justify-content: center;
  align-items: center;
  flex-shrink: 0;
}

.ap-timeline__dot--primary { background-color: var(--color-primary); }
.ap-timeline__dot--success { background-color: var(--color-success); }
.ap-timeline__dot--danger { background-color: var(--color-error); }
.ap-timeline__dot--warning { background-color: var(--color-warning); }
.ap-timeline__dot--default { background-color: var(--color-text-placeholder); }

.ap-timeline__line {
  width: 2rpx;
  flex: 1;
  min-height: 32rpx;
  background-color: var(--color-divider);
  margin: 6rpx 0;
}

.ap-timeline__content {
  flex: 1;
  margin-left: 16rpx;
  padding-bottom: 28rpx;
}

.ap-timeline__header {
  display: flex;
  align-items: center;
  gap: 8rpx;
}

.ap-timeline__operator {
  font-size: 28rpx;
  font-weight: 500;
  color: var(--color-text-primary);
}

.ap-timeline__action {
  font-size: 24rpx;
  color: var(--color-text-secondary);
}

.ap-timeline__node {
  font-size: 24rpx;
  color: var(--color-text-secondary);
  margin-top: 4rpx;
  display: block;
}

.ap-timeline__comment {
  font-size: 26rpx;
  color: var(--color-text-primary);
  margin-top: 8rpx;
  display: block;
  background-color: var(--color-bg-page);
  padding: 12rpx 16rpx;
  border-radius: 8rpx;
  line-height: 1.5;
}

.ap-timeline__time {
  font-size: 22rpx;
  color: var(--color-text-placeholder);
  margin-top: 8rpx;
  display: block;
}

/* 签名图片 */
.ap-timeline__signature {
  display: flex;
  align-items: flex-start;
  gap: 8rpx;
  margin-top: 8rpx;
}

.ap-timeline__signature-label {
  flex-shrink: 0;
  font-size: 22rpx;
  color: var(--color-text-secondary);
}

.ap-timeline__signature-image {
  width: 160rpx;
  height: 80rpx;
  border-radius: 8rpx;
  background-color: #ffffff;
}
</style>
