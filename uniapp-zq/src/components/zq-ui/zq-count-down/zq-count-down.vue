<template>
  <view class="zq-count-down">
    <slot :time="timeData">
      <text class="zq-count-down__text">{{ formattedTime }}</text>
    </slot>
  </view>
</template>

<script setup>
import { ref, computed, watch, onMounted, onUnmounted } from 'vue'

const props = defineProps({
  time: { type: Number, default: 0 },
  format: { type: String, default: 'HH:mm:ss' },
  autoStart: { type: Boolean, default: true },
  millisecond: { type: Boolean, default: false },
})

const emit = defineEmits(['change', 'finish'])

const remain = ref(props.time)
let timer = null

const timeData = computed(() => {
  const t = remain.value
  const days = Math.floor(t / 86400000)
  const hours = Math.floor((t % 86400000) / 3600000)
  const minutes = Math.floor((t % 3600000) / 60000)
  const seconds = Math.floor((t % 60000) / 1000)
  const milliseconds = t % 1000
  return { days, hours, minutes, seconds, milliseconds, total: t }
})

const formattedTime = computed(() => {
  const { days, hours, minutes, seconds, milliseconds } = timeData.value
  let result = props.format
  result = result.replace('DD', String(days).padStart(2, '0'))
  result = result.replace('HH', String(hours).padStart(2, '0'))
  result = result.replace('mm', String(minutes).padStart(2, '0'))
  result = result.replace('ss', String(seconds).padStart(2, '0'))
  result = result.replace('SSS', String(milliseconds).padStart(3, '0'))
  return result
})

function tick() {
  const interval = props.millisecond ? 30 : 1000
  timer = setInterval(() => {
    remain.value -= interval
    if (remain.value <= 0) {
      remain.value = 0
      stop()
      emit('finish')
    }
    emit('change', timeData.value)
  }, interval)
}

function start() {
  if (timer) return
  tick()
}

function stop() {
  if (timer) {
    clearInterval(timer)
    timer = null
  }
}

function reset() {
  stop()
  remain.value = props.time
  if (props.autoStart) start()
}

watch(() => props.time, () => {
  reset()
})

onMounted(() => {
  if (props.autoStart) start()
})

onUnmounted(() => {
  stop()
})

defineExpose({ start, stop, reset })
</script>

<style lang="scss" scoped>
.zq-count-down {
  display: inline-flex;
  align-items: center;
}

.zq-count-down__text {
  font-size: 28rpx;
  color: var(--color-text-primary);
  font-variant-numeric: tabular-nums;
}
</style>
