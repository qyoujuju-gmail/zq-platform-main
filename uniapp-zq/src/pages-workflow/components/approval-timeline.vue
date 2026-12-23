<template>
  <view class="timeline">
    <view class="section-title">
      <zq-icon name="clock" :size="14" color="var(--color-primary)" />
      <text class="section-title__text">{{ t('workflow.approvalRecord') }}</text>
    </view>

    <view v-if="loading" class="timeline__loading">
      <zq-loading type="zq" size="60" vertical :text="t('common.loading')" />
    </view>

    <view v-else-if="logs && logs.length" class="timeline__list">
      <view
        v-for="(log, index) in logs"
        :key="log.id || index"
        class="timeline__item"
      >
        <!-- 左侧轴线 + 圆点 -->
        <view class="timeline__axis">
          <view class="timeline__dot-wrap">
            <view class="timeline__dot" :class="`timeline__dot--${getActionType(log.action)}`" />
            <text class="timeline__node-name">{{ log.node_name || t('workflow.start') }}</text>
          </view>
          <view v-if="index < logs.length - 1" class="timeline__line" />
        </view>

        <!-- 右侧卡片 -->
        <view class="timeline__card">
          <view class="timeline__card-header">
            <!-- 操作人头像 -->
            <zq-user-avatar
              v-if="log.operator_id"
              :user-id="log.operator_id"
              :name="log.operator_name"
              :size="52"
              :font-size="22"
            />
            <view v-else-if="log.operator_name" class="timeline__avatar">
              <text class="timeline__avatar-text">{{ getInitial(log.operator_name) }}</text>
            </view>
            <view v-else class="timeline__system-label">
              <text>{{ t('workflow.system') }}</text>
            </view>

            <!-- 操作人名 + 操作标签 + 时间 -->
            <view class="timeline__card-meta">
              <text class="timeline__operator">{{ log.operator_name || t('workflow.system') }}</text>
              <view class="timeline__action-row">
                <view class="timeline__action-tag" :class="`timeline__action-tag--${getActionType(log.action)}`">
                  <text>{{ getActionLabel(log.action) }}</text>
                </view>
                <text class="timeline__time">{{ formatTime(log.sys_create_datetime) }}</text>
              </view>
            </view>
          </view>

          <!-- 审批意见 -->
          <view v-if="log.comment" class="timeline__comment">
            <text>{{ formatLogComment(log.comment) }}</text>
          </view>
          <!-- 签名图片 -->
          <view v-if="log.extra_data?.signature_file_id && signatureUrls[log.extra_data.signature_file_id]" class="timeline__signature">
            <text class="timeline__signature-label">{{ t('workflow.signature') }}:</text>
            <image
              class="timeline__signature-image"
              :src="signatureUrls[log.extra_data.signature_file_id] || ''"
              mode="aspectFit"
              @click="previewSignature(log.extra_data.signature_file_id)"
            />
          </view>
        </view>
      </view>
    </view>

    <view v-else class="timeline__empty">
      <zq-empty :description="t('workflow.noLogs')" />
    </view>
  </view>
</template>

<script setup>
import { ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { getFileUrl } from '@/composables/useFileUrl'

const props = defineProps({
  logs: { type: Array, default: () => [] },
  loading: { type: Boolean, default: false },
})

const { t } = useI18n()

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

// 与 web ProgressTab actionConfig 对齐
const ACTION_TYPE = {
  start: 'primary',
  approve: 'success',
  reject: 'danger',
  return: 'warning',
  transfer: 'warning',
  delegate: 'warning',
  add_sign: 'warning',
  revise: 'primary',
  cancel: 'info',
  copy: 'info',
  handle: 'primary',
  urge: 'warning',
  task_timeout: 'danger',
  task_auto_approve: 'success',
  task_auto_reject: 'danger',
  condition: 'info',
  delay_start: 'info',
  delay_complete: 'info',
  delay_skip: 'warning',
  notify: 'info',
  parallel_start: 'info',
  parallel_complete: 'info',
  subflow_start: 'info',
  subflow_complete: 'info',
  ai_workflow_start: 'info',
  ai_workflow_call: 'info',
  read: 'info',
}

function getActionType(action) {
  return ACTION_TYPE[action] || 'info'
}

function getActionLabel(action) {
  const key = `workflow.actions.${action}`
  const result = t(key)
  return result === key ? action : result
}

function formatLogComment(comment) {
  return String(comment || '').replace(/^AI 流程编排/, '流程编排')
}

function getInitial(name) {
  return name ? name.charAt(0) : '?'
}

function formatTime(str) {
  if (!str) return ''
  const d = new Date(str)
  if (isNaN(d.getTime())) return str
  const pad = (n) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}`
}
</script>

<style lang="scss" scoped>
.section-title {
  display: flex;
  align-items: center;
  gap: 8rpx;
  margin-bottom: 20rpx;
}

.section-title__text {
  font-size: 26rpx;
  font-weight: 600;
  color: var(--color-text-primary);
}

.timeline {
  min-height: 100rpx;
}

.timeline__loading {
  display: flex;
  justify-content: center;
  padding: 48rpx 0;
}

.timeline__empty {
  padding: 48rpx 0;
}

.timeline__list {
  padding: 4rpx 0;
}

.timeline__item {
  display: flex;
  gap: 0;
}

/* 左侧轴线 */
.timeline__axis {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  flex-shrink: 0;
  width: 200rpx;
  padding-right: 16rpx;
}

.timeline__dot-wrap {
  display: flex;
  align-items: center;
  gap: 8rpx;
  padding-top: 10rpx;
}

.timeline__dot {
  width: 16rpx;
  height: 16rpx;
  border-radius: 50%;
  flex-shrink: 0;

  &--primary { background-color: var(--color-primary); }
  &--success { background-color: var(--color-success); }
  &--danger  { background-color: var(--color-error); }
  &--warning { background-color: var(--color-warning); }
  &--info    { background-color: var(--color-text-placeholder); }
}

.timeline__node-name {
  font-size: 22rpx;
  font-weight: 500;
  color: var(--color-text-primary);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  max-width: 160rpx;
}

.timeline__line {
  width: 2rpx;
  flex: 1;
  min-height: 32rpx;
  background-color: var(--color-divider);
  margin-left: 7rpx;
  margin-top: 6rpx;
}

/* 右侧卡片 */
.timeline__card {
  flex: 1;
  background-color: var(--color-bg-page);
  border-radius: 40rpx;
  padding: 16rpx;
  margin-bottom: 16rpx;
  min-width: 0;
}

.timeline__card-header {
  display: flex;
  align-items: flex-start;
  gap: 12rpx;
}

.timeline__avatar {
  width: 52rpx;
  height: 52rpx;
  border-radius: 50%;
  background-color: var(--color-primary);
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.timeline__avatar-text {
  font-size: 22rpx;
  color: #fff;
  font-weight: 600;
}

.timeline__system-label {
  height: 52rpx;
  padding: 0 12rpx;
  background-color: var(--color-bg-card);
  border-radius: 8rpx;
  display: flex;
  align-items: center;
  flex-shrink: 0;

  text {
    font-size: 22rpx;
    color: var(--color-text-secondary);
  }
}

.timeline__card-meta {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 6rpx;
}

.timeline__operator {
  font-size: 26rpx;
  font-weight: 500;
  color: var(--color-text-primary);
}

.timeline__action-row {
  display: flex;
  align-items: center;
  gap: 10rpx;
  flex-wrap: wrap;
}

.timeline__action-tag {
  border-radius: 6rpx;
  padding: 2rpx 10rpx;
  font-size: 20rpx;

  &--primary { background-color: rgba(59,130,246,0.12); color: var(--color-primary); }
  &--success { background-color: rgba(34,197,94,0.12);  color: var(--color-success); }
  &--danger  { background-color: rgba(239,68,68,0.12);  color: var(--color-error); }
  &--warning { background-color: rgba(234,179,8,0.12);  color: var(--color-warning); }
  &--info    { background-color: rgba(156,163,175,0.12); color: var(--color-text-secondary); }
}

.timeline__time {
  font-size: 20rpx;
  color: var(--color-text-placeholder);
}

.timeline__comment {
  margin-top: 10rpx;
  padding: 10rpx 12rpx;
  background-color: var(--color-bg-card);
  border-radius: 22rpx;
  font-size: 24rpx;
  color: var(--color-text-primary);
  line-height: 1.5;
}

/* 签名图片 */
.timeline__signature {
  display: flex;
  align-items: flex-start;
  gap: 8rpx;
  margin-top: 10rpx;
}

.timeline__signature-label {
  flex-shrink: 0;
  font-size: 22rpx;
  color: var(--color-text-secondary);
}

.timeline__signature-image {
  width: 160rpx;
  height: 80rpx;
  border-radius: 8rpx;
  background-color: #ffffff;
}
</style>
