<template>
  <view class="zq-signature" :class="{ 'zq-signature--border': border }">
    <view v-if="label" class="zq-signature__label">
      <text v-if="required" class="zq-signature__required">*</text>
      <text>{{ label }}</text>
    </view>
    <view class="zq-signature__content">
      <!-- 已有签名时显示图片 -->
      <view v-if="hasSignature" class="zq-signature__preview" :style="canvasStyle" @click="handlePreview">
        <image
          class="zq-signature__image"
          :src="signatureUrl"
          mode="aspectFit"
        />
        <view v-if="!disabled && !readonly" class="zq-signature__actions">
          <view class="zq-signature__action-btn" @click.stop="goToSignaturePage">
            <zq-icon name="pen-line" :size="16" color="#fff" />
            <text class="zq-signature__action-text">{{ t('form.redoSignature') }}</text>
          </view>
          <view class="zq-signature__action-btn zq-signature__action-btn--danger" @click.stop="handleClear">
            <zq-icon name="trash-2" :size="16" color="#fff" />
            <text class="zq-signature__action-text">{{ t('common.delete') }}</text>
          </view>
        </view>
      </view>
      
      <!-- 未签名时显示触发区域 -->
      <view
        v-else
        class="zq-signature__trigger"
        :class="{ 'zq-signature__trigger--disabled': disabled || readonly }"
        :style="canvasStyle"
        @click="goToSignaturePage"
      >
        <zq-icon name="pen-line" :size="40" color="var(--color-text-placeholder)" />
        <!-- <text class="zq-signature__trigger-text">{{ placeholderText }}</text> -->
        <text class="zq-signature__trigger-hint">{{ t('form.tapToSign') }}</text>
      </view>
    </view>
    <!-- 错误信息 -->
    <view v-if="error && errorMessage" class="zq-signature__error">
      <text>{{ errorMessage }}</text>
    </view>
  </view>
</template>

<script setup>
import { ref, computed, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { getFileUrl } from '@/composables/useFileUrl'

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
  penColor: {
    type: String,
    default: '#000000'
  },
  penWidth: {
    type: Number,
    default: 2
  },
  backgroundColor: {
    type: String,
    default: 'transparent'
  },
  height: {
    type: Number,
    default: 200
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
  error: {
    type: Boolean,
    default: false
  },
  errorMessage: {
    type: String,
    default: ''
  },
  border: {
    type: Boolean,
    default: true
  }
})

const emit = defineEmits(['update:modelValue', 'change', 'signed', 'cleared'])

// 状态
const signatureUrl = ref('')
const hasSignature = computed(() => !!props.modelValue && !!signatureUrl.value)

// 计算属性
const canvasStyle = computed(() => ({
  width: '100%',
  height: `${props.height}rpx`
}))

const placeholderText = computed(() => 
  props.placeholder || t('form.signHere')
)

// 跳转到签名页面
function goToSignaturePage() {
  if (props.disabled || props.readonly) return
  
  // 将配置传递给签名页面
  const params = {
    penColor: props.penColor,
    penWidth: props.penWidth,
    backgroundColor: props.backgroundColor
  }
  
  // 使用事件总线传递回调
  uni.$once('signatureComplete', (fileId) => {
    if (fileId) {
      emit('update:modelValue', fileId)
      emit('change', fileId)
      emit('signed')
      loadSignature(fileId)
    }
  })
  
  uni.navigateTo({
    url: `/pages-other/signature/index?params=${encodeURIComponent(JSON.stringify(params))}`
  })
}

// 清除签名
function handleClear() {
  if (props.disabled || props.readonly) return
  
  signatureUrl.value = ''
  emit('update:modelValue', '')
  emit('change', '')
  emit('cleared')
}

// 预览签名
function handlePreview() {
  if (signatureUrl.value) {
    uni.previewImage({
      urls: [signatureUrl.value],
      current: signatureUrl.value
    })
  }
}

// 加载已有签名
async function loadSignature(fileId) {
  if (!fileId) {
    signatureUrl.value = ''
    return
  }
  
  try {
    const url = await getFileUrl(fileId)
    signatureUrl.value = url || ''
  } catch (error) {
    console.error('Load signature failed:', error)
    signatureUrl.value = ''
  }
}

// 监听 modelValue 变化
watch(
  () => props.modelValue,
  (newValue) => {
    if (newValue) {
      loadSignature(newValue)
    } else {
      signatureUrl.value = ''
    }
  },
  { immediate: true }
)
</script>

<style lang="scss" scoped>
.zq-signature {
  width: 100%;
  &--border {
    padding: 24rpx;
    background-color: var(--color-bg-card);
    border-bottom: 1rpx solid var(--color-border);
  }
  
  &__label {
    display: flex;
    align-items: center;
    margin-bottom: 16rpx;
    font-size: 28rpx;
    color: var(--color-text-primary);
  }
  
  &__required {
    color: var(--color-error);
    margin-right: 4rpx;
  }
  
  &__content {
    width: 100%;
  }
  
  &__trigger {
    position: relative;
    width: 100%;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    gap: 16rpx;
    border: 2rpx dashed var(--color-border);
    border-radius: 16rpx;
    background-color: var(--color-bg-page);
    
    &:active {
      border-color: var(--color-primary);
      background-color: var(--color-primary-light);
    }
    
    &--disabled {
      opacity: 0.6;
    }
  }
  
  &__trigger-text {
    font-size: 28rpx;
    color: var(--color-text-placeholder);
  }
  
  &__trigger-hint {
    font-size: 24rpx;
    color: var(--color-text-secondary);
  }
  
  &__preview {
    position: relative;
    width: 100%;
    border: 2rpx solid var(--color-border);
    border-radius: 16rpx;
    background-color: var(--color-bg-page);
    overflow: hidden;
  }
  
  &__image {
    width: 100%;
    height: 100%;
  }
  
  &__actions {
    position: absolute;
    bottom: 0;
    left: 0;
    right: 0;
    display: flex;
    background-color: rgba(0, 0, 0, 0.6);
  }
  
  &__action-btn {
    flex: 1;
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 8rpx;
    padding: 20rpx 0;
    
    &:active {
      background-color: rgba(255, 255, 255, 0.1);
    }
    
    &--danger {
      border-left: 1rpx solid rgba(255, 255, 255, 0.2);
    }
  }
  
  &__action-text {
    font-size: 24rpx;
    color: #fff;
  }
  
  &__error {
    margin-top: 8rpx;
    font-size: 24rpx;
    color: var(--color-error);
  }
}
</style>
