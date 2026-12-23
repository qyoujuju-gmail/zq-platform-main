<template>
  <view class="zq-rate" :class="[{ 'zq-rate--disabled': disabled, 'zq-rate--readonly': readonly }]">
    <view
      v-for="index in count"
      :key="index"
      class="zq-rate__item"
      :style="{ marginRight: index < count ? `${gutter}rpx` : '0' }"
      @click="handleSelect(index)"
    >
      <zq-icon
        :name="index <= currentValue ? activeIcon : icon"
        :size="size"
        :color="index <= currentValue ? activeColorVal : voidColorVal"
      />
    </view>
  </view>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  modelValue: { type: Number, default: 0 },
  count: { type: Number, default: 5 },
  size: { type: Number, default: 22 },
  gutter: { type: Number, default: 8 },
  icon: { type: String, default: 'star' },
  activeIcon: { type: String, default: 'star' },
  activeColor: { type: String, default: '' },
  voidColor: { type: String, default: '' },
  disabled: { type: Boolean, default: false },
  readonly: { type: Boolean, default: false },
  allowHalf: { type: Boolean, default: false },
})

const emit = defineEmits(['update:modelValue', 'change'])

const currentValue = computed(() => props.modelValue)
const activeColorVal = computed(() => props.activeColor || '#fbbf24')
const voidColorVal = computed(() => props.voidColor || 'var(--color-border)')

function handleSelect(index) {
  if (props.disabled || props.readonly) return
  const val = index === currentValue.value ? 0 : index
  emit('update:modelValue', val)
  emit('change', val)
}
</script>

<style lang="scss" scoped>
.zq-rate {
  display: inline-flex;
  align-items: center;
}

.zq-rate__item {
  display: flex;
  align-items: center;
  justify-content: center;
}

.zq-rate--disabled,
.zq-rate--readonly {
  opacity: 0.8;
}
</style>
