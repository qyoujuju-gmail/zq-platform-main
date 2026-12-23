<template>
  <view class="zq-formula-input">
    <!-- 带 label 模式 -->
    <view v-if="label" class="zq-formula-input__cell">
      <view class="zq-formula-input__label">
        <text v-if="required" class="zq-formula-input__required">*</text>
        <text>{{ label }}</text>
      </view>
      <view class="zq-formula-input__body">
        <view class="zq-formula-input__input-wrapper">
          <input
            class="zq-formula-input__input"
            :value="displayValue"
            :placeholder="placeholder"
            :disabled="true"
            readonly
          />
          <view v-if="showFormula && formula" class="zq-formula-input__fx">
            <text class="zq-formula-input__fx-text">fx</text>
          </view>
        </view>
      </view>
    </view>
    
    <!-- 无 label 模式 -->
    <view v-else class="zq-formula-input__inline">
      <view class="zq-formula-input__input-wrapper">
        <input
          class="zq-formula-input__input"
          :value="displayValue"
          :placeholder="placeholder"
          :disabled="true"
          readonly
        />
        <view v-if="showFormula && formula" class="zq-formula-input__fx">
          <text class="zq-formula-input__fx-text">fx</text>
        </view>
      </view>
    </view>
    
    <!-- 错误信息 -->
    <view v-if="error && errorMessage" class="zq-formula-input__error">
      <text>{{ errorMessage }}</text>
    </view>
  </view>
</template>

<script setup>
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'

const { t } = useI18n()

const props = defineProps({
  modelValue: {
    type: [Number, String],
    default: null
  },
  label: {
    type: String,
    default: ''
  },
  placeholder: {
    type: String,
    default: ''
  },
  // 公式表达式
  formula: {
    type: String,
    default: ''
  },
  // 小数精度
  precision: {
    type: Number,
    default: 2
  },
  // 是否显示公式标识
  showFormula: {
    type: Boolean,
    default: true
  },
  // 是否必填
  required: {
    type: Boolean,
    default: false
  },
  // 是否有错误
  error: {
    type: Boolean,
    default: false
  },
  // 错误信息
  errorMessage: {
    type: String,
    default: ''
  }
})

// 显示值
const displayValue = computed(() => {
  if (props.modelValue !== null && props.modelValue !== undefined && props.modelValue !== '') {
    const num = typeof props.modelValue === 'number' ? props.modelValue : parseFloat(props.modelValue)
    if (!isNaN(num)) {
      return num.toFixed(props.precision)
    }
  }
  return ''
})
</script>

<style lang="scss" scoped>
.zq-formula-input {
  width: 100%;
}

.zq-formula-input__cell {
  background-color: var(--color-bg-card);
  padding: 24rpx 32rpx;
}

.zq-formula-input__label {
  display: flex;
  align-items: center;
  font-size: 28rpx;
  color: var(--color-text-primary);
  margin-bottom: 16rpx;
}

.zq-formula-input__required {
  color: var(--color-error);
  margin-right: 4rpx;
}

.zq-formula-input__body {
  width: 100%;
}

.zq-formula-input__inline {
  width: 100%;
}

.zq-formula-input__input-wrapper {
  display: flex;
  align-items: center;
  background-color: var(--color-bg-page);
  border-radius: 12rpx;
  padding: 0 24rpx;
  height: 80rpx;
}

.zq-formula-input__input {
  flex: 1;
  height: 100%;
  font-size: 28rpx;
  color: var(--color-text-secondary);
  background-color: transparent;
}

.zq-formula-input__fx {
  display: flex;
  align-items: center;
  justify-content: center;
  margin-left: 16rpx;
  flex-shrink: 0;
}

.zq-formula-input__fx-text {
  font-size: 24rpx;
  font-style: italic;
  color: var(--color-text-placeholder);
}

.zq-formula-input__error {
  padding: 8rpx 32rpx;
  font-size: 24rpx;
  color: var(--color-error);
}
</style>
