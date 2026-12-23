<template>
  <view
    v-if="show"
    class="zq-overlay"
    :class="[{ 'zq-overlay--show': visible }]"
    :style="{ zIndex, backgroundColor: customStyle }"
    @tap.stop="handleClick"
    @click.stop="handleClick"
    @touchmove.stop.prevent="noop"
    catchtouchmove="true"
  >
    <slot />
  </view>
</template>

<script setup>
import { ref, watch, nextTick } from 'vue'

const props = defineProps({
  show: { type: Boolean, default: false },
  zIndex: { type: Number, default: 1000 },
  duration: { type: Number, default: 300 },
  lockScroll: { type: Boolean, default: true },
  customStyle: { type: String, default: '' },
})

const emit = defineEmits(['click', 'update:show'])

const visible = ref(false)

watch(() => props.show, (val) => {
  if (val) {
    nextTick(() => { visible.value = true })
  } else {
    visible.value = false
  }
}, { immediate: true })

function handleClick() {
  emit('click')
  emit('update:show', false)
}

function noop() {}
</script>

<style lang="scss" scoped>
.zq-overlay {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background-color: rgba(0, 0, 0, 0.5);
  opacity: 0;
  transition: opacity 0.3s;
  /* 确保遮罩层可以接收点击事件 */
  pointer-events: auto;
}

.zq-overlay--show {
  opacity: 1;
}
</style>
