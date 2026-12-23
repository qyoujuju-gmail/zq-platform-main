<template>
  <view class="wf-info">
    <view class="wf-info__header">
      <view class="wf-info__avatar">
        <zq-icon name="user" :size="24" color="var(--color-text-placeholder)" />
      </view>
      <view class="wf-info__main">
        <view class="wf-info__title-row">
          <text class="wf-info__initiator">{{ initiatorName }}</text>
          <workflow-status-tag :status="status" />
        </view>
        <text class="wf-info__desc">{{ title }}</text>
      </view>
    </view>

    <view class="wf-info__fields">
      <view class="wf-info__field">
        <text class="wf-info__label">{{ t('workflow.instanceNo') }}</text>
        <text class="wf-info__value">{{ instanceNo }}</text>
      </view>
      <view class="wf-info__field">
        <text class="wf-info__label">{{ t('workflow.workflowName') }}</text>
        <text class="wf-info__value">{{ workflowName }}</text>
      </view>
      <view v-if="workflowVersion" class="wf-info__field">
        <text class="wf-info__label">{{ t('workflow.workflowVersion') }}</text>
        <text class="wf-info__value">v{{ workflowVersion }}</text>
      </view>
      <view class="wf-info__field">
        <text class="wf-info__label">{{ t('workflow.startTime') }}</text>
        <text class="wf-info__value">{{ formatDateTime(startedAt) }}</text>
      </view>
      <view v-if="currentNodeName" class="wf-info__field">
        <text class="wf-info__label">{{ t('workflow.currentNode') }}</text>
        <text class="wf-info__value">{{ currentNodeName }}</text>
      </view>
      <view v-if="completedAt" class="wf-info__field">
        <text class="wf-info__label">{{ t('workflow.completedTime') }}</text>
        <text class="wf-info__value">{{ formatDateTime(completedAt) }}</text>
      </view>
    </view>
  </view>
</template>

<script setup>
import { useI18n } from 'vue-i18n'

const { t } = useI18n()

defineProps({
  title: { type: String, default: '' },
  status: { type: String, default: '' },
  instanceNo: { type: String, default: '' },
  workflowName: { type: String, default: '' },
  workflowVersion: { type: [String, Number], default: '' },
  initiatorName: { type: String, default: '' },
  currentNodeName: { type: String, default: '' },
  startedAt: { type: String, default: '' },
  completedAt: { type: String, default: '' },
})

function formatDateTime(time) {
  if (!time) return '-'
  const d = new Date(time)
  const y = d.getFullYear()
  const m = String(d.getMonth() + 1).padStart(2, '0')
  const day = String(d.getDate()).padStart(2, '0')
  const h = String(d.getHours()).padStart(2, '0')
  const min = String(d.getMinutes()).padStart(2, '0')
  return `${y}-${m}-${day} ${h}:${min}`
}
</script>

<style lang="scss" scoped>
.wf-info {
  background-color: var(--color-bg-card);
  border-radius: 16rpx;
  padding: 24rpx;
}

.wf-info__header {
  display: flex;
  align-items: flex-start;
  padding-bottom: 20rpx;
  border-bottom: 1rpx solid var(--color-divider);
}

.wf-info__avatar {
  width: 72rpx;
  height: 72rpx;
  border-radius: 50%;
  background-color: var(--color-bg-input);
  display: flex;
  justify-content: center;
  align-items: center;
  flex-shrink: 0;
}

.wf-info__main {
  flex: 1;
  margin-left: 20rpx;
  min-width: 0;
}

.wf-info__title-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.wf-info__initiator {
  font-size: 30rpx;
  font-weight: 600;
  color: var(--color-text-primary);
}

.wf-info__desc {
  font-size: 26rpx;
  color: var(--color-text-secondary);
  margin-top: 6rpx;
  display: block;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.wf-info__fields {
  padding-top: 16rpx;
}

.wf-info__field {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 10rpx 0;
}

.wf-info__label {
  font-size: 26rpx;
  color: var(--color-text-secondary);
  flex-shrink: 0;
}

.wf-info__value {
  font-size: 26rpx;
  color: var(--color-text-primary);
  text-align: right;
  flex: 1;
  margin-left: 20rpx;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
</style>
