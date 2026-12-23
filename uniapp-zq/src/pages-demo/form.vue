<template>
  <view class="page" :style="themeVars">
    <zq-navbar :title="t('demo.form')" show-back />

    <view class="page-content">
      <!-- Input -->
      <view class="demo-block">
        <text class="demo-block__title">{{ t('demo.input') }}</text>
        <view class="demo-card">
          <zq-input v-model="inputVal1" label="Basic" placeholder="Please input" />
          <zq-input v-model="inputVal2" label="Clearable" placeholder="Clearable input" clearable />
          <zq-input v-model="inputVal3" label="Password" placeholder="Password" password />
          <zq-input v-model="inputVal4" label="Disabled" placeholder="Disabled" disabled />
          <zq-input v-model="inputVal5" label="With Icon" placeholder="Search" prefix-icon="search" clearable />
          <zq-input v-model="inputVal6" label="Required" placeholder="Required field" required :border="false" />
        </view>
        <view class="demo-card" style="margin-top: 16rpx;">
          <zq-input v-model="inputVal7" label="Error" placeholder="Error state" error error-message="This field is required" :border="false" />
        </view>
      </view>

      <!-- Textarea -->
      <view class="demo-block">
        <text class="demo-block__title">{{ t('demo.textarea') }}</text>
        <view class="demo-card">
          <zq-textarea v-model="textareaVal1" label="Basic" placeholder="Please input content" />
          <zq-textarea v-model="textareaVal2" label="Word Limit" placeholder="Max 100 characters" :maxlength="100" show-word-limit />
          <zq-textarea v-model="textareaVal3" label="Auto Height" placeholder="Auto height textarea" auto-height :border="false" />
        </view>
      </view>

      <!-- Switch -->
      <view class="demo-block">
        <text class="demo-block__title">{{ t('demo.switchComp') }}</text>
        <view class="demo-card">
          <zq-cell title="Basic" center>
            <template #default>
              <zq-switch v-model="switchVal1" />
            </template>
          </zq-cell>
          <zq-cell title="Disabled" center>
            <template #default>
              <zq-switch v-model="switchVal2" disabled />
            </template>
          </zq-cell>
          <zq-cell title="Small" center>
            <template #default>
              <zq-switch v-model="switchVal3" size="small" />
            </template>
          </zq-cell>
          <zq-cell title="Custom Color" center :border="false">
            <template #default>
              <zq-switch v-model="switchVal4" active-color="#10b981" />
            </template>
          </zq-cell>
        </view>
      </view>

      <!-- Checkbox -->
      <view class="demo-block">
        <text class="demo-block__title">{{ t('demo.checkbox') }}</text>
        <view class="demo-block__content">
          <view class="demo-row">
            <zq-checkbox v-model="checkVal1" label="Option A" />
            <zq-checkbox v-model="checkVal2" label="Option B" />
          </view>
          <view class="demo-row">
            <zq-checkbox v-model="checkVal3" label="Disabled" disabled />
            <zq-checkbox v-model="checkVal4" shape="square" label="Square" />
          </view>
          <view class="demo-row">
            <zq-checkbox v-model="checkVal5" checked-color="#10b981" label="Custom Color" />
          </view>
        </view>
      </view>

      <!-- Radio -->
      <view class="demo-block">
        <text class="demo-block__title">{{ t('demo.radio') }}</text>
        <view class="demo-block__content">
          <view class="demo-row">
            <zq-radio v-model="radioVal" :name="1" label="Option 1" />
            <zq-radio v-model="radioVal" :name="2" label="Option 2" />
            <zq-radio v-model="radioVal" :name="3" label="Option 3" />
          </view>
          <view class="demo-row">
            <zq-radio v-model="radioVal2" :name="1" label="Disabled" disabled />
            <zq-radio v-model="radioVal2" :name="2" label="Custom" checked-color="#10b981" />
          </view>
        </view>
      </view>

      <!-- Stepper -->
      <view class="demo-block">
        <text class="demo-block__title">{{ t('demo.stepper') }}</text>
        <view class="demo-card">
          <zq-cell title="Basic" center>
            <template #default>
              <zq-stepper v-model="stepperVal1" />
            </template>
          </zq-cell>
          <zq-cell title="Range (1-10)" center>
            <template #default>
              <zq-stepper v-model="stepperVal2" :min="1" :max="10" />
            </template>
          </zq-cell>
          <zq-cell title="Step: 5" center>
            <template #default>
              <zq-stepper v-model="stepperVal3" :step="5" :min="0" :max="100" />
            </template>
          </zq-cell>
          <zq-cell title="Round" center :border="false">
            <template #default>
              <zq-stepper v-model="stepperVal4" theme="round" />
            </template>
          </zq-cell>
        </view>
      </view>

      <!-- Rate -->
      <view class="demo-block">
        <text class="demo-block__title">{{ t('demo.rate') }}</text>
        <view class="demo-card">
          <zq-cell title="Basic" center>
            <template #default>
              <zq-rate v-model="rateVal1" />
            </template>
          </zq-cell>
          <zq-cell title="Custom Color" center>
            <template #default>
              <zq-rate v-model="rateVal2" active-color="#ef4444" />
            </template>
          </zq-cell>
          <zq-cell title="Custom Count" center>
            <template #default>
              <zq-rate v-model="rateVal3" :count="7" :size="18" />
            </template>
          </zq-cell>
          <zq-cell title="Readonly" center :border="false">
            <template #default>
              <zq-rate :model-value="4" readonly />
            </template>
          </zq-cell>
        </view>
      </view>

      <!-- Slider -->
      <view class="demo-block">
        <text class="demo-block__title">{{ t('demo.slider') }}</text>
        <view class="demo-block__content">
          <text class="demo-label">Basic</text>
          <zq-slider v-model="sliderVal1" />
          <text class="demo-label">Show Value</text>
          <zq-slider v-model="sliderVal2" show-value />
          <text class="demo-label">Step: 10</text>
          <zq-slider v-model="sliderVal3" :step="10" show-value />
          <text class="demo-label">Disabled</text>
          <zq-slider :model-value="50" disabled />
        </view>
      </view>

      <!-- SearchBar -->
      <view class="demo-block">
        <text class="demo-block__title">{{ t('demo.searchBar') }}</text>
        <view class="demo-card">
          <zq-search-bar v-model="searchVal1" />
        </view>
        <view class="demo-card" style="margin-top: 16rpx;">
          <zq-search-bar v-model="searchVal2" show-action shape="square" />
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

const inputVal1 = ref('')
const inputVal2 = ref('')
const inputVal3 = ref('')
const inputVal4 = ref('Disabled value')
const inputVal5 = ref('')
const inputVal6 = ref('')
const inputVal7 = ref('')

const textareaVal1 = ref('')
const textareaVal2 = ref('')
const textareaVal3 = ref('')

const switchVal1 = ref(true)
const switchVal2 = ref(true)
const switchVal3 = ref(false)
const switchVal4 = ref(true)

const checkVal1 = ref(true)
const checkVal2 = ref(false)
const checkVal3 = ref(true)
const checkVal4 = ref(false)
const checkVal5 = ref(true)

const radioVal = ref(1)
const radioVal2 = ref(2)

const stepperVal1 = ref(1)
const stepperVal2 = ref(5)
const stepperVal3 = ref(10)
const stepperVal4 = ref(1)

const rateVal1 = ref(3)
const rateVal2 = ref(4)
const rateVal3 = ref(5)

const sliderVal1 = ref(50)
const sliderVal2 = ref(30)
const sliderVal3 = ref(40)

const searchVal1 = ref('')
const searchVal2 = ref('')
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

.demo-block__content {
  padding: 24rpx;
  background-color: var(--color-bg-card);
  border-radius: 16rpx;
}

.demo-card {
  border-radius: 16rpx;
  overflow: hidden;
}

.demo-row {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 24rpx;
  margin-bottom: 20rpx;

  &:last-child { margin-bottom: 0; }
}

.demo-label {
  display: block;
  font-size: 24rpx;
  color: var(--color-text-secondary);
  margin-bottom: 12rpx;
  margin-top: 16rpx;

  &:first-child { margin-top: 0; }
}
</style>
