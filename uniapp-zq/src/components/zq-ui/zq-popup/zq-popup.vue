<template>
  <view
    v-if="showPopup"
    class="zq-popup"
    :class="[`zq-popup--${position}`]"
    :style="{ zIndex }"
    @tap.stop
    @click.stop
    catchtouchmove="true"
  >
    <zq-overlay v-if="overlay" :show="visible" :z-index="zIndex" @click="handleOverlayClick" />
    <view
      class="zq-popup__content"
      :class="[
        `zq-popup__content--${position}`,
        { 'zq-popup__content--round': round },
        { 'zq-popup__content--visible': visible },
      ]"
      :style="contentStyle"
    >
      <view v-if="closeable" class="zq-popup__close" @click="handleClose">
        <zq-icon name="x" :size="18" color="var(--color-text-secondary)" />
      </view>
      <text v-if="title" class="zq-popup__title">{{ title }}</text>
      <slot />
    </view>
  </view>
</template>

<script setup>
import { ref, watch, nextTick, computed } from 'vue'

const props = defineProps({
  show: { type: Boolean, default: false },
  position: {
    type: String,
    default: 'center',
    validator: (v) => ['top', 'bottom', 'left', 'right', 'center'].includes(v),
  },
  round: { type: Boolean, default: false },
  overlay: { type: Boolean, default: true },
  closeOnClickOverlay: { type: Boolean, default: true },
  closeable: { type: Boolean, default: false },
  title: { type: String, default: '' },
  zIndex: { type: Number, default: 1000 },
  customStyle: { type: Object, default: () => ({}) },
  width: { type: String, default: '' },
})

const emit = defineEmits(['update:show', 'open', 'close', 'opened', 'closed'])

const showPopup = ref(false)
const visible = ref(false)

const contentStyle = computed(() => {
  const style = {
    zIndex: props.zIndex + 1,
    ...props.customStyle,
  }
  // 如果指定了 width prop，添加到样式中
  if (props.width) {
    style.width = props.width
  }
  return style
})

watch(() => props.show, (val) => {
  if (val) {
    showPopup.value = true
    emit('open')
    nextTick(() => {
      setTimeout(() => {
        visible.value = true
        emit('opened')
      }, 10)
    })
  } else {
    visible.value = false
    emit('close')
    setTimeout(() => {
      showPopup.value = false
      emit('closed')
    }, 300)
  }
}, { immediate: true })

function handleOverlayClick() {
  if (props.closeOnClickOverlay) {
    handleClose()
  }
}

function handleClose() {
  emit('update:show', false)
}
</script>

<style lang="scss" scoped>
.zq-popup {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  pointer-events: none;
}

.zq-popup__content {
  position: fixed;
  background-color: var(--color-bg-card);
  pointer-events: auto;
  transition: transform 0.3s ease, opacity 0.3s ease;
  max-height: 100vh;
  overflow-y: auto;
}

/* Center */
.zq-popup__content--center {
  top: 50%;
  left: 50%;
  transform: translate(-50%, -50%) scale(0.9);
  opacity: 0;
  min-width: 560rpx;
  border-radius: 24rpx;
}
.zq-popup__content--center.zq-popup__content--visible {
  transform: translate(-50%, -50%) scale(1);
  opacity: 1;
}

/* Bottom */
.zq-popup__content--bottom {
  bottom: 0;
  left: 0;
  right: 0;
  transform: translateY(100%);
}
.zq-popup__content--bottom.zq-popup__content--visible {
  transform: translateY(0);
}
.zq-popup__content--bottom.zq-popup__content--round {
  border-radius: 32rpx 32rpx 0 0;
}

/* Top */
.zq-popup__content--top {
  top: 0;
  left: 0;
  right: 0;
  transform: translateY(-100%);
}
.zq-popup__content--top.zq-popup__content--visible {
  transform: translateY(0);
}
.zq-popup__content--top.zq-popup__content--round {
  border-radius: 0 0 32rpx 32rpx;
}

/* Left */
.zq-popup__content--left {
  top: 0;
  left: 0;
  bottom: 0;
  width: 70%;
  transform: translateX(-100%);
}
.zq-popup__content--left.zq-popup__content--visible {
  transform: translateX(0);
}

/* Right */
.zq-popup__content--right {
  top: 0;
  right: 0;
  bottom: 0;
  width: 70%;
  transform: translateX(100%);
}
.zq-popup__content--right.zq-popup__content--visible {
  transform: translateX(0);
}

.zq-popup__close {
  position: absolute;
  top: 24rpx;
  right: 24rpx;
  z-index: 1;
  padding: 8rpx;
}

.zq-popup__title {
  display: block;
  text-align: center;
  font-size: 32rpx;
  font-weight: 600;
  color: var(--color-text-primary);
  padding: 32rpx 32rpx 16rpx;
  line-height: 1.4;
}
</style>
