<script setup lang="ts">
import '#/styles/zq-smart-table/index.css'
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useTableStore } from '#/store/zq-smart-table'
import { useI18n } from '@vben/locales'
import { PanelLeft } from '@vben/icons'
import ZqTableSidebar from '#/components/zq-smart-table/layout/ZqTableSidebar.vue'
import SmartTableContent from '#/components/zq-smart-table/layout/SmartTableContent.vue'

const tableStore = useTableStore()
const route = useRoute()
const router = useRouter()
const contentRef = ref<InstanceType<typeof SmartTableContent>>()
const sidebarOpen = ref(true)
const { t } = useI18n()

const isWikiMode = computed(() => route.path.startsWith('/wiki/'))
const spaceId = computed(() => (route.params.spaceId as string) || null)
const routePrefix = computed(() =>
  isWikiMode.value ? `/wiki/${spaceId.value}` : '/zq-smart-table',
)

function handleBeforeUnload() {
  tableStore.flushDocumentSave()
}

onMounted(async () => {
  window.addEventListener('beforeunload', handleBeforeUnload)
  const needReload =
    tableStore.tables.length === 0 ||
    tableStore.wikiSpaceId !== spaceId.value
  if (needReload) {
    await tableStore.loadTableList(spaceId.value)
  }
  handleRouteChange(route.params.tableId as string | undefined)
})

onBeforeUnmount(() => {
  window.removeEventListener('beforeunload', handleBeforeUnload)
  tableStore.flushDocumentSave()
})

watch(
  () => route.params.tableId as string | undefined,
  (tableId) => handleRouteChange(tableId),
)

watch(
  () => route.params.spaceId as string | undefined,
  async (newSpaceId) => {
    const normalized = newSpaceId ?? null
    if (normalized !== tableStore.wikiSpaceId) {
      await tableStore.loadTableList(normalized)
      const targetId = tableStore.tables[0]?.id
      if (targetId && !route.params.tableId) {
        router.replace(`${routePrefix.value}/${targetId}`)
      }
    }
  },
)

async function handleRouteChange(tableId: string | undefined) {
  if (tableStore.loading) return
  if (tableId) {
    await tableStore.loadTableFull(tableId)
    contentRef.value?.syncDocumentContent()
  } else if (tableStore.tables.length > 0) {
    const targetId = tableStore.activeTableId || tableStore.tables[0]?.id
    if (targetId) {
      router.replace(`${routePrefix.value}/${targetId}`)
    }
  }
}
</script>

<template>
  <div class="flex h-full overflow-hidden">
    <ZqTableSidebar v-show="sidebarOpen" />
    <button
      v-show="!sidebarOpen"
      class="sidebar-collapse-btn"
      :title="t('sidebar.toggle')"
      @click="sidebarOpen = true"
    >
      <PanelLeft class="w-4 h-4 is-flipped" />
    </button>
    <SmartTableContent
      ref="contentRef"
      :sub-page-route="routePrefix"
      :sidebar-open="sidebarOpen"
      @toggle-sidebar="sidebarOpen = !sidebarOpen"
    />
  </div>
</template>

<style scoped>
.sidebar-collapse-btn {
  position: absolute;
  left: 0;
  top: 50%;
  transform: translateY(-50%);
  z-index: 30;
  display: flex;
  align-items: center;
  justify-content: center;
  width: 24px;
  height: 48px;
  border-radius: 0 6px 6px 0;
  border: 1px solid var(--el-border-color-light);
  border-left: none;
  background: var(--zq-bg-primary);
  color: var(--zq-text-tertiary);
  cursor: pointer;
  transition: all 0.15s;
}

.sidebar-collapse-btn:hover {
  background: var(--el-fill-color-light);
  color: var(--zq-text-secondary);
}

.sidebar-collapse-btn .is-flipped {
  transform: rotate(180deg);
}
</style>
