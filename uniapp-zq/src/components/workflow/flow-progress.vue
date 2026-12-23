<template>
  <view class="flow-progress">
    <view v-if="loading" class="flow-progress__loading">
      <zq-loading />
    </view>
    <view v-else-if="!nodes.length" class="flow-progress__empty">
      <zq-empty :description="t('workflow.noProgress')" />
    </view>
    <view v-else class="flow-progress__list">
      <view
        v-for="(node, index) in nodes"
        :key="node.id || index"
        class="flow-progress__item"
      >
        <view class="flow-progress__dot-wrap">
          <view class="flow-progress__dot" :class="[`flow-progress__dot--${node.status}`]">
            <zq-icon :name="getNodeIcon(node)" :size="14" color="#ffffff" />
          </view>
          <view v-if="index < nodes.length - 1" class="flow-progress__line" :class="[`flow-progress__line--${node.status}`]" />
        </view>

        <view class="flow-progress__content">
          <view class="flow-progress__header">
            <text class="flow-progress__name">{{ node.name }}</text>
            <text class="flow-progress__type">{{ getNodeTypeLabel(node.type) }}</text>
          </view>

          <view v-if="node.handlers && node.handlers.length" class="flow-progress__handlers">
            <view
              v-for="(handler, hIdx) in node.handlers"
              :key="handler.user_id || handler.label_key || hIdx"
              class="flow-progress__handler"
              :class="{ 'flow-progress__handler--matrix-status': isMatrixStatusHandler(handler) }"
            >
              <view
                v-if="isMatrixStatusHandler(handler)"
                class="flow-progress__matrix-notice"
                :class="`flow-progress__matrix-notice--${getMatrixStatusVariant(handler)}`"
              >
                <zq-icon name="alert-circle" :size="14" :color="getMatrixStatusIconColor(handler)" />
                <view class="flow-progress__matrix-content">
                  <text class="flow-progress__matrix-title">{{ getMatrixStatusTitle(handler) }}</text>
                  <text
                    v-if="getMatrixStatusHint(handler)"
                    class="flow-progress__matrix-hint"
                  >{{ getMatrixStatusHint(handler) }}</text>
                  <text
                    v-if="handler.status === 'pending'"
                    class="flow-progress__handler-status flow-progress__handler-status--pending flow-progress__matrix-tag"
                  >{{ getHandlerStatusLabel(handler.status) }}</text>
                </view>
              </view>
              <template v-else>
                <view v-if="handler.user_id" class="flow-progress__handler-avatar">
                  <zq-icon name="user" :size="12" color="var(--color-text-placeholder)" />
                </view>
                <text class="flow-progress__handler-name">{{ getHandlerDisplayName(handler) }}</text>
                <text
                  v-if="handler.action"
                  class="flow-progress__handler-action"
                >{{ getActionLabel(handler.action) }}</text>
                <text
                  class="flow-progress__handler-status"
                  :class="[`flow-progress__handler-status--${handler.status}`]"
                >{{ getHandlerStatusLabel(handler.status) }}</text>
                <text v-if="handler.handled_at" class="flow-progress__handler-time">
                  {{ formatShortTime(handler.handled_at) }}
                </text>
              </template>
            </view>
            <view
              v-for="(handler, cIdx) in node.handlers.filter(h => h.comment)"
              :key="`comment-${handler.user_id || handler.label_key || cIdx}`"
              class="flow-progress__comment"
            >
              <text class="flow-progress__comment-user">{{ getHandlerDisplayName(handler) }}：</text>
              <text class="flow-progress__comment-text">{{ formatLogComment(handler.comment) }}</text>
            </view>
          </view>

          <text v-if="node.completed_at" class="flow-progress__time">
            {{ formatShortTime(node.completed_at) }}
          </text>
          <text v-if="node.delay_until" class="flow-progress__delay">
            {{ t('workflow.delayUntil') }}{{ formatShortTime(node.delay_until) }}
          </text>
        </view>
      </view>
    </view>
  </view>
</template>

<script setup>
import { useI18n } from 'vue-i18n'

const { t } = useI18n()

defineProps({
  nodes: { type: Array, default: () => [] },
  loading: { type: Boolean, default: false },
})

function getNodeIcon(node) {
  const map = {
    start: 'play',
    approval: 'clipboard-check',
    handle: 'settings',
    copy: 'copy',
    condition: 'git-branch',
    parallel: 'git-merge',
    delay: 'clock',
    notify: 'bell',
    service: 'globe',
    subflow: 'layers',
    ai_workflow: 'cpu',
    end: 'flag',
  }
  return map[node.type] || 'circle'
}

function getNodeTypeLabel(type) {
  const key = `workflow.nodeTypes.${type}`
  const result = t(key)
  return result === key ? type : result
}

function getHandlerStatusLabel(status) {
  const key = `workflow.handlerStatus.${status}`
  const result = t(key)
  return result === key ? status : result
}

function getHandlerDisplayName(handler) {
  if (handler.label_key) {
    const key = `workflow.${handler.label_key}`
    let base = t(key, handler.label_params || {})
    if (base === key) {
      base = handler.user_name
    }
    return base
  }
  return handler.user_name || t('workflow.systemAuto')
}

function getActionLabel(action) {
  const key = `workflow.actions.${action}`
  const result = t(key)
  return result === key ? action : result
}

function formatLogComment(comment) {
  return String(comment || '').replace(/^AI 流程编排/, '流程编排')
}

function isMatrixStatusHandler(handler) {
  const key = handler.label_key || ''
  return (
    key.startsWith('matrixNoMatch')
    || key.startsWith('matrixPending')
    || key === 'matrixNoRules'
    || key === 'matrixMatchedNoAssignee'
  )
}

function getMatrixStatusTitle(handler) {
  return getHandlerDisplayName(handler)
}

function getMatrixStatusHint(handler) {
  const action = handler.label_params?.action
  if (handler.label_key?.startsWith('matrixNoMatch') && action) {
    const actionSuffix = `${action.charAt(0).toUpperCase()}${action.slice(1)}`
    const hintKey = `workflow.matrixNoMatchAction${actionSuffix}`
    const hint = t(hintKey)
    return hint !== hintKey ? hint : ''
  }
  return ''
}

function getMatrixStatusVariant(handler) {
  return handler.label_key?.startsWith('matrixNoMatch') ? 'warning' : 'info'
}

function getMatrixStatusIconColor(handler) {
  return getMatrixStatusVariant(handler) === 'warning'
    ? 'var(--color-warning)'
    : 'var(--color-text-secondary)'
}

function formatShortTime(time) {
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
.flow-progress__loading,
.flow-progress__empty {
  padding: 48rpx 0;
  display: flex;
  justify-content: center;
}

.flow-progress__item {
  display: flex;
}

.flow-progress__dot-wrap {
  display: flex;
  flex-direction: column;
  align-items: center;
  flex-shrink: 0;
  width: 56rpx;
}

.flow-progress__dot {
  width: 40rpx;
  height: 40rpx;
  border-radius: 50%;
  display: flex;
  justify-content: center;
  align-items: center;
  flex-shrink: 0;
}

.flow-progress__dot--completed { background-color: var(--color-success); }
.flow-progress__dot--active { background-color: var(--color-primary); }
.flow-progress__dot--pending { background-color: var(--color-text-placeholder); }
.flow-progress__dot--skipped { background-color: var(--color-text-disabled); }
.flow-progress__dot--rejected { background-color: var(--color-error); }

.flow-progress__line {
  width: 2rpx;
  flex: 1;
  min-height: 24rpx;
  background-color: var(--color-divider);
  margin: 6rpx 0;
}

.flow-progress__line--completed { background-color: var(--color-success); }
.flow-progress__line--active { background-color: var(--color-primary); }

.flow-progress__content {
  flex: 1;
  margin-left: 16rpx;
  padding-bottom: 28rpx;
}

.flow-progress__header {
  display: flex;
  align-items: center;
  gap: 8rpx;
}

.flow-progress__name {
  font-size: 28rpx;
  font-weight: 500;
  color: var(--color-text-primary);
}

.flow-progress__type {
  font-size: 22rpx;
  color: var(--color-text-placeholder);
}

.flow-progress__handlers {
  margin-top: 12rpx;
}

.flow-progress__handler {
  display: flex;
  align-items: center;
  padding: 8rpx 0;
  gap: 8rpx;
}

.flow-progress__handler--matrix-status {
  display: block;
  padding: 0;
}

.flow-progress__matrix-notice {
  display: flex;
  gap: 12rpx;
  align-items: flex-start;
  width: 100%;
  padding: 16rpx 20rpx;
  border-radius: 12rpx;
  border: 1rpx solid transparent;
}

.flow-progress__matrix-notice--warning {
  background-color: rgba(245, 158, 11, 0.08);
  border-color: rgba(245, 158, 11, 0.25);
}

.flow-progress__matrix-notice--info {
  background-color: rgba(156, 163, 175, 0.08);
  border-color: rgba(156, 163, 175, 0.25);
}

.flow-progress__matrix-content {
  flex: 1;
  min-width: 0;
}

.flow-progress__matrix-title {
  display: block;
  font-size: 26rpx;
  font-weight: 500;
  line-height: 1.6;
  color: var(--color-text-primary);
  word-break: break-word;
}

.flow-progress__matrix-hint {
  display: block;
  margin-top: 6rpx;
  font-size: 22rpx;
  line-height: 1.5;
  color: var(--color-text-secondary);
}

.flow-progress__matrix-tag {
  display: inline-block;
  margin-top: 12rpx;
}

.flow-progress__handler-avatar {
  width: 32rpx;
  height: 32rpx;
  border-radius: 50%;
  background-color: var(--color-bg-input);
  display: flex;
  justify-content: center;
  align-items: center;
  flex-shrink: 0;
}

.flow-progress__handler-name {
  font-size: 26rpx;
  color: var(--color-text-primary);
}

.flow-progress__handler-status {
  font-size: 22rpx;
  padding: 2rpx 8rpx;
  border-radius: 4rpx;
}

.flow-progress__handler-status--approved {
  color: var(--color-success);
  background-color: rgba(16, 185, 129, 0.08);
}

.flow-progress__handler-status--rejected {
  color: var(--color-error);
  background-color: rgba(239, 68, 68, 0.08);
}

.flow-progress__handler-status--pending {
  color: var(--color-warning);
  background-color: rgba(245, 158, 11, 0.08);
}

.flow-progress__handler-status--waiting {
  color: var(--color-text-secondary);
  background-color: var(--color-bg-input);
}

.flow-progress__handler-status--transferred {
  color: var(--color-primary);
  background-color: rgba(99, 102, 241, 0.08);
}

.flow-progress__handler-status--delegated {
  color: var(--color-primary);
  background-color: rgba(99, 102, 241, 0.08);
}

.flow-progress__handler-action {
  font-size: 22rpx;
  color: var(--color-text-secondary);
}

.flow-progress__comment {
  margin-top: 12rpx;
  padding: 12rpx 16rpx;
  background-color: var(--color-bg-input);
  border-radius: 8rpx;
}

.flow-progress__comment-user {
  font-size: 24rpx;
  color: var(--color-text-secondary);
}

.flow-progress__comment-text {
  font-size: 24rpx;
  color: var(--color-text-primary);
  line-height: 1.5;
}

.flow-progress__handler-time {
  font-size: 22rpx;
  color: var(--color-text-placeholder);
}

.flow-progress__time {
  font-size: 22rpx;
  color: var(--color-text-placeholder);
  margin-top: 8rpx;
  display: block;
}

.flow-progress__delay {
  font-size: 24rpx;
  color: var(--color-warning);
  margin-top: 8rpx;
  display: block;
}
</style>
