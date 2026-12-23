<template>
  <view class="flow-progress">
    <view v-if="loading" class="fp-loading">
      <zq-loading type="zq" size="60" vertical :text="t('common.loading')" />
    </view>

    <template v-else-if="filteredNodes && filteredNodes.length">
      <!-- 驳回记录 -->
      <view v-if="returns && returns.length" class="fp-returns">
        <view class="fp-returns__title">
          <zq-icon name="corner-down-left" :size="14" color="var(--color-warning)" />
          <text class="fp-returns__title-text">{{ t('workflow.returnRecords') }}</text>
        </view>
        <view v-for="(ret, ri) in returns" :key="ri" class="fp-returns__item">
          <text class="fp-returns__from">{{ ret.from_node_name }}</text>
          <zq-icon name="corner-down-left" :size="12" color="var(--color-warning)" />
          <text class="fp-returns__to">{{ ret.to_node_name }}</text>
          <text class="fp-returns__info">{{ ret.operator_name }} · {{ ret.time }}</text>
          <text v-if="ret.reason" class="fp-returns__reason">{{ ret.reason }}</text>
        </view>
      </view>

      <!-- 节点时间线 -->
      <view class="fp-timeline">
        <view
          v-for="(node, index) in filteredNodes"
          :key="node.id || index"
          class="fp-node"
          :class="[`fp-node--${node.status}`, { 'fp-node--last': index === filteredNodes.length - 1 }]"
        >
          <!-- 节点图标 -->
          <view class="fp-node__icon" :style="{ backgroundColor: getNodeBg(node.status), borderColor: getNodeColor(node.status) }">
            <zq-icon :name="getNodeIcon(node.type)" :size="14" :color="getNodeColor(node.status)" />
          </view>

          <!-- 连接线 -->
          <view v-if="index < filteredNodes.length - 1" class="fp-node__line" :class="`fp-node__line--${node.status}`" />

          <!-- 节点内容 -->
          <view class="fp-node__content">
            <view class="fp-node__header">
              <text class="fp-node__name">{{ getNodeName(node) }}</text>
              <view class="fp-tag" :class="`fp-tag--${getStatusTagType(node.status)}`">
                <text>{{ getStatusLabel(node.status) }}</text>
              </view>
              <text v-if="node.completed_at" class="fp-node__time">{{ node.completed_at }}</text>
            </view>

            <!-- 延时节点 -->
            <view v-if="node.type === 'delay' && node.status === 'active' && node.delay_until" class="fp-node__delay">
              <zq-icon name="clock" :size="12" color="var(--color-primary)" />
              <text class="fp-node__delay-text">{{ t('workflow.delayWaiting') }} {{ node.delay_until }}</text>
            </view>

            <!-- 处理人 + 额外操作 -->
            <view v-if="hasHandlerDetails(node)" class="fp-node__handlers">
              <view class="fp-handlers-list">
                <view
                  v-for="handler in node.handlers"
                  :key="handler.user_id || handler.label_key || handler.user_name"
                  class="fp-handler"
                  :class="{ 'fp-handler--matrix-status': isMatrixStatusHandler(handler) }"
                >
                  <view
                    v-if="isMatrixStatusHandler(handler)"
                    class="fp-matrix-notice"
                    :class="`fp-matrix-notice--${getMatrixStatusVariant(handler)}`"
                  >
                    <zq-icon name="alert-circle" :size="16" :color="getMatrixStatusIconColor(handler)" />
                    <view class="fp-matrix-notice__content">
                      <text class="fp-matrix-notice__title">{{ getMatrixStatusTitle(handler) }}</text>
                      <text
                        v-if="getMatrixStatusHint(handler)"
                        class="fp-matrix-notice__hint"
                      >{{ getMatrixStatusHint(handler) }}</text>
                      <view v-if="handler.status === 'pending'" class="fp-tag fp-tag--warning fp-matrix-notice__tag">
                        <text>{{ t('workflow.handlerStatus.pending') }}</text>
                      </view>
                    </view>
                  </view>
                  <template v-else>
                    <view v-if="handler.user_id" class="fp-handler__user">
                      <zq-user-avatar
                        :user-id="handler.user_id"
                        :name="handler.user_name"
                        :size="52"
                        :font-size="20"
                      />
                      <text class="fp-handler__name">{{ getHandlerDisplayName(handler) }}</text>
                    </view>
                    <view v-else class="fp-handler__system">
                      <text class="fp-handler__system-text">{{ getHandlerDisplayName(handler) }}</text>
                    </view>
                    <text v-if="handler.handled_at" class="fp-handler__time">{{ handler.handled_at }}</text>
                    <view v-if="handler.action" class="fp-tag" :class="`fp-tag--${getActionTagType(handler.action)}`">
                      <text>{{ getActionLabel(handler.action) }}</text>
                    </view>
                    <view v-else-if="handler.status === 'pending'" class="fp-tag fp-tag--warning">
                      <text>{{ t('workflow.handlerStatus.pending') }}</text>
                    </view>
                    <view v-else-if="handler.status === 'waiting'" class="fp-tag fp-tag--info">
                      <text>{{ t('workflow.handlerStatus.waiting') }}</text>
                    </view>
                    <view v-else-if="handler.status === 'copied'" class="fp-tag fp-tag--success">
                      <text>{{ t('workflow.handlerStatus.handled') }}</text>
                    </view>
                    <view v-else-if="handler.status === 'skipped'" class="fp-tag fp-tag--info">
                      <text>{{ t('workflow.nodeStatus.skipped') }}</text>
                    </view>
                  </template>
                </view>
              </view>

              <!-- 处理意见 -->
              <view v-for="handler in node.handlers.filter(h => h.comment || h.signature_file_id)" :key="`c-${handler.user_id || handler.label_key || handler.action}`" class="fp-comment">
                <view v-if="handler.comment" class="fp-comment__content">
                  <text class="fp-comment__user">{{ getHandlerDisplayName(handler) }}：</text>
                  <text class="fp-comment__text">{{ formatLogComment(handler.comment) }}</text>
                </view>
                <!-- 签名图片 -->
                <view v-if="handler.signature_file_id" class="fp-signature">
                  <text class="fp-signature__label">{{ t('workflow.signature') }}:</text>
                  <image
                    class="fp-signature__image"
                    :src="signatureUrls[handler.signature_file_id] || ''"
                    mode="aspectFit"
                    @click="previewSignature(handler.signature_file_id)"
                  />
                </view>
              </view>

              <!-- 额外操作（过滤加签/转交/委派，已在handlers中显示） -->
              <view
                v-for="(action, ai) in (node.extra_actions || []).filter(a => !['add_sign','reduce_sign','transfer','delegate'].includes(a.type))"
                :key="`a-${ai}`"
                class="fp-extra-action"
              >
                <view class="fp-extra-action__row">
                  <zq-user-avatar
                    :user-id="action.from_user_id"
                    :name="action.from_user_name"
                    :size="36"
                    :font-size="14"
                  />
                  <text class="fp-extra-action__user">{{ action.from_user_name }}</text>
                  <view class="fp-tag" :class="`fp-tag--${getExtraActionTagType(action.type)}`">
                    <text>{{ getExtraActionLabel(action) }}</text>
                  </view>
                  <template v-if="action.type !== 'return' && action.to_user_id">
                    <text class="fp-extra-action__arrow">→</text>
                    <zq-user-avatar
                      :user-id="action.to_user_id"
                      :name="action.to_user_name"
                      :size="36"
                      :font-size="14"
                    />
                    <text class="fp-extra-action__user">{{ action.to_user_name }}</text>
                  </template>
                  <template v-else-if="action.type === 'return'">
                    <text class="fp-extra-action__arrow">→</text>
                    <text class="fp-extra-action__target">{{ action.to_user_name }}</text>
                  </template>
                  <text class="fp-extra-action__time">{{ action.time }}</text>
                </view>
                <view v-if="action.comment" class="fp-extra-action__comment">
                  <text>{{ action.comment }}</text>
                </view>
              </view>
            </view>
          </view>
        </view>
      </view>
    </template>

    <view v-else class="fp-empty">
      <zq-empty :description="t('workflow.noProgress')" />
    </view>
  </view>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { getFileUrl } from '@/composables/useFileUrl'

const props = defineProps({
  progress: { type: Object, default: null },
  nodes: { type: Array, default: null },
  loading: { type: Boolean, default: false },
})

const { t } = useI18n()

// 签名图片URL缓存
const signatureUrls = ref({})

// 加载签名图片URL
async function loadSignatureUrls(nodes) {
  const fileIds = []
  for (const node of nodes) {
    for (const handler of (node.handlers || [])) {
      if (handler.signature_file_id) {
        fileIds.push(handler.signature_file_id)
      }
    }
  }
  
  if (fileIds.length === 0) return
  
  // 并行加载所有签名图片URL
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
  
  // 更新缓存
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

// 监听节点变化，加载签名图片
watch(
  () => props.progress?.nodes || props.nodes,
  (nodes) => {
    if (nodes && nodes.length) {
      loadSignatureUrls(nodes)
    }
  },
  { immediate: true }
)

const VISIBLE_NODE_TYPES = new Set(['start', 'approval', 'handle', 'copy', 'delay', 'ai_workflow', 'end'])

const allNodes = computed(() => props.progress?.nodes || props.nodes || [])
const returns = computed(() => props.progress?.returns || [])
const filteredNodes = computed(() => allNodes.value.filter(n => VISIBLE_NODE_TYPES.has(n.type)))

const NODE_ICON = {
  start: 'play', end: 'square', approval: 'user', handle: 'user',
  copy: 'forward', condition: 'git-branch', parallel: 'users',
  delay: 'clock', notify: 'forward', service: 'circle', subflow: 'git-branch',
  ai_workflow: 'cpu',
}

const STATUS_CONFIG = {
  completed: { color: 'var(--color-success)', bg: 'rgba(34,197,94,0.12)',    tagType: 'success' },
  active:    { color: 'var(--color-primary)', bg: 'rgba(59,130,246,0.12)',   tagType: 'primary' },
  rejected:  { color: 'var(--color-error)',   bg: 'rgba(239,68,68,0.12)',    tagType: 'danger'  },
  skipped:   { color: 'var(--color-text-placeholder)', bg: 'rgba(156,163,175,0.08)', tagType: 'info' },
  pending:   { color: 'var(--color-text-placeholder)', bg: 'rgba(156,163,175,0.06)', tagType: 'info' },
}

const ACTION_TAG_TYPE = {
  approve: 'success', reject: 'danger', return: 'warning',
  transfer: 'warning', delegate: 'info', handle: 'success', add_sign: 'warning',
  start: 'info',
  ai_workflow_start: 'info',
  ai_workflow_call: 'info',
}

const EXTRA_ACTION_TAG_TYPE = {
  add_sign: 'warning', reduce_sign: 'danger', transfer: 'warning', delegate: 'info', return: 'danger',
}

function getNodeIcon(type) { return NODE_ICON[type] || 'circle' }
function getNodeColor(status) { return STATUS_CONFIG[status]?.color || 'var(--color-text-placeholder)' }
function getNodeBg(status) { return STATUS_CONFIG[status]?.bg || 'rgba(156,163,175,0.06)' }
function getStatusTagType(status) { return STATUS_CONFIG[status]?.tagType || 'info' }

function getStatusLabel(status) {
  const key = `workflow.nodeStatus.${status}`
  const r = t(key); return r === key ? status : r
}

function getNodeName(node) {
  if (node.type === 'start' || node.type === 'end' || node.type === 'ai_workflow') {
    const key = `workflow.nodeTypes.${node.type}`
    const r = t(key); return r === key ? node.name : r
  }
  return node.name
}

function formatLogComment(comment) {
  return String(comment || '').replace(/^AI 流程编排/, '流程编排')
}

function getActionLabel(action) {
  const key = `workflow.actions.${action}`
  const r = t(key); return r === key ? action : r
}

function getActionTagType(action) { return ACTION_TAG_TYPE[action] || 'info' }

function getExtraActionLabel(action) {
  if (action.type === 'add_sign') {
    const key = `workflow.signTypes.${action.sign_type}`
    const r = t(key); return r === key ? getActionLabel('add_sign') : r
  }
  return getActionLabel(action.type)
}

function getExtraActionTagType(type) { return EXTRA_ACTION_TAG_TYPE[type] || 'info' }
function hasHandlerDetails(node) { return (node.handlers?.length > 0) || (node.extra_actions?.length > 0) }
function getInitial(name) { return name ? name.charAt(0) : '?' }

function getHandlerDisplayName(handler) {
  if (handler.label_key) {
    const key = `workflow.${handler.label_key}`
    let base = t(key, handler.label_params || {})
    if (base === key) {
      base = handler.user_name
    }
    if (base) return base
  }
  return handler.user_name || t('workflow.systemAuto')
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
</script>

<style lang="scss" scoped>
.flow-progress { min-height: 100rpx; }

.fp-loading {
  display: flex;
  justify-content: center;
  padding: 48rpx 0;
}

.fp-empty { padding: 48rpx 0; }

/* 驳回记录 */
.fp-returns {
  background-color: rgba(234, 179, 8, 0.08);
  border-radius: 12rpx;
  padding: 16rpx 20rpx;
  margin-bottom: 24rpx;
}

.fp-returns__title {
  display: flex;
  align-items: center;
  gap: 8rpx;
  margin-bottom: 12rpx;
}

.fp-returns__title-text {
  font-size: 24rpx;
  font-weight: 500;
  color: var(--color-warning);
}

.fp-returns__item {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8rpx;
  padding: 8rpx 0;
  border-top: 1rpx dashed rgba(234, 179, 8, 0.3);
  font-size: 22rpx;
}

.fp-returns__from,
.fp-returns__to { font-weight: 500; color: var(--color-text-primary); }
.fp-returns__info { color: var(--color-text-secondary); }
.fp-returns__reason {
  flex-basis: 100%;
  padding-left: 20rpx;
  color: var(--color-text-secondary);
  font-style: italic;
}

/* 时间线 */
.fp-timeline { position: relative; }

.fp-node {
  position: relative;
  display: flex;
  padding-bottom: 32rpx;

  &--last { padding-bottom: 0; }
  &--skipped {
    .fp-node__icon { opacity: 0.5; }
    .fp-node__content { opacity: 0.6; }
  }
  &--pending .fp-node__icon { border-style: dashed !important; }
}

.fp-node__icon {
  z-index: 1;
  display: flex;
  flex-shrink: 0;
  align-items: center;
  justify-content: center;
  width: 48rpx;
  height: 48rpx;
  border-radius: 50%;
  border: 2rpx solid;
}

.fp-node__line {
  position: absolute;
  top: 48rpx;
  bottom: 0;
  left: 23rpx;
  width: 2rpx;
  background-color: var(--color-divider);

  &--completed { background-color: rgba(34, 197, 94, 0.4); }
  &--active { background: linear-gradient(to bottom, rgba(59,130,246,0.4) 0%, var(--color-divider) 100%); }
}

.fp-node__content {
  flex: 1;
  min-width: 0;
  margin-left: 16rpx;
}

.fp-node__header {
  display: flex;
  align-items: center;
  gap: 10rpx;
  min-height: 48rpx;
  flex-wrap: wrap;
}

.fp-node__name {
  font-size: 26rpx;
  font-weight: 500;
  color: var(--color-text-primary);
}

.fp-node__time {
  margin-left: auto;
  font-size: 20rpx;
  color: var(--color-text-secondary);
}

.fp-node__delay {
  display: flex;
  align-items: center;
  gap: 8rpx;
  padding: 10rpx 14rpx;
  margin-top: 10rpx;
  background-color: rgba(59, 130, 246, 0.08);
  border-radius: 8rpx;
}

.fp-node__delay-text {
  font-size: 22rpx;
  color: var(--color-primary);
}

.fp-node__handlers {
  margin-top: 12rpx;
  background-color: var(--color-bg-page);
  border-radius: 40rpx;
  padding: 14rpx 16rpx;
}

.fp-handlers-list {
  display: flex;
  flex-wrap: wrap;
  gap: 16rpx;
}

.fp-handler {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 6rpx;
  min-width: 80rpx;
}

.fp-handler--matrix-status {
  width: 100%;
  min-width: 0;
  align-items: stretch;
}

.fp-matrix-notice {
  display: flex;
  gap: 12rpx;
  align-items: flex-start;
  width: 100%;
  padding: 16rpx 20rpx;
  border-radius: 12rpx;
  border: 1rpx solid transparent;
}

.fp-matrix-notice--warning {
  background-color: rgba(234, 179, 8, 0.08);
  border-color: rgba(234, 179, 8, 0.25);
}

.fp-matrix-notice--info {
  background-color: rgba(156, 163, 175, 0.08);
  border-color: rgba(156, 163, 175, 0.25);
}

.fp-matrix-notice__content {
  flex: 1;
  min-width: 0;
}

.fp-matrix-notice__title {
  display: block;
  font-size: 24rpx;
  font-weight: 500;
  line-height: 1.6;
  color: var(--color-text-primary);
  word-break: break-word;
}

.fp-matrix-notice__hint {
  display: block;
  margin-top: 6rpx;
  font-size: 22rpx;
  line-height: 1.5;
  color: var(--color-text-secondary);
}

.fp-matrix-notice__tag {
  margin-top: 12rpx;
  align-self: flex-start;
}

.fp-handler__avatar {
  width: 52rpx;
  height: 52rpx;
  border-radius: 50%;
  background-color: var(--color-primary);
  display: flex;
  align-items: center;
  justify-content: center;

  &--sm { width: 36rpx; height: 36rpx; }
}

.fp-handler__avatar-text {
  font-size: 20rpx;
  color: #fff;
  font-weight: 600;
}

.fp-handler__user {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 6rpx;
}

.fp-handler__system {
  display: flex;
  align-items: center;
  justify-content: center;
  min-width: 120rpx;
  padding: 8rpx 16rpx;
  background-color: var(--color-bg-input);
  border-radius: 8rpx;
}

.fp-handler__system-text {
  font-size: 22rpx;
  color: var(--color-text-secondary);
}

.fp-handler__name {
  font-size: 20rpx;
  color: var(--color-text-primary);
  max-width: 80rpx;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  text-align: center;
}

.fp-handler__time {
  font-size: 18rpx;
  color: var(--color-text-placeholder);
}

.fp-tag {
  border-radius: 6rpx;
  padding: 2rpx 10rpx;
  font-size: 20rpx;

  &--primary { background-color: rgba(59,130,246,0.12); color: var(--color-primary); }
  &--success { background-color: rgba(34,197,94,0.12);  color: var(--color-success); }
  &--danger  { background-color: rgba(239,68,68,0.12);  color: var(--color-error); }
  &--warning { background-color: rgba(234,179,8,0.12);  color: var(--color-warning); }
  &--info    { background-color: rgba(156,163,175,0.12); color: var(--color-text-secondary); }
}

.fp-comment {
  padding: 8rpx 12rpx;
  margin-top: 12rpx;
  background-color: var(--color-bg-card);
  border-radius: 20rpx;
  font-size: 22rpx;
  line-height: 1.5;
}

.fp-comment__content {
  display: flex;
  flex-wrap: wrap;
}

.fp-comment__user { font-weight: 500; color: var(--color-text-primary); }
.fp-comment__text { color: var(--color-text-primary); }

/* 签名图片 */
.fp-signature {
  display: flex;
  align-items: flex-start;
  gap: 8rpx;
  margin-top: 8rpx;
}

.fp-signature__label {
  flex-shrink: 0;
  font-size: 22rpx;
  color: var(--color-text-secondary);
}

.fp-signature__image {
  width: 160rpx;
  height: 80rpx;
  border-radius: 8rpx;
  background-color: #ffffff;
}

.fp-extra-action {
  padding: 10rpx 0;
  border-top: 1rpx dashed var(--color-divider);
  margin-top: 10rpx;
}

.fp-extra-action__row {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8rpx;
}

.fp-extra-action__user {
  font-size: 22rpx;
  color: var(--color-text-primary);
}

.fp-extra-action__arrow {
  font-size: 22rpx;
  color: var(--color-text-secondary);
}

.fp-extra-action__target {
  font-size: 22rpx;
  font-weight: 500;
  color: var(--color-primary);
}

.fp-extra-action__time {
  margin-left: auto;
  font-size: 20rpx;
  color: var(--color-text-secondary);
}

.fp-extra-action__comment {
  padding: 6rpx 10rpx;
  margin-top: 8rpx;
  margin-left: 44rpx;
  background-color: var(--color-bg-card);
  border-radius: 6rpx;
  font-size: 22rpx;
  color: var(--color-text-primary);
}
</style>
