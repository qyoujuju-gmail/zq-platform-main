<template>
  <view class="zq-post-selector" :class="{ 'zq-post-selector--border': border }">
    <!-- 标签 -->
    <view v-if="label" class="zq-post-selector__label">
      <text v-if="required" class="zq-post-selector__required">*</text>
      <text class="zq-post-selector__label-text">{{ label }}</text>
    </view>
    <!-- 已选岗位标签列表 -->
    <view class="zq-post-selector__content" @click="handleOpen">
      <!-- 已选岗位标签 -->
      <view v-if="selectedPosts.length" class="zq-post-selector__tags">
        <view
          v-for="post in selectedPosts"
          :key="post.id"
          class="zq-post-selector__tag"
        >
          <zq-icon name="briefcase" :size="16" color="var(--color-primary)" />
          <text class="zq-post-selector__tag-text">{{ post.name }}</text>
          <view
            v-if="!disabled && !readonly"
            class="zq-post-selector__tag-close"
            @click.stop="handleRemove(post.id)"
          >
            <zq-icon name="x" :size="14" color="var(--color-text-secondary)" />
          </view>
        </view>
      </view>
      <!-- 添加按钮 -->
      <view 
        v-if="!disabled && !readonly && (multiple || !selectedPosts.length)" 
        class="zq-post-selector__tag zq-post-selector__add"
      >
        <zq-icon name="plus" :size="20" color="var(--color-text-placeholder)" />
      </view>
      <!-- 占位符 -->
      <text v-if="!selectedPosts.length && (disabled || readonly)" class="zq-post-selector__placeholder">
        {{ placeholder || t('form.selectPost') }}
      </text>
    </view>

    <!-- Popup 弹出层 -->
    <zq-popup
      v-model:show="popupVisible"
      position="bottom"
      round
      :custom-style="{ height: '70%' }"
    >
      <view class="zq-post-selector__popup">
        <!-- 头部 -->
        <view class="popup-header">
          <text class="popup-cancel" @click="handleCancel">{{ t('common.cancel') }}</text>
          <text class="popup-title">{{ t('form.selectPost') }}</text>
          <view class="popup-header-right">
            <zq-loading v-if="loading" :size="32" />
            <text v-else class="popup-confirm" @click="handleConfirm">{{ t('common.ok') }}</text>
          </view>
        </view>

        <!-- 搜索栏 -->
        <view class="popup-search">
          <zq-search-bar
            v-model="searchKeyword"
            :placeholder="t('form.searchPost')"
            @search="handleSearch"
            @clear="handleSearch"
          />
        </view>

        <!-- 已选岗位（多选模式） -->
        <view v-if="multiple && tempSelected.length > 0" class="popup-selected">
          <view class="popup-selected-header">
            <text class="popup-selected-title">{{ t('form.selected') }} ({{ tempSelected.length }})</text>
            <text class="popup-selected-clear" @click="handleClearAll">{{ t('common.clear') }}</text>
          </view>
          <scroll-view scroll-x class="popup-selected-scroll">
            <view class="popup-selected-list">
              <view 
                v-for="post in tempSelected" 
                :key="post.id" 
                class="popup-selected-tag"
              >
                <zq-icon name="briefcase" :size="14" color="var(--color-primary)" />
                <text class="popup-selected-name">{{ post.name }}</text>
                <view class="popup-selected-remove" @click="handleRemoveTemp(post.id)">
                  <zq-icon name="x" :size="14" color="var(--color-text-secondary)" />
                </view>
              </view>
            </view>
          </scroll-view>
        </view>

        <!-- 岗位列表 -->
        <scroll-view 
          scroll-y 
          class="popup-post-list"
        >
          <template v-if="loading && filteredPosts.length === 0">
            <zq-skeleton v-for="i in 6" :key="i" :row="1" title />
          </template>
          <zq-empty v-else-if="filteredPosts.length === 0" :description="t('common.noData')" />
          <template v-else>
            <view 
              v-for="post in filteredPosts" 
              :key="post.id" 
              class="popup-post-item"
              @click="handleSelectPost(post)"
            >
              <view class="popup-post-info">
                <view class="popup-post-icon">
                  <zq-icon name="briefcase" :size="20" color="var(--color-primary)" />
                </view>
                <view class="popup-post-detail">
                  <text class="popup-post-name">{{ post.name }}</text>
                  <text v-if="post.code" class="popup-post-code">{{ post.code }}</text>
                </view>
              </view>
              <view class="popup-post-check">
                <zq-checkbox v-if="multiple" :model-value="isSelected(post.id)" />
                <zq-icon v-else-if="isSelected(post.id)" name="check" :size="18" color="var(--color-primary)" />
              </view>
            </view>
          </template>
        </scroll-view>
      </view>
    </zq-popup>
  </view>
</template>

<script setup>
import { ref, watch, computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { getAllPostsApi, getPostDetailApi } from '@/api/post'

const { t } = useI18n()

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
    default: false
  }
})

const emit = defineEmits(['update:modelValue', 'change', 'select-item'])

// 状态
const popupVisible = ref(false)
const loading = ref(false)
const searchKeyword = ref('')
const postList = ref([])
const selectedPosts = ref([])
const tempSelected = ref([])

// 过滤后的岗位列表
const filteredPosts = computed(() => {
  if (!searchKeyword.value) return postList.value
  const keyword = searchKeyword.value.toLowerCase()
  return postList.value.filter(post => 
    post.name?.toLowerCase().includes(keyword) ||
    post.code?.toLowerCase().includes(keyword)
  )
})

// 是否已选中
function isSelected(postId) {
  return tempSelected.value.some(p => p.id === postId)
}

// 打开弹窗
function handleOpen() {
  if (props.disabled || props.readonly) return
  tempSelected.value = [...selectedPosts.value]
  popupVisible.value = true
  loadPosts()
}

// 加载岗位列表
async function loadPosts() {
  if (postList.value.length > 0) return // 已加载过
  
  loading.value = true
  try {
    const res = await getAllPostsApi()
    if (Array.isArray(res)) {
      postList.value = res
    }
  } catch (e) {
    console.error('加载岗位列表失败:', e)
  } finally {
    loading.value = false
  }
}

// 搜索
function handleSearch() {
  // 前端过滤，无需重新加载
}

// 选择岗位
function handleSelectPost(post) {
  if (props.multiple) {
    const index = tempSelected.value.findIndex(p => p.id === post.id)
    if (index > -1) {
      tempSelected.value.splice(index, 1)
    } else {
      tempSelected.value.push(post)
    }
  } else {
    // 单选直接确认
    selectedPosts.value = [post]
    emit('update:modelValue', post.id)
    emit('change', post.id)
    emit('select-item', post)
    popupVisible.value = false
  }
}

// 移除临时选中
function handleRemoveTemp(postId) {
  const index = tempSelected.value.findIndex(p => p.id === postId)
  if (index > -1) {
    tempSelected.value.splice(index, 1)
  }
}

// 清空临时选中
function handleClearAll() {
  tempSelected.value = []
}

// 移除已选岗位
function handleRemove(postId) {
  const index = selectedPosts.value.findIndex(p => p.id === postId)
  if (index > -1) {
    selectedPosts.value.splice(index, 1)
    const newValue = props.multiple
      ? selectedPosts.value.map(p => p.id)
      : ''
    emit('update:modelValue', newValue)
    emit('change', newValue)
  }
}

// 取消
function handleCancel() {
  popupVisible.value = false
}

// 确认
function handleConfirm() {
  selectedPosts.value = [...tempSelected.value]
  const newValue = props.multiple
    ? selectedPosts.value.map(p => p.id)
    : (selectedPosts.value[0]?.id || '')
  emit('update:modelValue', newValue)
  emit('change', newValue)
  // 触发 select-item 事件，传递完整岗位对象
  if (props.multiple) {
    emit('select-item', tempSelected.value.length > 0 ? tempSelected.value : undefined)
  } else {
    emit('select-item', tempSelected.value[0] || undefined)
  }
  popupVisible.value = false
}

// 监听值变化，加载岗位信息
watch(() => props.modelValue, async (val) => {
  if (!val || (Array.isArray(val) && !val.length)) {
    selectedPosts.value = []
    return
  }
  
  const ids = Array.isArray(val) ? val : [val]
  const existingIds = selectedPosts.value.map(p => p.id)
  const newIds = ids.filter(id => !existingIds.includes(id))
  
  if (newIds.length === 0 && ids.length === selectedPosts.value.length) return
  
  try {
    // 先尝试从已加载的列表中查找
    if (postList.value.length > 0) {
      const posts = ids.map(id => postList.value.find(p => p.id === id)).filter(Boolean)
      if (posts.length === ids.length) {
        selectedPosts.value = posts
        return
      }
    }
    
    // 否则逐个加载
    const posts = []
    for (const id of ids) {
      const existing = selectedPosts.value.find(p => p.id === id)
      if (existing) {
        posts.push(existing)
      } else {
        try {
          const res = await getPostDetailApi(id)
          if (res) {
            posts.push(res)
          }
        } catch (e) {
          console.error('加载岗位信息失败:', id, e)
        }
      }
    }
    selectedPosts.value = posts
  } catch (e) {
    console.error('加载岗位信息失败:', e)
  }
}, { immediate: true })
</script>

<style lang="scss" scoped>
.zq-post-selector {
  padding: 24rpx 32rpx;
  background-color: var(--color-bg-card);
  position: relative;
}

.zq-post-selector--border::after {
  content: '';
  position: absolute;
  bottom: 0;
  left: 32rpx;
  right: 32rpx;
  height: 1rpx;
  background-color: var(--color-divider);
}

.zq-post-selector__label {
  display: flex;
  align-items: center;
  margin-bottom: 16rpx;
}

.zq-post-selector__required {
  color: var(--color-error);
  font-size: 28rpx;
  margin-right: 4rpx;
}

.zq-post-selector__label-text {
  font-size: 28rpx;
  color: var(--color-text-primary);
}

.zq-post-selector__content {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 12rpx;
  min-height: 64rpx;
}

.zq-post-selector__tags {
  display: flex;
  flex-wrap: wrap;
  gap: 12rpx;
}

.zq-post-selector__tag {
  display: inline-flex;
  align-items: center;
  padding: 8rpx 16rpx;
  background-color: var(--color-bg-page);
  border-radius: 28rpx;
  border: 1rpx solid var(--color-border);
}

.zq-post-selector__tag-text {
  margin-left: 8rpx;
  font-size: 26rpx;
  color: var(--color-text-primary);
}

.zq-post-selector__tag-close {
  margin-left: 8rpx;
  padding: 4rpx;
  display: flex;
  align-items: center;
}

.zq-post-selector__add {
  border-style: dashed;
  width: 60rpx;
  justify-content: center;
}

.zq-post-selector__placeholder {
  font-size: 28rpx;
  color: var(--color-text-placeholder);
}

// Popup 样式
.zq-post-selector__popup {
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

.popup-post-list {
  flex: 1;
  height: 0;
  background-color: var(--color-bg-card);
}

.popup-post-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 20rpx 24rpx;
  border-bottom: 1rpx solid var(--color-divider);
  
  &:active {
    background-color: var(--color-bg-page);
  }
}

.popup-post-info {
  display: flex;
  align-items: center;
  flex: 1;
  min-width: 0;
}

.popup-post-icon {
  width: 64rpx;
  height: 64rpx;
  border-radius: 12rpx;
  background-color: var(--color-primary-light, rgba(var(--color-primary-rgb), 0.1));
  display: flex;
  align-items: center;
  justify-content: center;
}

.popup-post-detail {
  margin-left: 16rpx;
  flex: 1;
  min-width: 0;
}

.popup-post-name {
  font-size: 28rpx;
  color: var(--color-text-primary);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.popup-post-code {
  font-size: 24rpx;
  color: var(--color-text-placeholder);
  margin-top: 4rpx;
}

.popup-post-check {
  margin-left: 16rpx;
}
</style>
