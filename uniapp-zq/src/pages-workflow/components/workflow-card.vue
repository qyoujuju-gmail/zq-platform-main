<template>
  <view class="wf-card" @click="handleClick">
    <!-- 左侧图标 -->
    <view class="wf-card__icon-wrap" :style="iconBgStyle">
      <wf-icon :icon="cardIcon" :size="22" :color="iconColor" fallback-icon="clipboard-list" />
    </view>

    <!-- 中间内容 -->
    <view class="wf-card__body">
      <view class="wf-card__title-row">
        <text class="wf-card__title" :numberOfLines="1">{{ title }}</text>
        <view v-if="isTimeout" class="wf-card__timeout-tag">
          <text class="wf-card__timeout-text">{{ t('workflow.timeout') }}</text>
        </view>
      </view>
      <text class="wf-card__workflow-name">{{ item.workflow_name }}</text>
      <view class="wf-card__meta-row">
        <text class="wf-card__node">{{ nodeText }}</text>
        <text class="wf-card__time">{{ timeText }}</text>
      </view>
    </view>

    <!-- 右侧状态 -->
    <view class="wf-card__status-wrap">
      <view class="wf-card__status-dot" :style="{ backgroundColor: statusColor }" />
      <text class="wf-card__status-text" :style="{ color: statusColor }">{{ statusText }}</text>
    </view>
  </view>
</template>

<script setup>
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import WfIcon from '@/components/wf-icon/wf-icon.vue'

const props = defineProps({
  item: {
    type: Object,
    default: () => ({}),
  },
  type: {
    type: String,
    default: 'pending',
  },
})

const emit = defineEmits(['click'])

const { t } = useI18n()

const title = computed(() => {
  if (props.type === 'initiated') {
    return props.item.title || '-'
  }
  return props.item.instance_title || props.item.title || '-'
})

const nodeText = computed(() => {
  const node = props.item.current_node_name || props.item.node_name
  if (!node) return ''
  return t('workflow.currentNode') + node
})

const timeText = computed(() => {
  const raw =
    props.item.sys_create_datetime ||
    props.item.started_at ||
    props.item.handled_at ||
    props.item.created_at ||
    ''
  if (!raw) return ''
  return formatTime(raw)
})

const isTimeout = computed(() => {
  return props.type === 'pending' && !!props.item.is_timeout
})

const cardIcon = computed(() => {
  if (props.item.workflow_icon) return props.item.workflow_icon
  const map = {
    pending: 'clipboard-list',
    handled: 'clipboard-check',
    initiated: 'clipboard-pen',
    copy: 'clipboard-copy',
  }
  return map[props.type] || 'clipboard-list'
})

const iconBgStyle = computed(() => {
  const bg = props.item.workflow_icon_bg_color
  if (bg) {
    if (bg.includes('gradient')) {
      return { background: bg }
    }
    return { backgroundColor: bg }
  }
  // 默认背景色根据类型区分
  const defaultBgMap = {
    pending: 'rgba(255, 152, 0, 0.1)', // 橙色系
    handled: 'rgba(76, 175, 80, 0.1)', // 绿色系
    initiated: 'rgba(33, 150, 243, 0.1)', // 蓝色系
    copy: 'rgba(156, 39, 176, 0.1)', // 紫色系
  }
  return { backgroundColor: defaultBgMap[props.type] || 'rgba(59, 130, 246, 0.1)' }
})

const iconColor = computed(() => {
  // 如果有自定义背景色，图标用白色
  if (props.item.workflow_icon_bg_color) {
    return '#ffffff'
  }
  // 否则根据类型使用对应的主色
  const defaultColorMap = {
    pending: '#ff9800', // 橙色
    handled: '#4caf50', // 绿色
    initiated: '#2196f3', // 蓝色
    copy: '#9c27b0', // 紫色
  }
  return defaultColorMap[props.type] || 'var(--color-primary)'
})

const statusText = computed(() => {
  if (props.type === 'pending') {
    return t('workflow.handlerStatus.pending')
  }
  if (props.type === 'initiated') {
    const s = props.item.status
    return t(`workflow.status.${s}`) || s || '-'
  }
  if (props.type === 'handled') {
    const s = props.item.status
    return t(`workflow.handlerStatus.${s}`) || s || '-'
  }
  if (props.type === 'copy') {
    return props.item.status === 'read'
      ? t('workflow.handlerStatus.handled')
      : t('workflow.handlerStatus.pending')
  }
  return '-'
})

const statusColor = computed(() => {
  if (props.type === 'pending') return 'var(--color-warning)'
  const s = props.item.status
  if (s === 'approved' || s === 'handled') return 'var(--color-success)'
  if (s === 'rejected' || s === 'returned') return 'var(--color-error)'
  if (s === 'canceled') return 'var(--color-text-secondary)'
  if (s === 'pending') return 'var(--color-primary)'
  return 'var(--color-text-secondary)'
})

function handleClick() {
  emit('click', props.item)
}

function formatTime(str) {
  if (!str) return ''
  const d = new Date(str)
  if (isNaN(d.getTime())) return str
  const now = new Date()
  const diff = now - d
  const oneDay = 86400000
  if (diff < 60000) return t('workflow.justNow') || '刚刚'
  if (diff < 3600000) return Math.floor(diff / 60000) + (t('workflow.minutesAgo') || '分钟前')
  if (diff < oneDay) return Math.floor(diff / 3600000) + (t('workflow.hoursAgo') || '小时前')
  const mm = String(d.getMonth() + 1).padStart(2, '0')
  const dd = String(d.getDate()).padStart(2, '0')
  if (d.getFullYear() === now.getFullYear()) return `${mm}-${dd}`
  return `${d.getFullYear()}-${mm}-${dd}`
}
</script>

<style lang="scss" scoped>
.wf-card {
  display: flex;
  align-items: center;
  background-color: var(--color-bg-card);
  border-radius: 40rpx;
  padding: 24rpx 20rpx;
  margin-bottom: 16rpx;
  gap: 20rpx;
}

.wf-card__icon-wrap {
  width: 72rpx;
  height: 72rpx;
  border-radius: 50%;
  background-color: var(--color-primary-light, rgba(var(--color-primary-rgb, 59, 130, 246), 0.1));
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.wf-card__body {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 6rpx;
}

.wf-card__title-row {
  display: flex;
  align-items: center;
  gap: 10rpx;
}

.wf-card__title {
  font-size: 28rpx;
  font-weight: 600;
  color: var(--color-text-primary);
  flex: 1;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.wf-card__timeout-tag {
  background-color: var(--color-error);
  border-radius: 6rpx;
  padding: 2rpx 8rpx;
  flex-shrink: 0;
}

.wf-card__timeout-text {
  font-size: 20rpx;
  color: #fff;
}

.wf-card__workflow-name {
  font-size: 24rpx;
  color: var(--color-text-secondary);
}

.wf-card__meta-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.wf-card__node {
  font-size: 22rpx;
  color: var(--color-text-placeholder);
  flex: 1;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.wf-card__time {
  font-size: 22rpx;
  color: var(--color-text-placeholder);
  flex-shrink: 0;
  margin-left: 12rpx;
}

.wf-card__status-wrap {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 6rpx;
  flex-shrink: 0;
}

.wf-card__status-dot {
  width: 12rpx;
  height: 12rpx;
  border-radius: 50%;
}

.wf-card__status-text {
  font-size: 22rpx;
  white-space: nowrap;
}
</style>
