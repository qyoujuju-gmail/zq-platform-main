<template>
  <view class="zq-code-generator" :class="{ 'zq-code-generator--border': border }">
    <view v-if="label" class="zq-code-generator__label">
      <text v-if="required" class="zq-code-generator__required">*</text>
      <text class="zq-code-generator__label-text">{{ label }}</text>
    </view>
    <view class="zq-code-generator__body">
      <input
        class="zq-code-generator__input"
        :class="{ 'zq-code-generator__input--disabled': disabled || readonly }"
        :value="codeValue"
        :placeholder="placeholder"
        :disabled="true"
        readonly
      />
      <view 
        v-if="!readonly && !disabled" 
        class="zq-code-generator__btn"
        :class="{ 'zq-code-generator__btn--loading': loading }"
        @click="generateCode"
      >
        <zq-loading v-if="loading" size="small" color="var(--color-primary)" />
        <zq-icon v-else name="refresh-cw" :size="16" color="var(--color-primary)" />
      </view>
    </view>
    <!-- 错误信息 -->
    <view v-if="error && errorMessage" class="zq-code-generator__error">
      <text>{{ errorMessage }}</text>
    </view>
  </view>
</template>

<script setup>
import { ref, watch, onMounted } from 'vue'
import { useI18n } from 'vue-i18n'
import { post } from '@/utils/request'

const { t } = useI18n()

const props = defineProps({
  modelValue: {
    type: String,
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
  // 前缀
  prefix: {
    type: String,
    default: ''
  },
  // 分隔符
  separator: {
    type: String,
    default: ''
  },
  // 生成模式: date_seq/datetime/random/snowflake/uuid/custom
  generateMode: {
    type: String,
    default: 'date_seq'
  },
  // 日期格式
  dateFormat: {
    type: String,
    default: 'YYYYMMDD'
  },
  // 序号长度
  seqLength: {
    type: Number,
    default: 4
  },
  // 序号重置规则: daily/monthly/yearly/never
  seqResetRule: {
    type: String,
    default: 'daily'
  },
  // 随机字符长度
  randomLength: {
    type: Number,
    default: 6
  },
  // 自定义模板
  customTemplate: {
    type: String,
    default: ''
  },
  // 业务类型
  businessType: {
    type: String,
    default: 'default'
  },
  // 是否禁用
  disabled: {
    type: Boolean,
    default: false
  },
  // 是否只读
  readonly: {
    type: Boolean,
    default: false
  },
  // 是否必填
  required: {
    type: Boolean,
    default: false
  },
  // 是否在挂载时自动生成
  generateOnMount: {
    type: Boolean,
    default: true
  },
  // 是否为编辑模式（编辑模式下不自动生成）
  isEdit: {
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
  },
  // 是否显示底部边框
  border: {
    type: Boolean,
    default: true
  }
})

const emit = defineEmits(['update:modelValue', 'change'])

const codeValue = ref('')
const loading = ref(false)
const hasGenerated = ref(false)

// 生成编码
async function generateCode() {
  if (loading.value) return
  
  loading.value = true
  
  try {
    const response = await post('/api/core/code-generator/generate', {
      prefix: props.prefix,
      separator: props.separator,
      generate_mode: props.generateMode,
      date_format: props.dateFormat,
      seq_length: props.seqLength,
      seq_reset_rule: props.seqResetRule,
      random_length: props.randomLength,
      custom_template: props.customTemplate,
      business_type: props.businessType
    })
    
    if (response && response.code) {
      codeValue.value = response.code
      hasGenerated.value = true
      emit('update:modelValue', response.code)
      emit('change', response.code)
    }
  } catch (error) {
    console.error('生成编码失败:', error)
    uni.showToast({
      title: t('codeGenerator.generateFailed'),
      icon: 'none'
    })
  } finally {
    loading.value = false
  }
}

// 监听外部值变化
watch(
  () => props.modelValue,
  (newVal) => {
    if (newVal !== undefined && newVal !== codeValue.value) {
      codeValue.value = newVal
      if (newVal) {
        hasGenerated.value = true
      }
    }
  },
  { immediate: true }
)

onMounted(() => {
  // 如果初始就有值，确保显示
  if (props.modelValue) {
    codeValue.value = props.modelValue
    hasGenerated.value = true
  }
  
  // 只有在非编辑模式下，且需要自动生成，且当前没有值时才生成
  if (!props.isEdit && props.generateOnMount && !props.modelValue && !hasGenerated.value) {
    generateCode()
  }
})

// 暴露方法
defineExpose({
  generateCode
})
</script>

<style lang="scss" scoped>
.zq-code-generator {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  padding: 12rpx 32rpx;
  background-color: var(--color-bg-card);
  min-height: 88rpx;
  position: relative;
}

.zq-code-generator--border::after {
  content: '';
  position: absolute;
  bottom: 0;
  left: 32rpx;
  right: 32rpx;
  height: 1rpx;
  background-color: var(--color-divider);
}

.zq-code-generator__label {
  display: flex;
  align-items: center;
  flex-shrink: 0;
  margin-right: 24rpx;
  width: 180rpx;
}

.zq-code-generator__required {
  color: var(--color-error);
  font-size: 28rpx;
  margin-right: 4rpx;
}

.zq-code-generator__label-text {
  font-size: 28rpx;
  color: var(--color-text-primary);
}

.zq-code-generator__body {
  flex: 1;
  display: flex;
  align-items: center;
  min-width: 0;
}

.zq-code-generator__input {
  flex: 1;
  font-size: 28rpx;
  color: var(--color-text-primary);
  min-width: 0;
  height: 48rpx;
  line-height: 48rpx;
  text-align: left;
}

.zq-code-generator__input--disabled {
  color: var(--color-text-secondary);
}

.zq-code-generator__btn {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 48rpx;
  height: 48rpx;
  border-radius: 8rpx;
  margin-left: 16rpx;
  flex-shrink: 0;
}

.zq-code-generator__btn--loading {
  opacity: 0.6;
}

.zq-code-generator__error {
  width: 100%;
  padding-top: 8rpx;
  font-size: 24rpx;
  color: var(--color-error);
}
</style>
