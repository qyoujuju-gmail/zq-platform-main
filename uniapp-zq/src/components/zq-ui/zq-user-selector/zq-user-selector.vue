<template>
  <view class="zq-user-selector" :class="{ 'zq-user-selector--border': border }">
    <!-- 标签 -->
    <view v-if="label" class="zq-user-selector__label">
      <text v-if="required" class="zq-user-selector__required">*</text>
      <text class="zq-user-selector__label-text">{{ label }}</text>
    </view>
    <!-- 已选用户标签列表 -->
    <view class="zq-user-selector__content" @click="handleOpen">
      <!-- 已选用户标签 -->
      <view v-if="selectedUsers.length" class="zq-user-selector__tags">
        <view
          v-for="user in selectedUsers"
          :key="user.id"
          class="zq-user-selector__tag"
        >
          <zq-user-avatar :user="user" :size="48" />
          <text class="zq-user-selector__tag-text">{{ user.nickname || user.realName || user.name }}</text>
          <view
            v-if="!disabled && !readonly"
            class="zq-user-selector__tag-close"
            @click.stop="handleRemove(user.id)"
          >
            <zq-icon name="x" :size="14" color="var(--color-text-secondary)" />
          </view>
        </view>
      </view>
      <!-- 添加按钮 -->
      <view 
        v-if="!disabled && !readonly && (multiple || !selectedUsers.length)" 
        class="zq-user-selector__tag zq-user-selector__add"
      >
        <zq-icon name="plus" :size="20" color="var(--color-text-placeholder)" />
      </view>
      <!-- 占位符 -->
      <text v-if="!selectedUsers.length && (disabled || readonly)" class="zq-user-selector__placeholder">
        {{ placeholder || t('form.selectUser') }}
      </text>
    </view>

    <!-- Popup 弹出层 -->
    <zq-popup
      v-model:show="popupVisible"
      position="bottom"
      round
      :custom-style="{ height: '90%' }"
    >
      <view class="zq-user-selector__popup">
        <!-- 头部 -->
        <view class="popup-header">
          <text class="popup-cancel" @click="handleCancel">{{ t('common.cancel') }}</text>
          <text class="popup-title">{{ t('form.selectUser') }}</text>
          <view class="popup-header-right">
            <zq-loading v-if="loading" :size="32" />
            <text v-else class="popup-confirm" @click="handleConfirm">{{ t('common.ok') }}</text>
          </view>
        </view>

        <!-- 搜索栏 -->
        <view class="popup-search">
          <zq-search-bar
            v-model="searchKeyword"
            :placeholder="t('form.searchUser')"
            @search="handleSearch"
            @clear="handleSearch"
          />
        </view>

        <!-- 已选用户（多选模式） -->
        <view v-if="multiple && tempSelected.length > 0" class="popup-selected">
          <view class="popup-selected-header">
            <text class="popup-selected-title">{{ t('form.selected') }} ({{ tempSelected.length }})</text>
            <text class="popup-selected-clear" @click="handleClearAll">{{ t('common.clear') }}</text>
          </view>
          <scroll-view scroll-x class="popup-selected-scroll">
            <view class="popup-selected-list">
              <view 
                v-for="user in tempSelected" 
                :key="user.id" 
                class="popup-selected-tag"
              >
                <zq-user-avatar :user="user" :size="32" />
                <text class="popup-selected-name">{{ user.nickname || user.realName || user.name }}</text>
                <view class="popup-selected-remove" @click="handleRemoveTemp(user.id)">
                  <zq-icon name="x" :size="14" color="var(--color-text-secondary)" />
                </view>
              </view>
            </view>
          </scroll-view>
        </view>

        <!-- 用户列表 -->
        <scroll-view 
          scroll-y 
          class="popup-user-list"
          @scrolltolower="handleLoadMore"
        >
          <template v-if="loading && userList.length === 0">
            <zq-skeleton v-for="i in 6" :key="i" avatar :avatar-size="80" :row="1" title />
          </template>
          <zq-empty v-else-if="userList.length === 0" :description="t('common.noData')" />
          <template v-else>
            <view 
              v-for="user in userList" 
              :key="user.id" 
              class="popup-user-item"
              @click="handleSelectUser(user)"
            >
              <view class="popup-user-info">
                <zq-user-avatar :user="user" :size="80" />
                <view class="popup-user-detail">
                  <view class="popup-user-name-row">
                    <text class="popup-user-name">{{ user.name || user.nickname || user.realName }}</text>
                    <text v-if="user.username" class="popup-user-username">@{{ user.username }}</text>
                  </view>
                </view>
              </view>
              <view class="popup-user-check">
                <zq-checkbox v-if="multiple" :model-value="isSelected(user.id)" />
                <zq-icon v-else-if="isSelected(user.id)" name="check" :size="18" color="var(--color-primary)" />
              </view>
            </view>
            <!-- 加载更多 -->
            <view v-if="loadingMore" class="popup-loading-more">
              <zq-loading :size="32" />
              <text class="popup-loading-text">{{ t('common.loading') }}</text>
            </view>
            <view v-else-if="!hasMore && userList.length > 0" class="popup-no-more">
              <text class="popup-no-more-text">{{ t('common.noData') }}</text>
            </view>
          </template>
        </scroll-view>
      </view>
    </zq-popup>
  </view>
</template>

<script setup>
import { ref, watch, onMounted, nextTick, computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { getUserListApi, getUserDetailApi } from '@/api/user'
import { useUserStore } from '@/stores/user'
import {
  isUserInScope,
  mergeDeptUsers,
  resolveSelectionScope,
} from '@/utils/selection-scope'

const { t } = useI18n()
const userStore = useUserStore()

const props = defineProps({
  modelValue: {
    type: [String, Array],
    default: ''
  },
  label: {
    type: String,
    default: ''
  },
  placeholder: {
    type: String,
    default: ''
  },
  multiple: {
    type: Boolean,
    default: false
  },
  disabled: {
    type: Boolean,
    default: false
  },
  readonly: {
    type: Boolean,
    default: false
  },
  required: {
    type: Boolean,
    default: false
  },
  border: {
    type: Boolean,
    default: true
  },
  autoCurrentUser: {
    type: Boolean,
    default: false
  },
  selectionScope: {
    type: Object,
    default: () => ({ type: 'all' })
  },
  formData: {
    type: Object,
    default: () => ({})
  }
})

const emit = defineEmits(['update:modelValue', 'change', 'select-item'])

// 状态
const popupVisible = ref(false)
const loading = ref(false)
const loadingMore = ref(false)
const searchKeyword = ref('')
const userList = ref([])
const selectedUsers = ref([])
const tempSelected = ref([])

// 分页
const currentPage = ref(1)
const pageSize = 20
const total = ref(0)
const hasMore = ref(true)
const scopedUsersCache = ref([])

const resolvedScope = computed(() =>
  resolveSelectionScope(props.selectionScope, {
    currentUserDeptId: userStore.userInfo?.dept_id || userStore.userInfo?.deptId,
    formData: props.formData,
  }),
)

const isScopeLimited = computed(() => resolvedScope.value.mode === 'limited')

// 是否已选中
function isSelected(userId) {
  return tempSelected.value.some(u => u.id === userId)
}

// 打开弹窗
function handleOpen() {
  if (props.disabled || props.readonly) return
  tempSelected.value = [...selectedUsers.value]
  popupVisible.value = true
  resetAndLoad()
}

// 重置并加载
function resetAndLoad() {
  currentPage.value = 1
  userList.value = []
  hasMore.value = true
  loadUsers()
}

// 加载用户列表
async function loadUsers() {
  if (currentPage.value === 1) {
    loading.value = true
  } else {
    loadingMore.value = true
  }

  try {
    if (isScopeLimited.value) {
      if (currentPage.value === 1) {
        if (resolvedScope.value.deptIds.length === 0) {
          scopedUsersCache.value = []
        } else {
          scopedUsersCache.value = await mergeDeptUsers(
            resolvedScope.value.deptIds,
            resolvedScope.value.includeChildren,
          )
        }
      }

      const keyword = (searchKeyword.value || '').trim().toLowerCase()
      const filtered = keyword
        ? scopedUsersCache.value.filter((user) => {
            const name = `${user.name || user.nickname || user.realName || ''}`.toLowerCase()
            const username = `${user.username || ''}`.toLowerCase()
            return name.includes(keyword) || username.includes(keyword)
          })
        : scopedUsersCache.value

      const start = (currentPage.value - 1) * pageSize
      const end = start + pageSize
      const pageItems = filtered.slice(start, end)

      if (currentPage.value === 1) {
        userList.value = pageItems
      } else {
        userList.value = [...userList.value, ...pageItems]
      }
      total.value = filtered.length
      hasMore.value = userList.value.length < filtered.length
      return
    }

    const params = {
      page: currentPage.value,
      pageSize: pageSize
    }
    if (searchKeyword.value) {
      params.name = searchKeyword.value
    }
    
    const res = await getUserListApi(params)
    if (res?.items) {
      if (currentPage.value === 1) {
        userList.value = res.items
      } else {
        userList.value = [...userList.value, ...res.items]
      }
      total.value = res.total || 0
      hasMore.value = userList.value.length < total.value
    }
  } catch (e) {
    console.error('加载用户列表失败:', e)
  } finally {
    loading.value = false
    loadingMore.value = false
  }
}

// 加载更多
function handleLoadMore() {
  if (loadingMore.value || !hasMore.value) return
  currentPage.value++
  loadUsers()
}

// 搜索
function handleSearch() {
  resetAndLoad()
}

// 选择用户
function handleSelectUser(user) {
  if (props.multiple) {
    const index = tempSelected.value.findIndex(u => u.id === user.id)
    if (index > -1) {
      tempSelected.value.splice(index, 1)
    } else {
      tempSelected.value.push(user)
    }
  } else {
    // 单选直接确认
    selectedUsers.value = [user]
    emit('update:modelValue', user.id)
    emit('change', user.id)
    emit('select-item', user)
    popupVisible.value = false
  }
}

// 移除临时选中
function handleRemoveTemp(userId) {
  const index = tempSelected.value.findIndex(u => u.id === userId)
  if (index > -1) {
    tempSelected.value.splice(index, 1)
  }
}

// 清空临时选中
function handleClearAll() {
  tempSelected.value = []
}

// 移除已选用户
function handleRemove(userId) {
  const index = selectedUsers.value.findIndex(u => u.id === userId)
  if (index > -1) {
    selectedUsers.value.splice(index, 1)
    const newValue = props.multiple
      ? selectedUsers.value.map(u => u.id)
      : ''
    emit('update:modelValue', newValue)
    emit('change', newValue)
    if (props.multiple && selectedUsers.value.length > 0) {
      emit('select-item', selectedUsers.value)
    } else {
      emit('select-item', undefined)
    }
  }
}

// 取消
function handleCancel() {
  popupVisible.value = false
}

// 确认
function handleConfirm() {
  if (isScopeLimited.value && resolvedScope.value.deptIds.length === 0) {
    uni.showToast({ title: t('form.selectionScopeNoDept'), icon: 'none' })
    return
  }

  selectedUsers.value = [...tempSelected.value]
  const newValue = props.multiple
    ? selectedUsers.value.map(u => u.id)
    : (selectedUsers.value[0]?.id || '')
  emit('update:modelValue', newValue)
  emit('change', newValue)
  // 触发 select-item 事件，传递完整用户对象
  if (props.multiple) {
    emit('select-item', tempSelected.value.length > 0 ? tempSelected.value : undefined)
  } else {
    emit('select-item', tempSelected.value[0] || undefined)
  }
  popupVisible.value = false
}

// 自动填充当前用户
async function applyAutoCurrentUser() {
  if (!props.autoCurrentUser) return
  
  // 已有值时不覆盖
  const mv = props.modelValue
  const hasValue = Array.isArray(mv) ? mv.length > 0 : (mv !== null && mv !== undefined && mv !== '')
  if (hasValue) return
  
  const info = userStore.userInfo
  const userId = info?.id || info?.userId
  if (!userId) return
  
  // 先用 store 中的信息立即设置
  const currentUser = {
    id: userId,
    name: info?.realName || info?.name || info?.username || userId,
    realName: info?.realName || info?.name,
    nickname: info?.nickname,
    username: info?.username || userId,
    avatar: info?.avatar
  }
  
  selectedUsers.value = [currentUser]
  const value = props.multiple ? [userId] : userId
  emit('update:modelValue', value)
  emit('change', value)
  
  // 异步加载完整用户信息（更新显示名称）
  try {
    const user = await getUserDetailApi(userId)
    if (user) {
      selectedUsers.value = [{
        id: user.id,
        name: user.name || user.realName || user.nickname || user.username,
        realName: user.realName,
        nickname: user.nickname,
        username: user.username,
        avatar: user.avatar
      }]
    }
  } catch (e) {
    // 已有 fallback 信息，忽略错误
    console.warn('加载当前用户详细信息失败:', e)
  }
}

// 监听 autoCurrentUser 变化（设计器中开关切换时也能生效）
watch(
  () => props.autoCurrentUser,
  (newVal) => {
    if (newVal) {
      applyAutoCurrentUser()
    }
  }
)

watch(
  () => [props.selectionScope, props.formData],
  () => {
    if (popupVisible.value) {
      resetAndLoad()
    }
  },
  { deep: true },
)

// 组件挂载时：用 nextTick 确保在 modelValue watch immediate 执行完毕后再执行
onMounted(() => {
  nextTick(() => {
    applyAutoCurrentUser()
  })
})

// 监听值变化，加载用户信息
watch(() => props.modelValue, async (val) => {
  if (!val || (Array.isArray(val) && !val.length)) {
    selectedUsers.value = []
    return
  }
  
  const ids = Array.isArray(val) ? val : [val]
  const existingIds = selectedUsers.value.map(u => u.id)
  const newIds = ids.filter(id => !existingIds.includes(id))
  
  if (newIds.length === 0 && ids.length === selectedUsers.value.length) return
  
  try {
    const users = []
    for (const id of ids) {
      const existing = selectedUsers.value.find(u => u.id === id)
      if (existing) {
        users.push(existing)
      } else {
        const res = await getUserDetailApi(id)
        if (res) {
          users.push(res)
        }
      }
    }
    selectedUsers.value = users
  } catch (e) {
    console.error('加载用户信息失败:', e)
  }
}, { immediate: true })
</script>

<style lang="scss" scoped>
.zq-user-selector {
  padding: 24rpx 32rpx;
  background-color: var(--color-bg-card);
  position: relative;
}

.zq-user-selector--border::after {
  content: '';
  position: absolute;
  bottom: 0;
  left: 32rpx;
  right: 32rpx;
  height: 1rpx;
  background-color: var(--color-divider);
}

.zq-user-selector__label {
  display: flex;
  align-items: center;
  margin-bottom: 16rpx;
}

.zq-user-selector__required {
  color: var(--color-error);
  font-size: 28rpx;
  margin-right: 4rpx;
}

.zq-user-selector__label-text {
  font-size: 28rpx;
  color: var(--color-text-primary);
}

.zq-user-selector__content {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 12rpx;
  min-height: 64rpx;
}

.zq-user-selector__tags {
  display: flex;
  flex-wrap: wrap;
  gap: 12rpx;
}

.zq-user-selector__tag {
  display: inline-flex;
  align-items: center;
  padding: 8rpx 16rpx;
  background-color: var(--color-bg-page);
  border-radius: 28rpx;
  border: 1rpx solid var(--color-border);
}

.zq-user-selector__tag-text {
  margin-left: 8rpx;
  font-size: 26rpx;
  color: var(--color-text-primary);
}

.zq-user-selector__tag-close {
  margin-left: 8rpx;
  padding: 4rpx;
  display: flex;
  align-items: center;
}

.zq-user-selector__add {
  border-style: dashed;
  width: 60rpx;
  justify-content: center;
}

.zq-user-selector__placeholder {
  font-size: 28rpx;
  color: var(--color-text-placeholder);
}

// Popup 样式
.zq-user-selector__popup {
  display: flex;
  flex-direction: column;
  height: 100%;
  background-color: var(--color-bg-page);
}

.popup-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 24rpx 32rpx;
  background-color: var(--color-bg-card);
  border-bottom: 1rpx solid var(--color-divider);
}

.popup-cancel {
  font-size: 28rpx;
  color: var(--color-text-secondary);
}

.popup-title {
  font-size: 32rpx;
  font-weight: 500;
  color: var(--color-text-primary);
}

.popup-confirm {
  font-size: 28rpx;
  color: var(--color-primary);
  font-weight: 500;
}

.popup-header-right {
  display: flex;
  align-items: center;
  min-width: 80rpx;
  justify-content: flex-end;
}

.popup-search {
  padding: 16rpx 24rpx;
  background-color: var(--color-bg-card);
}

.popup-selected {
  padding: 16rpx 24rpx;
  background-color: var(--color-bg-card);
  border-bottom: 1rpx solid var(--color-divider);
}

.popup-selected-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16rpx;
}

.popup-selected-title {
  font-size: 26rpx;
  color: var(--color-text-secondary);
}

.popup-selected-clear {
  font-size: 26rpx;
  color: var(--color-primary);
}

.popup-selected-scroll {
  white-space: nowrap;
}

.popup-selected-list {
  display: inline-flex;
  gap: 16rpx;
}

.popup-selected-tag {
  display: inline-flex;
  align-items: center;
  padding: 8rpx 16rpx;
  background-color: var(--color-bg-page);
  border-radius: 8rpx;
}

.popup-selected-name {
  margin-left: 8rpx;
  font-size: 26rpx;
  color: var(--color-text-primary);
}

.popup-selected-remove {
  margin-left: 8rpx;
  padding: 4rpx;
}

.popup-user-list {
  flex: 1;
  height: 0; // 强制使用 flex 分配的高度
  background-color: var(--color-bg-card);
}

.popup-list-loading {
  display: flex;
  align-items: center;
  justify-content: center;
  height: 100%;
  min-height: 300rpx;
}

.popup-user-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 20rpx 24rpx;
  border-bottom: 1rpx solid var(--color-divider);
  
  &:active {
    background-color: var(--color-bg-page);
  }
}

.popup-user-info {
  display: flex;
  align-items: center;
  flex: 1;
  min-width: 0;
}

.popup-user-detail {
  margin-left: 16rpx;
  flex: 1;
  min-width: 0;
}

.popup-user-name-row {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 8rpx;
}

.popup-user-name {
  font-size: 28rpx;
  // font-weight: 300;
  color: var(--color-text-primary);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.popup-user-username {
  font-size: 24rpx;
  color: var(--color-text-placeholder);
  flex-shrink: 0;
}

.popup-user-meta {
  display: flex;
  flex-wrap: wrap;
  gap: 16rpx;
  margin-top: 8rpx;
}

.popup-user-meta-item {
  display: inline-flex;
  align-items: center;
  gap: 6rpx;
  font-size: 24rpx;
  color: var(--color-text-secondary);
}

.popup-meta-text {
  color: var(--color-text-secondary);
}

.popup-user-check {
  margin-left: 16rpx;
}

.popup-loading-more {
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 24rpx;
  gap: 12rpx;
}

.popup-loading-text {
  font-size: 24rpx;
  color: var(--color-text-secondary);
}

.popup-no-more {
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 24rpx;
}

.popup-no-more-text {
  font-size: 24rpx;
  color: var(--color-text-placeholder);
}
</style>
