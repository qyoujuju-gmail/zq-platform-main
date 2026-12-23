<template>
  <view class="page" :style="themeVars">
    <zq-navbar :title="t('demo.advanced')" show-back />

    <view class="page-content">
      <!-- 图片选择器 -->
      <view class="demo-block">
        <text class="demo-block__title">{{ t('demo.imageSelector') }}</text>
        <view class="demo-card--plain">
          <zq-image-selector 
            v-model="singleImage" 
            :label="t('demo.singleImage')" 
          />
        </view>
        <view class="demo-card--plain" style="margin-top: 16rpx;">
          <zq-image-selector 
            v-model="multiImages" 
            :label="t('demo.multiImage')" 
            multiple 
            :max-count="9" 
          />
        </view>
      </view>

      <!-- 文件选择器 -->
      <view class="demo-block">
        <text class="demo-block__title">{{ t('demo.fileSelector') }}</text>
        <view class="demo-card--plain">
          <zq-file-selector 
            v-model="singleFile" 
            :label="t('demo.singleFile')" 
          />
        </view>
        <view class="demo-card--plain" style="margin-top: 16rpx;">
          <zq-file-selector 
            v-model="multiFiles" 
            :label="t('demo.multiFile')" 
            multiple 
            :max-count="5" 
          />
        </view>
      </view>

      <!-- 用户选择器 -->
      <view class="demo-block">
        <text class="demo-block__title">{{ t('demo.userSelector') }}</text>
        <view class="demo-card">
          <view class="demo-card__label">{{ t('demo.singleSelect') }}</view>
          <zq-user-selector v-model="singleUser" />
        </view>
        <view class="demo-card" style="margin-top: 16rpx;">
          <view class="demo-card__label">{{ t('demo.multiSelect') }}</view>
          <zq-user-selector v-model="multiUsers" multiple />
        </view>
        <view class="demo-info">
          <text class="demo-info__label">{{ t('demo.selectedValue') }}:</text>
          <text class="demo-info__value">{{ singleUser || '-' }}</text>
        </view>
        <view class="demo-info">
          <text class="demo-info__label">{{ t('demo.selectedValues') }}:</text>
          <text class="demo-info__value">{{ multiUsers.length ? multiUsers.join(', ') : '-' }}</text>
        </view>
      </view>

      <!-- 部门选择器 -->
      <view class="demo-block">
        <text class="demo-block__title">{{ t('demo.deptSelector') }}</text>
        <view class="demo-card">
          <view class="demo-card__label">{{ t('demo.singleSelect') }}</view>
          <zq-dept-selector v-model="singleDept" />
        </view>
        <view class="demo-card" style="margin-top: 16rpx;">
          <view class="demo-card__label">{{ t('demo.multiSelect') }}</view>
          <zq-dept-selector v-model="multiDepts" multiple />
        </view>
        <view class="demo-info">
          <text class="demo-info__label">{{ t('demo.selectedValue') }}:</text>
          <text class="demo-info__value">{{ singleDept || '-' }}</text>
        </view>
        <view class="demo-info">
          <text class="demo-info__label">{{ t('demo.selectedValues') }}:</text>
          <text class="demo-info__value">{{ multiDepts.length ? multiDepts.join(', ') : '-' }}</text>
        </view>
      </view>

      <!-- 地区选择器 -->
      <view class="demo-block">
        <text class="demo-block__title">{{ t('demo.regionSelector') }}</text>
        <view class="demo-card">
          <zq-region-selector 
            v-model="region2" 
            :label="t('demo.provinceCity')" 
            :level="2"
          />
          <zq-region-selector 
            v-model="region3" 
            :label="t('demo.provinceCityDistrict')" 
            :level="3"
            :border="false"
          />
        </view>
        <view class="demo-info">
          <text class="demo-info__label">{{ t('demo.level2Value') }}:</text>
          <text class="demo-info__value">{{ region2.length ? region2.join(' / ') : '-' }}</text>
        </view>
        <view class="demo-info">
          <text class="demo-info__label">{{ t('demo.level3Value') }}:</text>
          <text class="demo-info__value">{{ region3.length ? region3.join(' / ') : '-' }}</text>
        </view>
      </view>

      <!-- 级联选择器 -->
      <view class="demo-block">
        <text class="demo-block__title">{{ t('demo.cascader') }}</text>
        <view class="demo-card">
          <view class="demo-card__label">{{ t('demo.singleSelect') }}</view>
          <zq-cascader 
            v-model="cascaderValue" 
            :options="cascaderOptions"
          />
        </view>
        <view class="demo-card" style="margin-top: 16rpx;">
          <view class="demo-card__label">{{ t('demo.multiSelect') }}</view>
          <zq-cascader 
            v-model="cascaderMultiValue" 
            :options="cascaderOptions"
            multiple
          />
        </view>
        <view class="demo-info">
          <text class="demo-info__label">{{ t('demo.selectedValue') }}:</text>
          <text class="demo-info__value">{{ cascaderValue.length ? cascaderValue.join(' / ') : '-' }}</text>
        </view>
        <view class="demo-info">
          <text class="demo-info__label">{{ t('demo.selectedValues') }}:</text>
          <text class="demo-info__value">{{ cascaderMultiValue.length ? cascaderMultiValue.map(p => p.join('/')).join('; ') : '-' }}</text>
        </view>
      </view>

      <!-- 编码生成器 -->
      <view class="demo-block">
        <text class="demo-block__title">{{ t('demo.codeGenerator') }}</text>
        <view class="demo-card">
          <zq-code-generator
            v-model="codeValue1"
            :label="t('codeGenerator.modeOptions.date_seq')"
            generate-mode="date_seq"
            prefix="ORD"
            separator="-"
            :seq-length="4"
            seq-reset-rule="daily"
          />
        </view>
        <view class="demo-card" style="margin-top: 16rpx;">
          <zq-code-generator
            v-model="codeValue2"
            :label="t('codeGenerator.modeOptions.random')"
            generate-mode="random"
            prefix="RND"
            separator="-"
            :random-length="8"
          />
        </view>
        <view class="demo-card" style="margin-top: 16rpx;">
          <zq-code-generator
            v-model="codeValue3"
            :label="t('codeGenerator.modeOptions.uuid')"
            generate-mode="uuid"
            prefix="UUID"
            separator="-"
          />
        </view>
        <view class="demo-info">
          <text class="demo-info__label">{{ t('codeGenerator.modeOptions.date_seq') }}:</text>
          <text class="demo-info__value">{{ codeValue1 || '-' }}</text>
        </view>
        <view class="demo-info">
          <text class="demo-info__label">{{ t('codeGenerator.modeOptions.random') }}:</text>
          <text class="demo-info__value">{{ codeValue2 || '-' }}</text>
        </view>
        <view class="demo-info">
          <text class="demo-info__label">{{ t('codeGenerator.modeOptions.uuid') }}:</text>
          <text class="demo-info__value">{{ codeValue3 || '-' }}</text>
        </view>
      </view>

      <!-- 下拉选择器 -->
      <view class="demo-block">
        <text class="demo-block__title">{{ t('demo.selector') }}</text>
        <view class="demo-card">
          <zq-selector 
            v-model="selectorValue" 
            :label="t('demo.singleSelect')" 
            :options="selectorOptions"
          />
        </view>
        <view class="demo-card" style="margin-top: 16rpx;">
          <zq-selector 
            v-model="multiSelectorValue" 
            :label="t('demo.multiSelect')" 
            :options="selectorOptions"
            multiple
            filterable
            :border="false"
          />
        </view>
        <view class="demo-info">
          <text class="demo-info__label">{{ t('demo.selectedValue') }}:</text>
          <text class="demo-info__value">{{ selectorValue || '-' }}</text>
        </view>
        <view class="demo-info">
          <text class="demo-info__label">{{ t('demo.selectedValues') }}:</text>
          <text class="demo-info__value">{{ multiSelectorValue.length ? multiSelectorValue.join(', ') : '-' }}</text>
        </view>
      </view>
    </view>
  </view>
</template>

<script setup>
import { ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { useTheme } from '../composables/useTheme'

const { t } = useI18n()
const { themeVars } = useTheme()

// 图片选择器
const singleImage = ref('')
const multiImages = ref([])

// 文件选择器
const singleFile = ref('')
const multiFiles = ref([])

// 用户选择器
const singleUser = ref('')
const multiUsers = ref([])

// 部门选择器
const singleDept = ref('')
const multiDepts = ref([])

// 地区选择器
const region2 = ref([])
const region3 = ref([])

// 级联选择器
const cascaderValue = ref([])
const cascaderMultiValue = ref([])

// 编码生成器
const codeValue1 = ref('')
const codeValue2 = ref('')
const codeValue3 = ref('')

// 下拉选择器
const selectorValue = ref('')
const multiSelectorValue = ref([])
const selectorOptions = ref([
  { label: '选项一', value: 'option1' },
  { label: '选项二', value: 'option2' },
  { label: '选项三', value: 'option3' },
  { label: '选项四', value: 'option4' },
  { label: '选项五', value: 'option5' },
  { label: '选项六（禁用）', value: 'option6', disabled: true }
])

const cascaderOptions = ref([
  {
    value: 'electronics',
    label: '电子产品',
    children: [
      {
        value: 'phone',
        label: '手机',
        children: [
          { value: 'iphone', label: 'iPhone' },
          { value: 'android', label: 'Android' }
        ]
      },
      {
        value: 'computer',
        label: '电脑',
        children: [
          { value: 'laptop', label: '笔记本' },
          { value: 'desktop', label: '台式机' }
        ]
      }
    ]
  },
  {
    value: 'clothing',
    label: '服装',
    children: [
      {
        value: 'men',
        label: '男装',
        children: [
          { value: 'shirt', label: '衬衫' },
          { value: 'pants', label: '裤子' }
        ]
      },
      {
        value: 'women',
        label: '女装',
        children: [
          { value: 'dress', label: '连衣裙' },
          { value: 'skirt', label: '半身裙' }
        ]
      }
    ]
  }
])
</script>

<style lang="scss" scoped>
.page {
  min-height: 100vh;
  background-color: var(--color-bg-page);
}

.page-content {
  padding: 24rpx;
  padding-bottom: 80rpx;
}

.demo-block {
  margin-bottom: 32rpx;
}

.demo-block__title {
  font-size: 28rpx;
  font-weight: 600;
  color: var(--color-text-primary);
  padding: 0 8rpx 20rpx;
  display: block;
}

.demo-card {
  border-radius: 16rpx;
  overflow: hidden;
  background-color: var(--color-bg-card);
  padding: 24rpx 32rpx;
}

.demo-card__label {
  font-size: 28rpx;
  color: var(--color-text-primary);
  margin-bottom: 16rpx;
}

.demo-card--plain {
  border-radius: 16rpx;
  overflow: hidden;
}

.demo-info {
  display: flex;
  align-items: flex-start;
  padding: 16rpx 8rpx;
  gap: 16rpx;
}

.demo-info__label {
  font-size: 24rpx;
  color: var(--color-text-secondary);
  flex-shrink: 0;
}

.demo-info__value {
  font-size: 24rpx;
  color: var(--color-text-primary);
  word-break: break-all;
}
</style>
