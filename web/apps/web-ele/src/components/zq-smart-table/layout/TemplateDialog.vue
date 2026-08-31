<script setup lang="ts">
import { ref, computed, type Component } from 'vue'
import { $t } from '@vben/locales';
import ZqDialog from '#/components/zq-dialog/zq-dialog.vue'
import {
  TEMPLATE_CATEGORIES,
  getTableTemplates,
  type TableTemplate,
} from '../templates/table-templates'
import {
  ClipboardList,
  BarChart2,
  Coins,
  Users,
  Rocket,
  NotebookPen,
  FilePlus,
  CalendarDays,
  Pin,
  Flag,
  HeartHandshake,
  TrendingUp,
  Briefcase,
  IdCard,
  Lightbulb,
  Bug,
  CalendarCheck,
  Target,
  ScrollText,
  Monitor,
} from '@vben/icons'

const ICON_MAP: Record<string, Component> = {
  ClipboardList,
  BarChart2,
  Coins,
  Users,
  Rocket,
  NotebookPen,
  FilePlus,
  CalendarDays,
  Pin,
  Flag,
  HeartHandshake,
  TrendingUp,
  Briefcase,
  IdCard,
  Lightbulb,
  Bug,
  CalendarCheck,
  Target,
  ScrollText,
  Monitor,
}

const props = defineProps<{
  modelValue: boolean
}>()

const emit = defineEmits<{
  (e: 'update:modelValue', value: boolean): void
  (e: 'select', template: TableTemplate): void
}>()

const visible = computed({
  get: () => props.modelValue,
  set: (v) => emit('update:modelValue', v),
})

const activeCategory = ref('all')
const hoveredTemplate = ref<string | null>(null)

const filteredTemplates = computed(() => {
  if (activeCategory.value === 'all') return getTableTemplates()
  return getTableTemplates().filter((t) => t.category === activeCategory.value)
})

function handleSelect(template: TableTemplate) {
  emit('select', template)
  visible.value = false
}
</script>

<template>
  <ZqDialog
    v-model="visible"
    :title="$t('sidebar.newTableTitle')"
    width="720px"
    :show-footer="false"
    :show-fullscreen-button="false"
    :close-on-click-modal="true"
    destroy-on-close
  >
    <div class="template-picker">
      <!-- 左侧分类 -->
      <div class="template-categories">
        <div
          v-for="cat in TEMPLATE_CATEGORIES"
          :key="cat.id"
          class="category-item"
          :class="{ active: activeCategory === cat.id }"
          @click="activeCategory = cat.id"
        >
          <component :is="ICON_MAP[cat.icon]" class="category-icon" />
          <span class="category-label">{{ cat.label }}</span>
        </div>
      </div>

      <!-- 右侧模板列表 -->
      <div class="template-grid-wrapper">
        <div class="template-grid">
          <div
            v-for="tpl in filteredTemplates"
            :key="tpl.id"
            class="template-card"
            :class="{ hovered: hoveredTemplate === tpl.id }"
            @mouseenter="hoveredTemplate = tpl.id"
            @mouseleave="hoveredTemplate = null"
            @click="handleSelect(tpl)"
          >
            <div class="card-icon">
              <component :is="ICON_MAP[tpl.icon]" class="card-icon-svg" />
            </div>
            <div class="card-info">
              <div class="card-name">{{ tpl.name }}</div>
              <div class="card-desc">{{ tpl.description }}</div>
            </div>
          </div>
        </div>
      </div>
    </div>
  </ZqDialog>
</template>

<style scoped>
.template-picker {
  display: flex;
  height: 420px;
  margin: -8px -4px;
  overflow: hidden;
}

.template-categories {
  width: 160px;
  flex-shrink: 0;
  padding: 8px;
  border-right: 1px solid var(--el-border-color-lighter);
  overflow-y: auto;
}

.category-item {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 12px;
  border-radius: 6px;
  cursor: pointer;
  font-size: 13px;
  color: var(--el-text-color-regular);
  transition: all 0.2s;
  margin-bottom: 2px;
}

.category-item:hover {
  background: var(--el-fill-color-light);
}

.category-item.active {
  background: var(--el-color-primary-light-9);
  color: var(--el-color-primary);
  font-weight: 500;
}

.category-icon {
  width: 16px;
  height: 16px;
  flex-shrink: 0;
}

.category-label {
  line-height: 1.2;
}

.template-grid-wrapper {
  flex: 1;
  overflow-y: auto;
  padding: 8px 12px;
}

.template-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 10px;
}

.template-card {
  display: flex;
  align-items: flex-start;
  gap: 12px;
  padding: 14px;
  border-radius: 8px;
  border: 1px solid var(--el-border-color-lighter);
  cursor: pointer;
  transition: all 0.2s;
  background: var(--el-bg-color);
}

.template-card:hover,
.template-card.hovered {
  border-color: var(--el-color-primary);
  box-shadow: 0 2px 8px rgb(0 0 0 / 6%);
}

.card-icon {
  width: 40px;
  height: 40px;
  border-radius: 8px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: var(--el-color-primary-light-9);
  flex-shrink: 0;
}

.card-icon-svg {
  width: 20px;
  height: 20px;
  color: var(--el-color-primary);
}

.card-info {
  flex: 1;
  min-width: 0;
}

.card-name {
  font-size: 14px;
  font-weight: 500;
  color: var(--el-text-color-primary);
  line-height: 1.4;
  margin-bottom: 4px;
}

.card-desc {
  font-size: 12px;
  color: var(--el-text-color-secondary);
  line-height: 1.4;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
</style>
