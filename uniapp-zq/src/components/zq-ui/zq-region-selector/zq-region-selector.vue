<template>
  <view class="zq-region-selector">
    <zq-cell
      :title="label"
      :value="displayValue"
      :placeholder="placeholder || t('form.selectRegion')"
      :required="required"
      :border="border"
      :is-link="!disabled && !readonly"
      @click="handleClick"
    />
    
    <!-- 选择弹窗 -->
    <zq-popup
      v-model:show="showPopup"
      position="bottom"
      :round="true"
      :safe-area-inset-bottom="true"
    >
      <view class="zq-region-selector__popup">
        <view class="zq-region-selector__popup-header">
          <text class="zq-region-selector__popup-title">{{ t('form.selectRegion') }}</text>
          <view class="zq-region-selector__popup-close" @click="showPopup = false">
            <zq-icon name="x" :size="20" color="var(--color-text-secondary)" />
          </view>
        </view>
        
        <!-- 已选路径 -->
        <view class="zq-region-selector__path">
          <view
            v-for="(item, index) in selectedPath"
            :key="index"
            class="zq-region-selector__path-item"
            :class="{ 'zq-region-selector__path-item--active': index === currentLevel }"
            @click="handlePathClick(index)"
          >
            <text>{{ item.name }}</text>
          </view>
          <view
            v-if="selectedPath.length < level && currentOptions.length"
            class="zq-region-selector__path-item zq-region-selector__path-item--active"
          >
            <text>{{ t('form.pleaseSelect') }}</text>
          </view>
        </view>
        
        <!-- 选项列表 -->
        <scroll-view class="zq-region-selector__list" scroll-y>
          <view v-if="loading" class="zq-region-selector__loading">
            <zq-loading />
          </view>
          <view v-else-if="!currentOptions.length" class="zq-region-selector__empty">
            <zq-empty :description="t('common.noData')" size="small" />
          </view>
          <template v-else>
            <view
              v-for="option in currentOptions"
              :key="option.code"
              class="zq-region-selector__item"
              :class="{ 'zq-region-selector__item--selected': isSelected(option) }"
              @click="handleSelect(option)"
            >
              <text>{{ option.name }}</text>
              <zq-icon
                v-if="isSelected(option)"
                name="check"
                :size="18"
                color="var(--color-primary)"
              />
            </view>
          </template>
        </scroll-view>
      </view>
    </zq-popup>
  </view>
</template>

<script setup>
import { ref, computed, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { getProvincesApi, getCitiesApi, getAreasApi, getStreetsApi, getVillagesApi } from '@/api/region'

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
  level: {
    type: Number,
    default: 3 // 1=省, 2=省市, 3=省市区, 4=省市区街道, 5=省市区街道社区
  },
  separator: {
    type: String,
    default: '/'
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
  }
})

const emit = defineEmits(['update:modelValue', 'change'])

const showPopup = ref(false)
const loading = ref(false)
const currentLevel = ref(0)
const selectedPath = ref([])
const optionsCache = ref({}) // 缓存各级选项

// 当前级别的选项
const currentOptions = computed(() => {
  const parentCode = currentLevel.value === 0 ? '' : selectedPath.value[currentLevel.value - 1]?.code
  return optionsCache.value[parentCode || 'root'] || []
})

// 显示值
const displayValue = computed(() => {
  if (!selectedPath.value.length) return ''
  return selectedPath.value.map(p => p.name).join(props.separator)
})

// 是否已选中
function isSelected(option) {
  return selectedPath.value[currentLevel.value]?.code === option.code
}

// 点击打开选择器
function handleClick() {
  if (props.disabled || props.readonly) return
  showPopup.value = true
  if (!optionsCache.value['root']) {
    loadRegions('')
  }
}

// 加载地区数据
async function loadRegions(parentCode, level = 0) {
  const cacheKey = parentCode || 'root'
  if (optionsCache.value[cacheKey]) return
  
  loading.value = true
  try {
    let res
    if (level === 0) {
      // 加载省份
      res = await getProvincesApi()
    } else if (level === 1) {
      // 加载城市
      res = await getCitiesApi(parentCode)
    } else if (level === 2) {
      // 加载区县
      res = await getAreasApi(parentCode)
    } else if (level === 3) {
      // 加载街道
      res = await getStreetsApi(parentCode)
    } else if (level === 4) {
      // 加载村庄
      res = await getVillagesApi(parentCode)
    }
    
    if (Array.isArray(res)) {
      optionsCache.value[cacheKey] = res
    }
  } catch (e) {
    console.error('加载地区数据失败:', e)
  } finally {
    loading.value = false
  }
}

// 点击路径项
function handlePathClick(index) {
  currentLevel.value = index
}

// 选择选项
async function handleSelect(option) {
  // 更新选中路径
  const newPath = selectedPath.value.slice(0, currentLevel.value)
  newPath.push(option)
  selectedPath.value = newPath
  
  // 判断是否已选到最后一级
  if (currentLevel.value + 1 >= props.level) {
    // 完成选择
    const codes = selectedPath.value.map(p => p.code)
    emit('update:modelValue', codes)
    emit('change', codes)
    showPopup.value = false
  } else {
    // 加载下一级
    const nextLevel = currentLevel.value + 1
    currentLevel.value = nextLevel
    await loadRegions(option.code, nextLevel)
  }
}

// 监听值变化，回显数据
watch(() => props.modelValue, async (val) => {
  if (!val || (Array.isArray(val) && !val.length)) {
    selectedPath.value = []
    currentLevel.value = 0
    return
  }
  
  const codes = Array.isArray(val) ? val : [val]
  
  // 逐级加载并设置选中路径
  const path = []
  let parentCode = ''
  
  for (let i = 0; i < codes.length; i++) {
    const code = codes[i]
    const cacheKey = parentCode || 'root'
    if (!optionsCache.value[cacheKey]) {
      await loadRegions(parentCode, i)
    }
    
    const options = optionsCache.value[cacheKey] || []
    const option = options.find(o => o.code === code)
    if (option) {
      path.push(option)
      parentCode = code
    }
  }
  
  selectedPath.value = path
  currentLevel.value = path.length < props.level ? path.length : path.length - 1
}, { immediate: true })
</script>

<style lang="scss" scoped>
.zq-region-selector__popup {
  height: 70vh;
  display: flex;
  flex-direction: column;
  background-color: var(--color-bg-card);
}

.zq-region-selector__popup-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 24rpx 32rpx;
  border-bottom: 1rpx solid var(--color-divider);
}

.zq-region-selector__popup-title {
  font-size: 32rpx;
  font-weight: 500;
  color: var(--color-text-primary);
}

.zq-region-selector__popup-close {
  padding: 8rpx;
}

.zq-region-selector__path {
  display: flex;
  flex-wrap: wrap;
  gap: 16rpx;
  padding: 20rpx 32rpx;
  border-bottom: 1rpx solid var(--color-divider);
}

.zq-region-selector__path-item {
  font-size: 28rpx;
  color: var(--color-text-secondary);
}

.zq-region-selector__path-item--active {
  color: var(--color-primary);
  font-weight: 500;
}

.zq-region-selector__list {
  flex: 1;
  height: 0;
}

.zq-region-selector__loading,
.zq-region-selector__empty {
  display: flex;
  align-items: center;
  justify-content: center;
  min-height: 200rpx;
}

.zq-region-selector__item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 24rpx 32rpx;
  border-bottom: 1rpx solid var(--color-divider);
  font-size: 28rpx;
  color: var(--color-text-primary);
}

.zq-region-selector__item--selected {
  color: var(--color-primary);
  background-color: var(--color-primary-light);
}
</style>
