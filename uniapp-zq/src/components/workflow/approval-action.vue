<template>
  <view class="ap-action">
    <!-- 主操作按钮栏 -->
    <view class="ap-action__bar">
      <template v-if="taskType === 'copy'">
        <zq-button type="primary" block @click="handleMarkRead">
          {{ t('workflow.markRead') }}
        </zq-button>
      </template>
      <template v-else-if="taskType === 'revise'">
        <zq-button type="default" block @click="$emit('cancel')">
          {{ t('common.cancel') }}
        </zq-button>
        <zq-button type="primary" block :loading="submitting" @click="handleRevise">
          {{ t('workflow.resubmit') }}
        </zq-button>
      </template>
      <template v-else>
        <zq-button
          v-if="isActionEnabled('approve')"
          type="primary"
          block
          :loading="submitting && currentAction === 'approve'"
          @click="openActionPopup('approve')"
        >
          {{ t('workflow.approve') }}
        </zq-button>
        <zq-button
          v-if="isActionEnabled('reject')"
          type="danger"
          plain
          block
          :loading="submitting && currentAction === 'reject'"
          @click="openActionPopup('reject')"
        >
          {{ t('workflow.reject') }}
        </zq-button>
        <view
          v-if="hasMoreActions"
          class="ap-action__more"
          @click="showMoreActions = true"
        >
          <zq-icon name="more-horizontal" :size="20" color="var(--color-text-secondary)" />
        </view>
      </template>
    </view>

    <!-- 审批意见弹窗 -->
    <zq-popup v-model="showActionPopup" position="bottom" round>
      <view class="ap-action__popup">
        <view class="ap-action__popup-header">
          <text class="ap-action__popup-title">{{ actionPopupTitle }}</text>
          <view class="ap-action__popup-close" @click="showActionPopup = false">
            <zq-icon name="x" :size="20" color="var(--color-text-secondary)" />
          </view>
        </view>

        <!-- 退回：选择退回节点 -->
        <view v-if="currentAction === 'return'" class="ap-action__section">
          <text class="ap-action__section-label">{{ t('workflow.returnTo') }}</text>
          <view class="ap-action__return-options">
            <view
              class="ap-action__return-option"
              :class="{ 'ap-action__return-option--active': returnTarget === 'initiator' }"
              @click="returnTarget = 'initiator'"
            >
              <zq-icon name="user" :size="16" :color="returnTarget === 'initiator' ? 'var(--color-primary)' : 'var(--color-text-secondary)'" />
              <text>{{ t('workflow.returnToInitiator') }}</text>
            </view>
          </view>
        </view>

        <!-- 转办/委派：选择用户 -->
        <view v-if="currentAction === 'transfer' || currentAction === 'delegate'" class="ap-action__section">
          <text class="ap-action__section-label">
            {{ currentAction === 'transfer' ? t('workflow.transferTo') : t('workflow.delegateTo') }}
          </text>
          <zq-user-selector
            v-model="selectedUser"
            :multiple="false"
            @select-item="onSingleUserSelect"
          />
        </view>

        <!-- 加签：选择类型和用户 -->
        <view v-if="currentAction === 'add_sign'" class="ap-action__section">
          <text class="ap-action__section-label">{{ t('workflow.signType') }}</text>
          <view class="ap-action__sign-types">
            <view
              v-for="st in signTypes"
              :key="st.value"
              class="ap-action__sign-type"
              :class="{ 'ap-action__sign-type--active': signType === st.value }"
              @click="signType = st.value"
            >
              <text>{{ st.label }}</text>
            </view>
          </view>
          <text class="ap-action__section-label" style="margin-top: 20rpx;">{{ t('workflow.signUsers') }}</text>
          <zq-user-selector
            v-model="selectedUsersIds"
            :multiple="true"
            @select-item="onMultiUserSelect"
          />
        </view>

        <!-- 意见输入 -->
        <view class="ap-action__section">
          <text class="ap-action__section-label">{{ t('workflow.comment') }}</text>
          <zq-textarea
            v-model="comment"
            :placeholder="t('workflow.commentPlaceholder')"
            :maxlength="500"
            :auto-height="true"
            :show-count="true"
          />
        </view>

        <!-- 提交按钮 -->
        <view class="ap-action__submit">
          <zq-button
            :type="submitButtonType"
            block
            :loading="submitting"
            @click="handleSubmit"
          >
            {{ submitButtonText }}
          </zq-button>
        </view>
      </view>
    </zq-popup>

    <!-- 更多操作 ActionSheet -->
    <zq-action-sheet
      v-model="showMoreActions"
      :actions="moreActionsList"
      @select="handleMoreAction"
    />
  </view>
</template>

<script setup>
import { ref, computed } from 'vue'
import { useI18n } from 'vue-i18n'

const { t } = useI18n()

const props = defineProps({
  taskType: { type: String, default: 'approval' },
  actionPermissions: { type: Array, default: () => [] },
  submitting: { type: Boolean, default: false },
})

const emit = defineEmits(['approve', 'reject', 'return', 'transfer', 'delegate', 'addSign', 'handle', 'markRead', 'revise', 'cancel'])

const showActionPopup = ref(false)
const showMoreActions = ref(false)
const currentAction = ref('')
const comment = ref('')
const returnTarget = ref('initiator')
const selectedUser = ref('')
const selectedUserName = ref('')
const selectedUsers = ref([])
const selectedUsersIds = ref([])
const signType = ref('before')

const signTypes = computed(() => [
  { value: 'before', label: t('workflow.signBefore') },
  { value: 'after', label: t('workflow.signAfter') },
  { value: 'parallel', label: t('workflow.signParallel') },
])

function isActionEnabled(actionName) {
  if (props.taskType === 'handle') {
    return actionName === 'approve'
  }
  const perm = props.actionPermissions.find(p => p.action === actionName)
  return perm?.enabled ?? false
}

const hasMoreActions = computed(() => {
  return ['return', 'transfer', 'delegate', 'add_sign'].some(a => isActionEnabled(a))
})

const moreActionsList = computed(() => {
  const actions = []
  if (isActionEnabled('return')) {
    actions.push({ name: t('workflow.returnAction'), value: 'return' })
  }
  if (isActionEnabled('transfer')) {
    actions.push({ name: t('workflow.transfer'), value: 'transfer' })
  }
  if (isActionEnabled('delegate')) {
    actions.push({ name: t('workflow.delegate'), value: 'delegate' })
  }
  if (isActionEnabled('add_sign')) {
    actions.push({ name: t('workflow.addSign'), value: 'add_sign' })
  }
  return actions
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
  }
  return map[currentAction.value] || ''
})

const submitButtonType = computed(() => {
  if (currentAction.value === 'reject') return 'danger'
  if (currentAction.value === 'return') return 'warning'
  return 'primary'
})

const submitButtonText = computed(() => {
  return t('common.confirm')
})

function openActionPopup(action) {
  currentAction.value = action
  comment.value = ''
  returnTarget.value = 'initiator'
  selectedUser.value = ''
  selectedUserName.value = ''
  selectedUsers.value = []
  selectedUsersIds.value = []
  signType.value = 'before'
  showActionPopup.value = true
}

function handleMoreAction(action) {
  showMoreActions.value = false
  openActionPopup(action.value)
}

function onSingleUserSelect(user) {
  if (user) {
    selectedUserName.value = user.nickname || user.realName || user.name || ''
  }
}

function onMultiUserSelect(users) {
  selectedUsers.value = Array.isArray(users) ? users : (users ? [users] : [])
  selectedUsersIds.value = selectedUsers.value.map(u => u.id)
}

function handleSubmit() {
  const data = { comment: comment.value }

  switch (currentAction.value) {
    case 'approve':
      emit('approve', { action: 'approve', ...data })
      break
    case 'reject':
      emit('reject', { action: 'reject', ...data })
      break
    case 'return':
      emit('return', { action: 'return', return_to: returnTarget.value, ...data })
      break
    case 'transfer':
      if (!selectedUser.value) {
        uni.showToast({ title: t('form.selectUser'), icon: 'none' })
        return
      }
      emit('transfer', { to_user_id: selectedUser.value, ...data })
      break
    case 'delegate':
      if (!selectedUser.value) {
        uni.showToast({ title: t('form.selectUser'), icon: 'none' })
        return
      }
      emit('delegate', { to_user_id: selectedUser.value, ...data })
      break
    case 'add_sign':
      if (!selectedUsers.value.length) {
        uni.showToast({ title: t('form.selectUser'), icon: 'none' })
        return
      }
      emit('addSign', {
        sign_type: signType.value,
        to_user_ids: selectedUsers.value.map(u => u.id || u),
        ...data,
      })
      break
    case 'handle':
      emit('handle', data)
      break
  }
  showActionPopup.value = false
}

function handleMarkRead() {
  emit('markRead')
}

function handleRevise() {
  emit('revise')
}
</script>

<style lang="scss" scoped>
.ap-action {
  background-color: var(--color-bg-card);
  border-top: 1rpx solid var(--color-divider);
  padding: 16rpx 24rpx;
  padding-bottom: calc(16rpx + env(safe-area-inset-bottom));
}

.ap-action__bar {
  display: flex;
  align-items: center;
  gap: 16rpx;
}

.ap-action__more {
  width: 72rpx;
  height: 72rpx;
  display: flex;
  justify-content: center;
  align-items: center;
  border-radius: 12rpx;
  background-color: var(--color-bg-input);
  flex-shrink: 0;
}

.ap-action__popup {
  padding: 32rpx 24rpx;
  padding-bottom: calc(32rpx + env(safe-area-inset-bottom));
}

.ap-action__popup-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 24rpx;
}

.ap-action__popup-title {
  font-size: 32rpx;
  font-weight: 600;
  color: var(--color-text-primary);
}

.ap-action__popup-close {
  width: 48rpx;
  height: 48rpx;
  display: flex;
  justify-content: center;
  align-items: center;
}

.ap-action__section {
  margin-bottom: 24rpx;
}

.ap-action__section-label {
  font-size: 26rpx;
  color: var(--color-text-secondary);
  margin-bottom: 12rpx;
  display: block;
}

.ap-action__return-options {
  display: flex;
  flex-wrap: wrap;
  gap: 12rpx;
}

.ap-action__return-option {
  display: flex;
  align-items: center;
  gap: 8rpx;
  padding: 12rpx 20rpx;
  border-radius: 8rpx;
  background-color: var(--color-bg-input);
  font-size: 26rpx;
  color: var(--color-text-secondary);
}

.ap-action__return-option--active {
  background-color: rgba(99, 102, 241, 0.08);
  color: var(--color-primary);
  border: 1rpx solid var(--color-primary);
}

.ap-action__user-select {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 16rpx 20rpx;
  background-color: var(--color-bg-input);
  border-radius: 8rpx;
}

.ap-action__user-name {
  font-size: 28rpx;
  color: var(--color-text-primary);
}

.ap-action__user-placeholder {
  font-size: 28rpx;
  color: var(--color-text-placeholder);
}

.ap-action__sign-types {
  display: flex;
  gap: 12rpx;
}

.ap-action__sign-type {
  flex: 1;
  text-align: center;
  padding: 12rpx 0;
  border-radius: 8rpx;
  background-color: var(--color-bg-input);
  font-size: 26rpx;
  color: var(--color-text-secondary);
}

.ap-action__sign-type--active {
  background-color: rgba(99, 102, 241, 0.08);
  color: var(--color-primary);
  border: 1rpx solid var(--color-primary);
}

.ap-action__submit {
  margin-top: 24rpx;
}
</style>
