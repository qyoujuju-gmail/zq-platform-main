<template>
  <!-- icons.js 内置图标，直接用 zq-icon -->
  <zq-icon v-if="isBuiltin" :name="iconName" :size="size" :color="color" />
  <!-- 动态加载的 SVG（Iconify），用 image 渲染 -->
  <image v-else-if="svgDataUrl" :src="svgDataUrl" :style="imgStyle" mode="aspectFit" />
  <!-- fallback -->
  <zq-icon v-else :name="fallbackIcon" :size="size" :color="color" />
</template>

<script setup>
import { ref, computed, watch, onMounted } from 'vue'
import { ICON_MAP } from '../zq-icon/icons.js'

const props = defineProps({
  icon: { type: String, default: '' },
  size: { type: Number, default: 24 },
  color: { type: String, default: '#ffffff' },
  fallbackIcon: { type: String, default: 'git-branch' },
})

// 模块级 SVG 缓存，跨实例共享
const SVG_CACHE = {}

const svgDataUrl = ref('')

const iconName = computed(() => {
  if (!props.icon) return props.fallbackIcon
  return props.icon.replace(/^lucide:/, '')
})

const isBuiltin = computed(() => !!ICON_MAP[iconName.value])

const imgStyle = computed(() => `width:${props.size}px;height:${props.size}px;`)

function svgToDataUrl(svgStr, color) {
  const colored = svgStr.replace(/currentColor/g, color)
  return 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(colored)
}

async function fetchFromIconify(name) {
  const key = `lucide:${name}`
  if (SVG_CACHE[key]) return SVG_CACHE[key]
  try {
    const res = await uni.request({ url: `https://api.iconify.design/lucide/${name}.svg`, method: 'GET' })
    const data = String(res.data || '')
    if (res.statusCode === 200 && data.includes('<svg')) {
      SVG_CACHE[key] = data
      return data
    }
  } catch (e) { /* 静默失败 */ }
  return null
}

async function loadIcon() {
  svgDataUrl.value = ''
  if (!props.icon || isBuiltin.value) return
  const key = `lucide:${iconName.value}`
  const cached = SVG_CACHE[key]
  if (cached) { svgDataUrl.value = svgToDataUrl(cached, props.color); return }
  const svgStr = await fetchFromIconify(iconName.value)
  if (svgStr) svgDataUrl.value = svgToDataUrl(svgStr, props.color)
}

onMounted(loadIcon)
watch(() => props.icon, loadIcon)
watch(() => props.color, () => {
  const key = `lucide:${iconName.value}`
  if (SVG_CACHE[key]) svgDataUrl.value = svgToDataUrl(SVG_CACHE[key], props.color)
})
</script>
