<template>
  <view class="row-menu">
    <view class="row-menu__trigger" @click.stop="toggle">
      <slot />
    </view>

    <template v-if="show">
      <view class="row-menu__mask" @click.stop="close" @touchmove.stop.prevent />
      <view class="row-menu__panel" :style="panelStyle">
        <view
          v-for="(item, index) in actions"
          :key="item.key || index"
          class="row-menu__item"
          hover-class="row-menu__item--active"
          @click.stop="handleSelect(item)"
        >
          <zq-icon
            v-if="item.icon"
            :name="item.icon"
            :size="16"
            :color="item.color || 'var(--color-text-secondary)'"
          />
          <text
            class="row-menu__item-text"
            :style="{ color: item.color || 'var(--color-text-primary)' }"
          >
            {{ item.name }}
          </text>
        </view>
      </view>
    </template>
  </view>
</template>

<script setup>
import { ref, watch, nextTick, getCurrentInstance } from 'vue'

const props = defineProps({
  show: { type: Boolean, default: false },
  /** { key?, name, icon?, color?, _action? } */
  actions: { type: Array, default: () => [] },
})

const emit = defineEmits(['update:show', 'select'])

const instance = getCurrentInstance()
const panelStyle = ref({})

watch(
  () => props.show,
  (val) => {
    if (val) {
      nextTick(() => updatePosition())
    }
  },
)

function toggle() {
  emit('update:show', !props.show)
}

function close() {
  emit('update:show', false)
}

function handleSelect(item) {
  emit('select', { item })
  close()
}

function updatePosition() {
  const query = uni.createSelectorQuery().in(instance)
  query
    .select('.row-menu__trigger')
    .boundingClientRect((rect) => {
      if (!rect) return

      const sys = uni.getSystemInfoSync()
      const windowWidth = sys.windowWidth || 375
      const windowHeight = sys.windowHeight || 667
      const safeTop = (sys.safeAreaInsets && sys.safeAreaInsets.top) || sys.statusBarHeight || 0

      const panelWidth = 280
      const itemHeight = 44
      const panelHeight = Math.min(
        props.actions.length * itemHeight + 16,
        windowHeight * 0.5,
      )
      const gap = 8

      let top = rect.top - panelHeight - gap
      let left = rect.right - panelWidth

      if (top < safeTop + 8) {
        top = rect.bottom + gap
      }
      if (left < 12) left = 12
      if (left + panelWidth > windowWidth - 12) {
        left = windowWidth - panelWidth - 12
      }
      if (top + panelHeight > windowHeight - 12) {
        top = Math.max(safeTop + 8, windowHeight - panelHeight - 12)
      }

      panelStyle.value = {
        top: `${top}px`,
        left: `${left}px`,
        width: `${panelWidth}px`,
        maxHeight: `${panelHeight}px`,
      }
    })
    .exec()
}
</script>

<style lang="scss" scoped>
.row-menu {
  display: inline-flex;
  flex-shrink: 0;
}

.row-menu__trigger {
  display: flex;
  flex-shrink: 0;
}

.row-menu__mask {
  position: fixed;
  left: 0;
  top: 0;
  right: 0;
  bottom: 0;
  z-index: 1000;
  background-color: transparent;
}

.row-menu__panel {
  position: fixed;
  z-index: 1001;
  background-color: var(--color-bg-card);
  border-radius: 12rpx;
  box-shadow: 0 8rpx 32rpx rgba(0, 0, 0, 0.12);
  border: 1rpx solid var(--color-divider);
  padding: 8rpx 0;
  overflow-y: auto;
}

.row-menu__item {
  display: flex;
  align-items: center;
  gap: 16rpx;
  padding: 20rpx 28rpx;
  min-height: 44px;
  box-sizing: border-box;
}

.row-menu__item--active {
  background-color: var(--color-bg-page);
}

.row-menu__item-text {
  flex: 1;
  font-size: 28rpx;
  line-height: 1.3;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
</style>
