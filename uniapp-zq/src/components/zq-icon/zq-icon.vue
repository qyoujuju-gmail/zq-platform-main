<template>
  <view
    class="zq-icon"
    :style="{
      width: sizeRpx,
      height: sizeRpx,
    }"
    @click="$emit('click', $event)"
  >
    <image
      v-if="iconSrc"
      class="zq-icon__image"
      :src="iconSrc"
      :style="{
        width: sizeRpx,
        height: sizeRpx,
      }"
      mode="aspectFit"
    />
    <text
      v-else
      class="zq-icon__text"
      :style="{
        fontSize: sizeRpx,
        color: color || 'var(--color-text-secondary)',
        lineHeight: sizeRpx,
      }"
    >{{ unicodeChar }}</text>
  </view>
</template>

<script setup>
import { computed } from 'vue'
import { ICON_MAP } from './icons'
import { useAppStore } from '../../stores/app'
import { resolveCssVar, getThemeColors } from '../../styles/theme-colors'

const props = defineProps({
  name: {
    type: String,
    required: true,
  },
  size: {
    type: [Number, String],
    default: 24,
  },
  color: {
    type: String,
    default: '',
  },
})

defineEmits(['click'])

const appStore = useAppStore()
const isDark = computed(() => appStore.activeTheme === 'dark')

// 解析颜色值（支持 CSS 变量自动转换）
function resolveColor(color) {
  if (!color) {
    // 默认使用文本色
    const theme = getThemeColors(isDark.value)
    return theme.textRegular
  }
  // 如果是 CSS 变量，转换为实际颜色
  if (color.startsWith('var(')) {
    return resolveCssVar(color, isDark.value)
  }
  return color
}

const sizeRpx = computed(() => {
  const val = typeof props.size === 'string' ? parseInt(props.size) : props.size
  return `${val * 2}rpx`
})

const iconData = computed(() => ICON_MAP[props.name] || null)

const iconSrc = computed(() => {
  if (!iconData.value) return ''
  if (iconData.value.type === 'svg') {
    const svg = iconData.value.svg
    // 解析颜色（支持 CSS 变量转换）
    const fillColor = resolveColor(props.color)
    const svgWithColor = svg.replace(/currentColor/g, fillColor)
    // 编码为 data URI
    return `data:image/svg+xml,${encodeURIComponent(svgWithColor)}`
  }
  return ''
})

const unicodeChar = computed(() => {
  if (iconData.value && iconData.value.type === 'char') {
    return iconData.value.char
  }
  return ''
})
</script>

<style scoped>
.zq-icon {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  vertical-align: middle;
  line-height: 1;
}

/* 修复微信小程序中 image 的垂直对齐问题 */
.zq-icon__image {
  display: block;
  margin: 0;
  padding: 0;
}

.zq-icon__text {
  text-align: center;
  display: block;
}
</style>
