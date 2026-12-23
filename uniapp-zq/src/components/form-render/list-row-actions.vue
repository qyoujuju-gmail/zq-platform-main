<template>
  <view v-if="allActions.length" class="list-row-actions">
    <view
      v-for="action in visibleActions"
      :key="action.key"
      class="list-row-actions__icon-btn"
      @click.stop="runAction(action)"
    >
      <zq-icon :name="action.icon" :size="18" :color="action.color" />
    </view>

    <list-row-actions-menu
      v-if="hasOverflow"
      v-model:show="showMenu"
      :actions="menuPopoverActions"
      @select="handleMenuSelect"
    >
      <view class="list-row-actions__icon-btn">
        <zq-icon name="more-horizontal" :size="18" color="var(--color-text-secondary)" />
      </view>
    </list-row-actions-menu>
  </view>
</template>

<script setup>
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'

const { t } = useI18n()

const props = defineProps({
  customButtons: { type: Array, default: () => [] },
  subTableButtons: { type: Array, default: () => [] },
  showView: { type: Boolean, default: false },
  showEdit: { type: Boolean, default: false },
  showDelete: { type: Boolean, default: false },
  subTableLabel: { type: String, default: '' },
})

const emit = defineEmits(['custom', 'subTable', 'view', 'edit', 'delete'])

const showMenu = ref(false)

const MAX_VISIBLE = 3

const DEFAULT_ICONS = {
  generate_document: 'file-text',
  link: 'external-link',
  agent: 'message-square',
  page: 'layout-grid',
}

function resolveIcon(btn) {
  const raw = btn?.icon || ''
  const name = raw.replace(/^lucide:/, '').trim()
  if (name) return name
  return DEFAULT_ICONS[btn?.actionType] || 'circle-dot'
}

function resolveColor(btn) {
  const type = btn?.type || 'default'
  if (type === 'primary') return 'var(--color-primary)'
  if (type === 'danger') return 'var(--color-error)'
  return 'var(--color-text-secondary)'
}

const allActions = computed(() => {
  const list = []

  // 子表、内置操作优先外露；自定义按钮排在最后
  props.subTableButtons.forEach((btn) => {
    list.push({
      key: `subTable-${btn.id}`,
      kind: 'subTable',
      icon: 'clipboard-list',
      color: 'var(--color-primary)',
      label: btn.buttonText || props.subTableLabel || t('form.subTableData'),
      payload: btn,
    })
  })

  if (props.showView) {
    list.push({
      key: 'view',
      kind: 'view',
      icon: 'eye',
      color: 'var(--color-primary)',
      label: t('form.view'),
    })
  }
  if (props.showEdit) {
    list.push({
      key: 'edit',
      kind: 'edit',
      icon: 'pen-line',
      color: 'var(--color-primary)',
      label: t('common.edit'),
    })
  }
  if (props.showDelete) {
    list.push({
      key: 'delete',
      kind: 'delete',
      icon: 'trash-2',
      color: 'var(--color-error)',
      label: t('common.delete'),
    })
  }

  props.customButtons.forEach((btn) => {
    list.push({
      key: `custom-${btn.id}`,
      kind: 'custom',
      icon: resolveIcon(btn),
      color: resolveColor(btn),
      label: btn.name || t('form.action'),
      payload: btn,
    })
  })

  return list
})

const hasOverflow = computed(() => allActions.value.length > MAX_VISIBLE)

/** ≤3 全部外露；>3 时前 2 个外露 + 第 3 位为更多菜单 */
const visibleActions = computed(() => {
  if (!hasOverflow.value) return allActions.value
  return allActions.value.slice(0, MAX_VISIBLE - 1)
})

const overflowActions = computed(() => {
  if (!hasOverflow.value) return []
  return allActions.value.slice(MAX_VISIBLE - 1)
})

const menuPopoverActions = computed(() =>
  overflowActions.value.map((action) => ({
    key: action.key,
    name: action.label,
    icon: action.icon,
    color: action.kind === 'delete' ? 'var(--color-error)' : action.color,
    _action: action,
  })),
)

function runAction(action) {
  switch (action.kind) {
    case 'custom':
      emit('custom', action.payload)
      break
    case 'subTable':
      emit('subTable', action.payload)
      break
    case 'view':
      emit('view')
      break
    case 'edit':
      emit('edit')
      break
    case 'delete':
      emit('delete')
      break
    default:
      break
  }
}

function handleMenuSelect({ item }) {
  const action = item?._action
  if (action) runAction(action)
}
</script>

<style lang="scss" scoped>
.list-row-actions {
  display: flex;
  align-items: center;
  flex-shrink: 0;
  gap: 28rpx;
  max-width: 100%;
}

.list-row-actions__icon-btn {
  width: 48rpx;
  height: 48rpx;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: 50%;
  flex-shrink: 0;
}

.list-row-actions__icon-btn:active {
  background-color: var(--color-bg-page);
}
</style>
