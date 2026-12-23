<template>
  <view class="wf-card" @click="$emit('click', item)">
    <view class="wf-card__header">
      <view class="wf-card__icon" :style="{ backgroundColor: iconBgColor }">
        <zq-icon :name="iconName" :size="18" color="#ffffff" />
      </view>
      <view class="wf-card__info">
        <view class="wf-card__title-row">
          <text class="wf-card__title">{{ displayTitle }}</text>
          <workflow-status-tag :status="item.status || item.instance_status" :size="statusSize" />
        </view>
        <text class="wf-card__subtitle">{{ displaySubtitle }}</text>
      </view>
    </view>

    <view v-if="showBody" class="wf-card__body">
      <text v-if="item.current_node_name" class="wf-card__node">
        {{ t('workflow.currentNode') }}{{ item.current_node_name }}
      </text>
    </view>

    <view class="wf-card__footer">
      <view class="wf-card__meta">
        <zq-icon name="clock" :size="12" color="var(--color-text-placeholder)" />
        <text class="wf-card__time">{{ formatTime(displayTime) }}</text>
      </view>
      <view v-if="item.is_timeout" class="wf-card__timeout">
        <zq-icon name="alert-triangle" :size="12" color="var(--color-error)" />
        <text class="wf-card__timeout-text">{{ t('workflow.timeout') }}</text>
      </view>
    </view>
  </view>
</template>

<script setup>
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'

const { t } = useI18n()

const props = defineProps({
  item: { type: Object, required: true },
  type: {
    type: String,
    default: 'pending',
    validator: (v) => ['pending', 'handled', 'initiated', 'copy'].includes(v),
  },
  statusSize: { type: String, default: 'small' },
})

defineEmits(['click'])

const iconName = computed(() => {
  const taskType = props.item.task_type
  if (taskType === 'copy') return 'copy'
  if (taskType === 'handle') return 'clipboard-check'
  return 'git-branch'
})

const iconBgColor = computed(() => {
  const status = props.item.status || props.item.instance_status
  const map = {
    pending: 'var(--color-warning)',
    approved: 'var(--color-success)',
    rejected: 'var(--color-error)',
    canceled: 'var(--color-text-placeholder)',
    cancelled: 'var(--color-text-placeholder)',
    handled: 'var(--color-success)',
    read: 'var(--color-text-secondary)',
  }
  return map[status] || 'var(--color-primary)'
})

const displayTitle = computed(() => {
  return props.item.instance_title || props.item.title || ''
})

const displaySubtitle = computed(() => {
  const parts = []
  if (props.item.workflow_name) parts.push(props.item.workflow_name)
  if (props.type === 'pending' || props.type === 'handled' || props.type === 'copy') {
    if (props.item.initiator_name) parts.push(props.item.initiator_name)
  }
  if (props.type === 'initiated') {
    if (props.item.current_node_name) parts.push(props.item.current_node_name)
  }
  return parts.join(' · ')
})

const showBody = computed(() => {
  return props.type === 'pending' && props.item.current_node_name
})

const displayTime = computed(() => {
  return props.item.sys_create_datetime || props.item.started_at || props.item.created_at || ''
})

function formatTime(time) {
  if (!time) return ''
  const date = new Date(time)
  const now = new Date()
  const diff = now - date
  const minutes = Math.floor(diff / 60000)
  const hours = Math.floor(diff / 3600000)
  const days = Math.floor(diff / 86400000)

  if (minutes < 1) return t('workflow.justNow')
  if (minutes < 60) {
    const result = t('workflow.minutesAgo', { count: minutes })
    if (typeof result === 'string' && result.includes('{count}')) {
      return result.replace('{count}', minutes)
    }
    return result
  }
  if (hours < 24) {
    const result = t('workflow.hoursAgo', { count: hours })
    if (typeof result === 'string' && result.includes('{count}')) {
      return result.replace('{count}', hours)
    }
    return result
  }
  if (days < 7) {
    const result = t('workflow.daysAgo', { count: days })
    if (typeof result === 'string' && result.includes('{count}')) {
      return result.replace('{count}', days)
    }
    return result
  }

  const y = date.getFullYear()
  const m = String(date.getMonth() + 1).padStart(2, '0')
  const d = String(date.getDate()).padStart(2, '0')
  const h = String(date.getHours()).padStart(2, '0')
  const min = String(date.getMinutes()).padStart(2, '0')
  if (y === now.getFullYear()) return `${m}-${d} ${h}:${min}`
  return `${y}-${m}-${d} ${h}:${min}`
}
</script>

<style lang="scss" scoped>
.wf-card {
  background-color: var(--color-bg-card);
  border-radius: 16rpx;
  padding: 24rpx;
  margin-bottom: 16rpx;
}

.wf-card__header {
  display: flex;
  align-items: flex-start;
}

.wf-card__icon {
  width: 64rpx;
  height: 64rpx;
  border-radius: 16rpx;
  display: flex;
  justify-content: center;
  align-items: center;
  flex-shrink: 0;
}

.wf-card__info {
  flex: 1;
  margin-left: 20rpx;
  min-width: 0;
}

.wf-card__title-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.wf-card__title {
  font-size: 30rpx;
  font-weight: 600;
  color: var(--color-text-primary);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  flex: 1;
  margin-right: 12rpx;
}

.wf-card__subtitle {
  font-size: 24rpx;
  color: var(--color-text-secondary);
  margin-top: 4rpx;
  display: block;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.wf-card__body {
  margin-top: 16rpx;
  padding-top: 16rpx;
  border-top: 1rpx solid var(--color-divider);
}

.wf-card__node {
  font-size: 24rpx;
  color: var(--color-text-secondary);
}

.wf-card__footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-top: 16rpx;
}

.wf-card__meta {
  display: flex;
  align-items: center;
  gap: 6rpx;
}

.wf-card__time {
  font-size: 22rpx;
  color: var(--color-text-placeholder);
}

.wf-card__timeout {
  display: flex;
  align-items: center;
  gap: 4rpx;
}

.wf-card__timeout-text {
  font-size: 22rpx;
  color: var(--color-error);
}
</style>
