<template>
  <view class="info-card">
    <!-- 标题 + 状态 -->
    <!-- <view class="info-card__header">
      <text class="info-card__title">{{ title }}</text>
      <view class="info-card__status-tag" :style="{ backgroundColor: statusBg, color: statusColor }">
        <text>{{ statusLabel }}</text>
      </view>
    </view> -->

    <!-- 当前待办（审批中时显示） -->
    <view v-if="pendingTasks && pendingTasks.length" class="pending-section">
      <view class="section-title">
        <zq-icon name="clock" :size="14" color="var(--color-primary)" />
        <text class="section-title__text">{{ t('workflow.currentPending') }}</text>
      </view>
      <view class="pending-groups">
        <view
          v-for="group in groupedPendingTasks"
          :key="group.nodeName"
          class="pending-group"
        >
          <view class="pending-group__header">
            <text class="pending-group__node">{{ group.nodeName }}</text>
            <view v-if="group.tasks.length > 1" class="pending-group__count">
              <text>{{ group.tasks.length }}{{ t('workflow.person') }}</text>
            </view>
          </view>
          <view class="pending-group__users">
            <view
              v-for="task in group.tasks"
              :key="task.id"
              class="pending-user"
            >
              <zq-user-avatar
                :user-id="task.assignee_id"
                :name="task.assignee_name"
                :size="56"
                :font-size="22"
              />
              <text class="pending-user__name">{{ task.assignee_name }}</text>
              <view v-if="task.is_timeout" class="pending-user__tag pending-user__tag--danger">
                <text>{{ t('workflow.timeout') }}</text>
              </view>
              <view v-else-if="task.status === 'waiting'" class="pending-user__tag pending-user__tag--info">
                <text>{{ t('workflow.handlerStatus.waiting') }}</text>
              </view>
            </view>
          </view>
        </view>
      </view>
    </view>

    <!-- 流程信息 -->
    <view class="section-title">
      <zq-icon name="users" :size="14" color="var(--color-primary)" />
      <text class="section-title__text">{{ t('workflow.flowInfo') }}</text>
    </view>

    <view class="info-rows">
      <view class="info-row">
        <text class="info-row__label">{{ t('workflow.flowTitle') }}</text>
        <text class="info-row__value info-row__value--bold">{{ title || '-' }}</text>
      </view>
      <view class="info-row">
        <text class="info-row__label">{{ t('workflow.workflowName') }}</text>
        <text class="info-row__value">{{ workflowName || '-' }}</text>
      </view>
      <view v-if="workflowVersion" class="info-row">
        <text class="info-row__label">{{ t('workflow.workflowVersion') }}</text>
        <text class="info-row__value">v{{ workflowVersion }}</text>
      </view>
      <view class="info-row">
        <text class="info-row__label">{{ t('workflow.flowStatus') }}</text>
        <view class="info-row__value">
          <view class="info-card__status-tag" :style="{ backgroundColor: statusBg, color: statusColor }">
            <text>{{ statusLabel }}</text>
          </view>
        </view>
      </view>
      <view class="info-row">
        <text class="info-row__label">{{ t('workflow.instanceNo') }}</text>
        <text class="info-row__value info-row__value--mono">{{ instanceNo || '-' }}</text>
      </view>
      <view class="info-row">
        <text class="info-row__label">{{ t('workflow.initiator') }}</text>
        <view class="info-row__value info-row__value--user">
          <zq-user-avatar
            v-if="initiatorId"
            :user-id="initiatorId"
            :name="initiatorName"
            :size="40"
            :font-size="16"
          />
          <text>{{ initiatorName || '-' }}</text>
        </view>
      </view>
      <view v-if="currentNodeName" class="info-row">
        <text class="info-row__label">{{ t('workflow.currentNode') }}</text>
        <text class="info-row__value info-row__value--primary">{{ currentNodeName }}</text>
      </view>
      <view class="info-row">
        <text class="info-row__label">{{ t('workflow.startTime') }}</text>
        <text class="info-row__value">{{ formatTime(startedAt) }}</text>
      </view>
      <view v-if="completedAt" class="info-row">
        <text class="info-row__label">{{ t('workflow.completedTime') }}</text>
        <text class="info-row__value">{{ formatTime(completedAt) }}</text>
      </view>
      <view class="info-row" style="border-bottom: none;">
        <text class="info-row__label">{{ t('workflow.duration') }}</text>
        <text class="info-row__value">{{ duration }}</text>
      </view>
    </view>
  </view>
</template>

<script setup>
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'

const props = defineProps({
  title: { type: String, default: '' },
  status: { type: String, default: '' },
  instanceNo: { type: String, default: '' },
  workflowName: { type: String, default: '' },
  workflowVersion: { type: [String, Number], default: '' },
  initiatorName: { type: String, default: '' },
  initiatorId: { type: String, default: '' },
  currentNodeName: { type: String, default: '' },
  startedAt: { type: String, default: '' },
  completedAt: { type: String, default: '' },
  pendingTasks: { type: Array, default: () => [] },
})

const { t } = useI18n()

const STATUS_MAP = {
  pending:  { label: 'workflow.status.pending',  bg: 'rgba(234,179,8,0.12)',   color: '#ca8a04' },
  approved: { label: 'workflow.status.approved', bg: 'rgba(34,197,94,0.12)',   color: '#16a34a' },
  rejected: { label: 'workflow.status.rejected', bg: 'rgba(239,68,68,0.12)',   color: '#dc2626' },
  canceled: { label: 'workflow.status.canceled', bg: 'rgba(156,163,175,0.12)', color: '#6b7280' },
}

const statusLabel = computed(() => {
  const key = STATUS_MAP[props.status]?.label
  return key ? t(key) : props.status || '-'
})
const statusBg = computed(() => STATUS_MAP[props.status]?.bg || 'rgba(156,163,175,0.12)')
const statusColor = computed(() => STATUS_MAP[props.status]?.color || '#6b7280')

const groupedPendingTasks = computed(() => {
  const nodeMap = new Map()
  for (const task of props.pendingTasks) {
    const key = task.node_name || t('workflow.unknownNode')
    if (!nodeMap.has(key)) nodeMap.set(key, [])
    nodeMap.get(key).push(task)
  }
  return [...nodeMap.entries()].map(([nodeName, tasks]) => ({ nodeName, tasks }))
})

const duration = computed(() => {
  if (!props.startedAt) return '-'
  const start = new Date(props.startedAt).getTime()
  const end = props.completedAt ? new Date(props.completedAt).getTime() : Date.now()
  const diff = end - start
  const days = Math.floor(diff / 86400000)
  const hours = Math.floor((diff % 86400000) / 3600000)
  const minutes = Math.floor((diff % 3600000) / 60000)
  if (days > 0) return `${days}${t('workflow.days')}${hours}${t('workflow.hours')}`
  if (hours > 0) return `${hours}${t('workflow.hours')}${minutes}${t('workflow.minutes')}`
  return `${minutes}${t('workflow.minutes')}`
})

function getInitial(name) {
  return name ? name.charAt(0) : '?'
}

function formatTime(str) {
  if (!str) return '-'
  const d = new Date(str)
  if (isNaN(d.getTime())) return str
  const pad = (n) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}`
}
</script>

<style lang="scss" scoped>
.info-card {
  background-color: var(--color-bg-card);
  border-radius: 40rpx;
  padding: 24rpx;
}

.info-card__header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 16rpx;
  margin-bottom: 20rpx;
}

.info-card__title {
  font-size: 32rpx;
  font-weight: 600;
  color: var(--color-text-primary);
  flex: 1;
  line-height: 1.4;
}

.info-card__status-tag {
  border-radius: 8rpx;
  padding: 4rpx 14rpx;
  font-size: 22rpx;
  flex-shrink: 0;
}

.section-title {
  display: flex;
  align-items: center;
  gap: 8rpx;
  margin-bottom: 16rpx;
  margin-top: 8rpx;
}

.section-title__text {
  font-size: 26rpx;
  font-weight: 600;
  color: var(--color-text-primary);
}

/* 当前待办 */
.pending-section {
  background-color: var(--color-bg-page);
  border-radius: 40rpx;
  padding: 20rpx;
  margin-bottom: 20rpx;
}

.pending-groups {
  display: flex;
  flex-direction: column;
  gap: 12rpx;
}

.pending-group__header {
  display: flex;
  align-items: center;
  gap: 10rpx;
  margin-bottom: 12rpx;
  padding-bottom: 8rpx;
  border-bottom: 1rpx dashed var(--color-divider);
}

.pending-group__node {
  font-size: 24rpx;
  font-weight: 500;
  color: var(--color-text-primary);
}

.pending-group__count {
  background-color: var(--color-bg-card);
  border-radius: 6rpx;
  padding: 2rpx 10rpx;
  font-size: 20rpx;
  color: var(--color-text-secondary);
}

.pending-group__users {
  display: flex;
  flex-wrap: wrap;
  gap: 16rpx;
}

.pending-user {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 6rpx;
  min-width: 80rpx;
}

.pending-user__avatar {
  width: 56rpx;
  height: 56rpx;
  border-radius: 50%;
  background-color: var(--color-primary);
  display: flex;
  align-items: center;
  justify-content: center;
}

.pending-user__avatar-text {
  font-size: 22rpx;
  color: #fff;
  font-weight: 600;
}

.pending-user__name {
  font-size: 20rpx;
  color: var(--color-text-primary);
  max-width: 80rpx;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  text-align: center;
}

.pending-user__tag {
  border-radius: 6rpx;
  padding: 2rpx 8rpx;
  font-size: 18rpx;

  &--danger {
    background-color: rgba(239, 68, 68, 0.12);
    color: #dc2626;
  }

  &--info {
    background-color: rgba(156, 163, 175, 0.12);
    color: #6b7280;
  }
}

/* 流程信息 */
.info-rows {
  background-color: var(--color-bg-page);
  border-radius: 40rpx;
  padding: 4rpx 20rpx;
}

.info-row {
  display: flex;
  align-items: flex-start;
  padding: 16rpx 0;
  border-bottom: 1rpx dashed var(--color-divider);
}

.info-row__label {
  font-size: 26rpx;
  color: var(--color-text-secondary);
  width: 160rpx;
  flex-shrink: 0;
}

.info-row__value {
  font-size: 26rpx;
  color: var(--color-text-primary);
  flex: 1;

  &--bold {
    font-weight: 600;
  }

  &--mono {
    font-size: 22rpx;
    color: var(--color-text-secondary);
    font-family: monospace;
  }

  &--primary {
    color: var(--color-primary);
    font-weight: 500;
  }

  &--user {
    display: flex;
    align-items: center;
    gap: 12rpx;
  }
}
</style>
