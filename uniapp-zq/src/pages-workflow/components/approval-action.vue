<template>
  <!-- 已处理状态 -->
  <view v-if="isTaskHandled" class="action-bar action-bar--handled" :style="themeVars">
    <view class="action-bar__handled">
      <view class="handled-status">
        <view class="handled-status__icon" :class="`handled-status__icon--${statusType}`">
          <zq-icon :name="statusIcon" :size="18" color="#fff" />
        </view>
        <text class="handled-status__text">{{ statusText }}</text>
      </view>
      <text v-if="handledAt" class="handled-status__time">{{ formatTime(handledAt) }}</text>
    </view>
  </view>

  <!-- 未处理状态 -->
  <view v-else class="action-bar" :style="themeVars">
    <view class="action-bar__inner">
      <!-- 抄送：标记已读 -->
      <template v-if="taskType === 'copy'">
        <zq-button type="primary" block :text="t('workflow.markRead')" :loading="submitting" @click="emit('mark-read')" />
      </template>

      <!-- 修改（驳回后重新提交） -->
      <template v-else-if="taskType === 'revise'">
        <zq-button type="primary" block :text="t('workflow.resubmit')" :loading="submitting" @click="openRevisePopup" />
      </template>

      <!-- 办理 -->
      <template v-else-if="taskType === 'handle'">
        <zq-button type="primary" block :text="t('workflow.handle')" :loading="submitting" @click="openActionPopup('handle')" />
      </template>

      <!-- 审批 -->
      <template v-else>
        <view v-if="extraActions.length" class="action-bar__more" @click="showMore = true">
          <zq-icon name="more-horizontal" :size="22" color="var(--color-text-secondary)" />
        </view>
        <view class="action-bar__btns">
          <view v-if="hasAction('reject')" class="action-bar__btn">
            <zq-button
              type="danger"
              plain
              block
              :text="t('workflow.reject')"
              :loading="submitting"
              @click="openActionPopup('reject')"
            />
          </view>
          <view v-if="hasAction('approve')" class="action-bar__btn">
            <zq-button
              type="primary"
              block
              :text="t('workflow.approve')"
              :loading="submitting"
              @click="openActionPopup('approve')"
            />
          </view>
        </view>
      </template>
    </view>

    <!-- 更多操作弹出层 -->
    <zq-action-sheet
      :show="showMore"
      :actions="extraActionItems"
      :cancel-text="t('common.cancel')"
      @update:show="showMore = $event"
      @select="handleExtraAction"
    />

    <!-- 操作弹窗 -->
    <zq-popup :show="showActionPopup" position="bottom" round @update:show="showActionPopup = $event">
      <view class="action-popup" :style="themeVars">
        <view class="action-popup__header">
          <text class="action-popup__title">{{ actionPopupTitle }}</text>
          <view class="action-popup__close" @click="showActionPopup = false">
            <zq-icon name="x" :size="20" color="var(--color-text-secondary)" />
          </view>
        </view>

        <scroll-view scroll-y class="action-popup__scroll">
          <!-- 驳回原因（revise 时显示） -->
          <view v-if="pendingAction === 'revise' && lastReturnLog" class="action-popup__return-reason">
            <view class="return-reason__header">
              <text class="return-reason__title">{{ t('workflow.returnReason') }}</text>
              <text class="return-reason__operator">{{ lastReturnLog.operator_name }}</text>
            </view>
            <text class="return-reason__content">{{ lastReturnLog.comment || '-' }}</text>
          </view>

          <!-- 退回目标选择 -->
          <view v-if="pendingAction === 'return'" class="action-popup__section">
            <text class="action-popup__label">{{ t('workflow.returnTo') }}</text>
            <view class="action-popup__radio-group">
              <view class="action-popup__radio-item" @click="returnTo = 'initiator'">
                <zq-radio name="initiator" :model-value="returnTo" />
                <text class="action-popup__radio-text">{{ t('workflow.returnToInitiator') }}</text>
              </view>
              <view class="action-popup__radio-item" @click="returnTo = 'previous'">
                <zq-radio name="previous" :model-value="returnTo" />
                <text class="action-popup__radio-text">{{ t('workflow.returnToPrevious') }}</text>
              </view>
            </view>
          </view>

          <!-- 转办人选择 -->
          <view v-if="pendingAction === 'transfer'" class="action-popup__section">
            <text class="action-popup__label">{{ t('workflow.transferTo') }}</text>
            <zq-user-selector
              v-model="transferToUser"
              :border="false"
              :placeholder="t('workflow.selectTransferUser')"
            />
          </view>

          <!-- 委派人选择 -->
          <view v-if="pendingAction === 'delegate'" class="action-popup__section">
            <text class="action-popup__label">{{ t('workflow.delegateTo') }}</text>
            <zq-user-selector
              v-model="delegateToUser"
              :border="false"
              :placeholder="t('workflow.selectDelegateUser')"
            />
          </view>

          <!-- 加签选项 -->
          <template v-if="pendingAction === 'add_sign'">
            <view class="action-popup__section">
              <text class="action-popup__label">{{ t('workflow.signType') }}</text>
              <view class="action-popup__radio-group">
                <view class="action-popup__radio-item" @click="signType = 'before'">
                  <zq-radio name="before" :model-value="signType" />
                  <text class="action-popup__radio-text">{{ t('workflow.signBefore') }}</text>
                </view>
                <view class="action-popup__radio-item" @click="signType = 'after'">
                  <zq-radio name="after" :model-value="signType" />
                  <text class="action-popup__radio-text">{{ t('workflow.signAfter') }}</text>
                </view>
              </view>
            </view>
            <view class="action-popup__section">
              <text class="action-popup__label">{{ t('workflow.signUsers') }}</text>
              <zq-user-selector
                v-model="addSignUsers"
                multiple
                :border="false"
                :placeholder="t('workflow.selectSignUser')"
              />
            </view>
          </template>

          <!-- 签名（通过时需要签名） -->
          <view v-if="requireSignature && pendingAction === 'approve'" class="action-popup__section">
            <view class="action-popup__label-row">
              <text class="action-popup__label">{{ t('workflow.signature') }}</text>
              <text class="action-popup__required">*</text>
            </view>
            <zq-signature
              v-model="signature"
              :height="300"
              :placeholder="t('workflow.signaturePlaceholder')"
              :border="false"
            />
          </view>

          <!-- 意见输入 -->
          <view class="action-popup__section">
            <view class="action-popup__label-row">
              <text class="action-popup__label">{{ commentLabel }}</text>
              <text v-if="isCommentRequired" class="action-popup__required">*</text>
            </view>
            <zq-textarea
              v-model="comment"
              :placeholder="commentPlaceholder"
              :maxlength="500"
              :rows="4"
            />
          </view>
        </scroll-view>

        <view class="action-popup__footer">
          <zq-button type="primary" block :text="t('common.confirm')" :loading="submitting" @click="submitAction" />
        </view>
      </view>
    </zq-popup>
  </view>
</template>

<script setup>
import { ref, computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { useTheme } from '@/composables/useTheme'
import ZqUserSelector from '@/components/zq-ui/zq-user-selector/zq-user-selector.vue'

const { t } = useI18n()
const { themeVars } = useTheme()

const props = defineProps({
  taskType: { type: String, default: 'approval' },
  taskStatus: { type: String, default: 'pending' },
  cancelReason: { type: String, default: '' },
  actionPermissions: { type: Array, default: () => [] },
  requireSignature: { type: Boolean, default: false },
  requireApproveComment: { type: Boolean, default: false },
  requireRejectComment: { type: Boolean, default: true },
  submitting: { type: Boolean, default: false },
  lastReturnLog: { type: Object, default: null },
  handledAt: { type: String, default: '' },
})

// 已处理的任务状态
const HANDLED_STATUSES = ['approved', 'rejected', 'returned', 'transferred', 'delegated', 'handled', 'canceled', 'read']
const isTaskHandled = computed(() => HANDLED_STATUSES.includes(props.taskStatus))

// 是否为或签自动取消
const isOrSignCanceled = computed(() => props.taskStatus === 'canceled' && props.cancelReason === 'or_sign')

// 状态类型（用于样式）
const statusType = computed(() => {
  if (isOrSignCanceled.value) return 'info'
  const typeMap = {
    approved: 'success',
    handled: 'success',
    read: 'success',
    rejected: 'danger',
    canceled: 'danger',
    returned: 'warning',
    transferred: 'info',
    delegated: 'info',
  }
  return typeMap[props.taskStatus] || 'info'
})

// 状态图标
const statusIcon = computed(() => {
  if (isOrSignCanceled.value) return 'user-check'
  const iconMap = {
    approved: 'check',
    handled: 'check',
    read: 'check',
    rejected: 'x',
    canceled: 'x',
    returned: 'corner-down-left',
    transferred: 'arrow-right',
    delegated: 'user-check',
  }
  return iconMap[props.taskStatus] || 'check'
})

// 状态文字
const statusText = computed(() => {
  if (isOrSignCanceled.value) return t('workflow.status.orSignCanceled')
  const textMap = {
    approved: t('workflow.status.approved'),
    handled: t('workflow.status.handled'),
    read: t('workflow.status.read'),
    rejected: t('workflow.status.rejected'),
    canceled: t('workflow.status.canceled'),
    returned: t('workflow.status.returned'),
    transferred: t('workflow.status.transferred'),
    delegated: t('workflow.status.delegated'),
  }
  return textMap[props.taskStatus] || t('workflow.status.handled')
})

// 格式化时间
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

  const year = date.getFullYear()
  const month = String(date.getMonth() + 1).padStart(2, '0')
  const day = String(date.getDate()).padStart(2, '0')
  const hour = String(date.getHours()).padStart(2, '0')
  const minute = String(date.getMinutes()).padStart(2, '0')
  return `${year}-${month}-${day} ${hour}:${minute}`
}

const emit = defineEmits(['approve', 'reject', 'return', 'transfer', 'delegate', 'add-sign', 'handle', 'mark-read', 'revise'])

const showMore = ref(false)
const showActionPopup = ref(false)
const pendingAction = ref('')
const signature = ref('') // 签名数据
const comment = ref('')
const returnTo = ref('initiator')
const transferToUser = ref('')
const delegateToUser = ref('')
const addSignUsers = ref([])
const signType = ref('before')

function hasAction(action) {
  if (!props.actionPermissions.length) {
    return ['approve', 'reject'].includes(action)
  }
  const perm = props.actionPermissions.find(p => p.action === action)
  return perm ? perm.enabled !== false : false
}

const extraActions = computed(() => {
  const all = ['return', 'transfer', 'delegate', 'add_sign']
  return all.filter(a => hasAction(a))
})

const extraActionItems = computed(() => {
  const labelMap = {
    reject: t('workflow.reject'),
    return: t('workflow.returnAction'),
    transfer: t('workflow.transfer'),
    delegate: t('workflow.delegate'),
    add_sign: t('workflow.addSign'),
  }
  return extraActions.value.map(a => ({ name: labelMap[a] || a, value: a }))
})

const actionPopupTitle = computed(() => {
  const map = {
    approve: t('workflow.approve'),
    reject: t('workflow.reject'),
    return: t('workflow.returnAction'),
    transfer: t('workflow.transfer'),
    delegate: t('workflow.delegate'),
    add_sign: t('workflow.addSign'),
    handle: t('workflow.handle'),
    revise: t('workflow.resubmit'),
  }
  return map[pendingAction.value] || t('workflow.comment')
})

const isCommentRequired = computed(() => {
  if (pendingAction.value === 'approve') {
    return props.requireApproveComment
  }
  if (['reject', 'return'].includes(pendingAction.value)) {
    return props.requireRejectComment
  }
  return false
})

const commentLabel = computed(() => {
  const map = {
    approve: t('workflow.comment'),
    reject: t('workflow.rejectReason'),
    return: t('workflow.returnReason'),
    transfer: t('workflow.transferComment'),
    delegate: t('workflow.delegateComment'),
    add_sign: t('workflow.signComment'),
    handle: t('workflow.handleComment'),
    revise: t('workflow.modifyComment'),
  }
  return map[pendingAction.value] || t('workflow.comment')
})

const commentPlaceholder = computed(() => {
  if (isCommentRequired.value) {
    const requiredMap = {
      approve: t('workflow.commentRequiredPlaceholder'),
      reject: t('workflow.rejectRequiredPlaceholder'),
      return: t('workflow.returnRequiredPlaceholder'),
    }
    return requiredMap[pendingAction.value] || t('workflow.commentRequiredPlaceholder')
  }
  const map = {
    approve: t('workflow.approvePlaceholder'),
    reject: t('workflow.rejectPlaceholder'),
    return: t('workflow.returnPlaceholder'),
    transfer: t('workflow.transferPlaceholder'),
    delegate: t('workflow.delegatePlaceholder'),
    add_sign: t('workflow.signPlaceholder'),
    handle: t('workflow.handlePlaceholder'),
    revise: t('workflow.modifyPlaceholder'),
  }
  return map[pendingAction.value] || t('workflow.commentPlaceholder')
})

function resetActionState() {
  comment.value = ''
  returnTo.value = 'initiator'
  transferToUser.value = ''
  delegateToUser.value = ''
  addSignUsers.value = []
  signType.value = 'before'
}

function openActionPopup(action) {
  pendingAction.value = action
  resetActionState()
  showActionPopup.value = true
}

function openRevisePopup() {
  pendingAction.value = 'revise'
  resetActionState()
  showActionPopup.value = true
}

function handleExtraAction(data) {
  showMore.value = false
  // zq-action-sheet 的 @select 事件传递 { item, index }
  const actionValue = data.item?.value || data.value
  openActionPopup(actionValue)
}

function submitAction() {
  const action = pendingAction.value

  // 校验：意见必填（按节点配置）
  if (isCommentRequired.value && !comment.value.trim()) {
    uni.showToast({ title: t('workflow.commentRequired'), icon: 'none' })
    return
  }

  // 校验：转办必选人
  if (action === 'transfer' && !transferToUser.value) {
    uni.showToast({ title: t('workflow.selectTransferUser'), icon: 'none' })
    return
  }

  // 校验：委派必选人
  if (action === 'delegate' && !delegateToUser.value) {
    uni.showToast({ title: t('workflow.selectDelegateUser'), icon: 'none' })
    return
  }

  // 校验：加签必选人
  if (action === 'add_sign' && (!addSignUsers.value || !addSignUsers.value.length)) {
    uni.showToast({ title: t('workflow.selectSignUser'), icon: 'none' })
    return
  }

  // 校验：通过时需要签名
  if (action === 'approve' && props.requireSignature && !signature.value) {
    uni.showToast({ title: t('workflow.signatureRequired'), icon: 'none' })
    return
  }

  showActionPopup.value = false

  if (action === 'approve') {
    emit('approve', { action: 'approve', comment: comment.value.trim(), signature: signature.value || undefined })
  } else if (action === 'reject') {
    emit('reject', { action: 'reject', comment: comment.value.trim() })
  } else if (action === 'return') {
    emit('return', { action: 'return', comment: comment.value.trim(), return_to: returnTo.value })
  } else if (action === 'transfer') {
    emit('transfer', { to_user_id: transferToUser.value, comment: comment.value.trim() })
  } else if (action === 'delegate') {
    emit('delegate', { to_user_id: delegateToUser.value, comment: comment.value.trim() })
  } else if (action === 'add_sign') {
    emit('add-sign', { sign_type: signType.value, to_user_ids: addSignUsers.value, comment: comment.value.trim() })
  } else if (action === 'handle') {
    emit('handle', { comment: comment.value.trim() })
  } else if (action === 'revise') {
    emit('revise', { comment: comment.value.trim() })
  }
}
</script>

<style lang="scss" scoped>
.action-bar {
  background-color: var(--color-bg-card);
  border-top: 1rpx solid var(--color-border);
  padding-bottom: env(safe-area-inset-bottom);
  flex-shrink: 0;
}

.action-bar__inner {
  display: flex;
  flex-direction: row;
  align-items: center;
  justify-content: flex-start;
  padding: 16rpx 24rpx;
  box-sizing: border-box;
  width: 100%;
}

.action-bar__more {
  width: 72rpx;
  min-width: 72rpx;
  height: 72rpx;
  border-radius: 50%;
  background-color: var(--color-bg-page);
  display: flex;
  flex-direction: row;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  margin-right: 16rpx;
}

.action-bar__btns {
  flex: 1;
  display: flex;
  flex-direction: row;
  flex-wrap: nowrap;
  align-items: center;
  justify-content: flex-end;
}

.action-bar__btn {
  flex: 1;
  min-width: 0;
  margin-left: 16rpx;
}

.action-bar__btn:first-child {
  margin-left: 0;
}


/* 操作弹窗 */
.action-popup {
  background-color: var(--color-bg-card);
  border-radius: 40rpx 40rpx 0 0;
  padding: 32rpx 24rpx;
  max-height: 80vh;
  display: flex;
  flex-direction: column;
}

.action-popup__header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 24rpx;
  flex-shrink: 0;
}

.action-popup__title {
  font-size: 32rpx;
  font-weight: 600;
  color: var(--color-text-primary);
}

.action-popup__close {
  padding: 8rpx;
}

.action-popup__scroll {
  flex: 1;
  max-height: 60vh;
}

.action-popup__section {
  margin: 0 16rpx 24rpx 16rpx;
}

.action-popup__label-row {
  display: flex;
  align-items: center;
  gap: 4rpx;
  margin-bottom: 12rpx;
}

.action-popup__label {
  font-size: 26rpx;
  font-weight: 500;
  color: var(--color-text-primary);
  margin-bottom: 12rpx;
}

.action-popup__label-row .action-popup__label {
  margin-bottom: 0;
}

.action-popup__required {
  color: var(--color-error);
  font-size: 28rpx;
}

.action-popup__radio-group {
  display: flex;
  gap: 32rpx;
}

.action-popup__radio-item {
  display: flex;
  align-items: center;
  gap: 8rpx;
  padding: 12rpx 0;
}

.action-popup__radio-text {
  font-size: 28rpx;
  color: var(--color-text-primary);
}

/* 驳回原因 */
.action-popup__return-reason {
  background-color: var(--color-bg-page);
  border-radius: 12rpx;
  padding: 20rpx;
  margin-bottom: 24rpx;
  border-left: 6rpx solid var(--color-warning);
}

.return-reason__header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 12rpx;
}

.return-reason__title {
  font-size: 26rpx;
  font-weight: 500;
  color: var(--color-text-primary);
}

.return-reason__operator {
  font-size: 24rpx;
  color: var(--color-text-secondary);
}

.return-reason__content {
  font-size: 26rpx;
  line-height: 1.6;
  color: var(--color-text-secondary);
}

.action-popup__footer {
  padding-top: 24rpx;
  flex-shrink: 0;
}

/* 已处理状态 */
.action-bar--handled {
  background-color: var(--color-bg-card);
  min-height: 106rpx;
}

.action-bar__handled {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 100%;
  gap: 12rpx;
  padding: 30rpx;
}

.handled-status {
  display: flex;
  align-items: center;
  gap: 12rpx;
}

.handled-status__icon {
  width: 40rpx;
  height: 40rpx;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
}

.handled-status__icon--success {
  background-color: var(--color-success);
}

.handled-status__icon--danger {
  background-color: var(--color-error);
}

.handled-status__icon--warning {
  background-color: var(--color-warning);
}

.handled-status__icon--info {
  background-color: var(--color-primary);
}

.handled-status__text {
  font-size: 28rpx;
  font-weight: 500;
  color: var(--color-text-secondary);
}

.handled-status__time {
  font-size: 24rpx;
  color: var(--color-text-placeholder);
}

.handled-status__time::before {
  content: '·';
  margin-right: 12rpx;
}
</style>
