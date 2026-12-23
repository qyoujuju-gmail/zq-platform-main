<template>
  <view 
    class="zq-dept-tag-wrapper" 
    :class="{ 'zq-dept-tag-wrapper--with-name': showName }" 
    @click="handleClick"
  >
    <view class="zq-dept-tag" :style="containerStyle">
      <zq-icon name="building-2" :size="iconSize" color="var(--color-primary)" />
    </view>
    <!-- 显示部门名称 -->
    <text v-if="showName" class="zq-dept-tag__name">{{ effectiveName }}</text>
  </view>
</template>

<script setup>
import { ref, computed, watch, onMounted } from 'vue'
import { getDeptDetailApi } from '@/api/dept'

const props = defineProps({
  deptId: { type: String, default: '' },
  dept: { type: Object, default: null },
  name: { type: String, default: '' },
  size: { type: [Number, String], default: 48 },
  iconSize: { type: [Number, String], default: 20 },
  autoLoad: { type: Boolean, default: false },
  clickable: { type: Boolean, default: true },
  showName: { type: Boolean, default: true },
})

const emit = defineEmits(['click', 'loaded'])

const deptDetail = ref(null)
const loading = ref(false)
const hasLoaded = ref(false)

const effectiveDeptId = computed(() => props.deptId || props.dept?.id)

const effectiveName = computed(() => {
  return props.name || props.dept?.name || deptDetail.value?.name || ''
})

const sizeValue = computed(() => {
  const s = props.size
  if (typeof s === 'number') return s
  if (typeof s === 'string') {
    const num = parseInt(s, 10)
    if (!isNaN(num)) return num
  }
  return 48
})

const containerStyle = computed(() => ({
  width: `${sizeValue.value}rpx`,
  height: `${sizeValue.value}rpx`,
}))

async function loadDeptDetail() {
  if (hasLoaded.value || !effectiveDeptId.value) return
  
  loading.value = true
  try {
    const res = await getDeptDetailApi(effectiveDeptId.value)
    if (res) {
      deptDetail.value = res
      hasLoaded.value = true
      emit('loaded', res)
    }
  } catch (error) {
    console.error('Failed to load dept detail:', error)
  } finally {
    loading.value = false
  }
}

function handleClick(e) {
  emit('click', e)
  
  if (props.clickable && effectiveDeptId.value) {
    uni.navigateTo({
      url: `/pages-other/dept/detail?id=${effectiveDeptId.value}`
    })
  }
}

watch(() => props.deptId, (newId, oldId) => {
  if (props.autoLoad && newId && newId !== oldId) {
    hasLoaded.value = false
    deptDetail.value = null
    loadDeptDetail()
  }
})

onMounted(() => {
  if (props.autoLoad && props.deptId && !props.dept) {
    loadDeptDetail()
  }
})
</script>

<style lang="scss" scoped>
.zq-dept-tag-wrapper {
  display: inline-flex;
  align-items: center;
  gap: 12rpx;

  &--with-name {
    cursor: pointer;
  }
}

.zq-dept-tag {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  overflow: hidden;
  flex-shrink: 0;
  border-radius: 12rpx;
  background-color: var(--color-primary-bg);
}

.zq-dept-tag__name {
  font-size: 28rpx;
  color: var(--color-text-primary);
  flex: 1;
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
</style>
