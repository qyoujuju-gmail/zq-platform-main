<script setup lang="ts">
import '#/styles/zq-smart-table/index.css'
import { onMounted, ref, computed, watch, onBeforeUnmount } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { useWikiStore } from '#/store/wiki'
import { useTableStore } from '#/store/zq-smart-table'
import { useI18n } from '@vben/locales'
import { ThemeToggle, LanguageToggle, UserDropdown } from '@vben/layouts'
import { useUserStore } from '@vben/stores'
import { useAuthStore } from '#/store'
import { getFileUrl } from '#/composables/useFileUrl'
import { BookOpen, Plus, Search, FileText, Ellipsis, Pencil, Trash2, Settings, PanelLeft } from '@vben/icons'
import { ElDropdown, ElDropdownMenu, ElDropdownItem, ElMessageBox } from 'element-plus'
import CreateWikiDialog from '#/components/wiki/CreateWikiDialog.vue'
import EditWikiDialog from '#/components/wiki/EditWikiDialog.vue'
import WikiHomeSidebar from '#/components/wiki/WikiHomeSidebar.vue'
import SmartTableContent from '#/components/zq-smart-table/layout/SmartTableContent.vue'

const { t } = useI18n()
const router = useRouter()
const route = useRoute()
const wikiStore = useWikiStore()
const tableStore = useTableStore()
const userStore = useUserStore()
const authStore = useAuthStore()

const contentRef = ref<InstanceType<typeof SmartTableContent>>()
const showCreateDialog = ref(false)
const showEditDialog = ref(false)
const editingSpace = ref<typeof wikiStore.spaces[0] | null>(null)
const searchText = ref('')
const avatar = ref('')

const isDocView = computed(() => !!route.params.tableId)
const currentTableId = computed(() => route.params.tableId as string | undefined)
const sidebarOpen = ref(true)

const filteredSpaces = computed(() => {
  const q = searchText.value.trim().toLowerCase()
  if (!q) return wikiStore.spaces
  return wikiStore.spaces.filter((s) =>
    s.name.toLowerCase().includes(q) ||
    (s.description || '').toLowerCase().includes(q),
  )
})

async function loadAvatarUrl() {
  const avatarPath = userStore.userInfo?.avatar
  avatar.value = avatarPath ? await getFileUrl(avatarPath) : ''
}

watch(() => userStore.userInfo?.avatar, () => loadAvatarUrl(), { immediate: true })

onMounted(async () => {
  window.addEventListener('beforeunload', handleBeforeUnload)

  if (wikiStore.spaces.length === 0) {
    await wikiStore.loadSpaces()
  }

  // Load personal documents (wiki_space_id = null)
  if (tableStore.wikiSpaceId !== null || tableStore.tables.length === 0) {
    await tableStore.loadTableList(null)
  }

  if (currentTableId.value) {
    await tableStore.loadTableFull(currentTableId.value)
    contentRef.value?.syncDocumentContent()
  }
})

onBeforeUnmount(() => {
  window.removeEventListener('beforeunload', handleBeforeUnload)
  tableStore.flushDocumentSave()
})

function handleBeforeUnload() {
  tableStore.flushDocumentSave()
}

watch(currentTableId, async (tableId) => {
  if (tableId) {
    await tableStore.loadTableFull(tableId)
    contentRef.value?.syncDocumentContent()
  }
})

function handleSpaceCreated(spaceId: string) {
  router.push(`/wiki/${spaceId}`)
}

function openSpace(spaceId: string) {
  router.push(`/wiki/${spaceId}`)
}

const renamingId = ref<string | null>(null)
const renameValue = ref('')

function startRename(spaceId: string, name: string) {
  renamingId.value = spaceId
  renameValue.value = name
}

async function confirmRename(spaceId: string) {
  const name = renameValue.value.trim()
  if (name) {
    await wikiStore.updateSpace(spaceId, { name })
  }
  renamingId.value = null
}

function handleDelete(spaceId: string, name: string) {
  ElMessageBox.confirm(
    t('wiki.deleteSpaceConfirm', { name }),
    t('wiki.deleteSpace'),
    { confirmButtonText: t('common.confirm'), cancelButtonText: t('common.cancel'), type: 'warning' },
  ).then(() => wikiStore.deleteSpace(spaceId)).catch(() => {})
}

function handleEdit(spaceId: string) {
  const space = wikiStore.spaces.find((s) => s.id === spaceId)
  if (space) {
    editingSpace.value = space
    showEditDialog.value = true
  }
}

function handleCommand(cmd: string, spaceId: string, name: string) {
  if (cmd === 'edit') handleEdit(spaceId)
  else if (cmd === 'rename') startRename(spaceId, name)
  else if (cmd === 'delete') handleDelete(spaceId, name)
}

async function handleLogout() {
  await authStore.logout(false)
}

const spaceAvatarUrls = ref<Record<string, string>>({})
const spaceAvatarIds = ref<Record<string, string | null>>({})

watch(() => wikiStore.spaces, async (spaces) => {
  for (const s of spaces) {
    const prevId = spaceAvatarIds.value[s.id]
    const curId = s.avatar || null
    if (curId && curId !== prevId) {
      spaceAvatarIds.value = { ...spaceAvatarIds.value, [s.id]: curId }
      getFileUrl(curId).then((url) => {
        spaceAvatarUrls.value = { ...spaceAvatarUrls.value, [s.id]: url }
      })
    } else if (!curId && prevId) {
      spaceAvatarIds.value = { ...spaceAvatarIds.value, [s.id]: null }
      const urls = { ...spaceAvatarUrls.value }
      delete urls[s.id]
      spaceAvatarUrls.value = urls
    }
  }
}, { immediate: true, deep: true })

function getCategoryLabel(cat: string) {
  const map: Record<string, string> = {
    default: t('wiki.categoryDefault'),
    tech: t('wiki.categoryTech'),
    product: t('wiki.categoryProduct'),
    design: t('wiki.categoryDesign'),
    business: t('wiki.categoryBusiness'),
    other: t('wiki.categoryOther'),
  }
  return map[cat] || cat
}

function handleSelectSpace(spaceId: string) {
  openSpace(spaceId)
}

function handleSelectDoc(tableId: string) {
  tableStore.activeTableId = tableId
}

function handleShowSpaces() {
  // Already handled by router in sidebar
}
</script>

<template>
  <div class="wiki-layout" style="background: var(--zq-bg-primary); color: var(--zq-text-primary);">
    <!-- Sidebar -->
    <WikiHomeSidebar
      v-show="sidebarOpen"
      @select-space="handleSelectSpace"
      @select-doc="handleSelectDoc"
      @show-spaces="handleShowSpaces"
    />

    <!-- Main content area -->
    <div class="wiki-layout__main">
      <!-- Document view (SmartTableContent) -->
      <SmartTableContent
        v-if="isDocView"
        ref="contentRef"
        sub-page-route="/wiki/doc"
        :sidebar-open="sidebarOpen"
        @toggle-sidebar="sidebarOpen = !sidebarOpen"
      />

      <!-- Spaces grid view -->
      <template v-else>
        <!-- Header -->
        <header class="wiki-home__header">
          <div class="wiki-home__header-left">
            <BookOpen class="w-5 h-5" style="color: var(--zq-brand-color);" />
            <h1 class="wiki-home__title">{{ t('wiki.wikiSpaces') }}</h1>
          </div>
          <div class="wiki-home__header-right">
            <ThemeToggle class="mr-1 mt-[2px]" />
            <LanguageToggle class="mr-1" />
            <UserDropdown
              :avatar="avatar"
              :menus="[]"
              :text="userStore.userInfo?.realName"
              :description="userStore.userInfo?.email || userStore.userInfo?.username || ''"
              tag-text="Pro"
              @logout="handleLogout"
            />
          </div>
        </header>

        <!-- Toolbar -->
        <div class="wiki-home__toolbar">
          <div class="wiki-home__search">
            <Search class="wiki-home__search-icon" />
            <input
              v-model="searchText"
              class="wiki-home__search-input"
              :placeholder="t('wiki.searchPlaceholder')"
            />
          </div>
          <button class="wiki-home__create-btn" @click="showCreateDialog = true">
            <Plus class="w-4 h-4" />
            <span>{{ t('wiki.createSpace') }}</span>
          </button>
        </div>

        <!-- Content -->
        <div class="wiki-home__content">
          <!-- Loading -->
          <div v-if="wikiStore.loading" v-loading="true" class="wiki-home__loading" />

          <!-- Empty state -->
          <div v-else-if="filteredSpaces.length === 0 && !searchText" class="wiki-home__empty">
            <BookOpen class="w-12 h-12" style="color: var(--zq-text-placeholder);" />
            <p class="wiki-home__empty-title">{{ t('wiki.emptySpaces') }}</p>
            <p class="wiki-home__empty-hint">{{ t('wiki.emptySpacesHint') }}</p>
            <button class="wiki-home__create-btn mt-4" @click="showCreateDialog = true">
              <Plus class="w-4 h-4" />
              <span>{{ t('wiki.createSpace') }}</span>
            </button>
          </div>

          <!-- No results -->
          <div v-else-if="filteredSpaces.length === 0 && searchText" class="wiki-home__empty">
            <Search class="w-10 h-10" style="color: var(--zq-text-placeholder);" />
            <p class="wiki-home__empty-title">{{ t('wiki.noResults') }}</p>
          </div>

          <!-- Space cards -->
          <div v-else class="wiki-home__grid">
            <div
              v-for="space in filteredSpaces"
              :key="space.id"
              class="wiki-space-card"
              @click="openSpace(space.id)"
            >
              <div class="wiki-space-card__header">
                <img
                  v-if="spaceAvatarUrls[space.id]"
                  :src="spaceAvatarUrls[space.id]"
                  :alt="space.name"
                  class="wiki-space-card__avatar"
                />
                <div v-else class="wiki-space-card__icon">
                  <BookOpen class="w-5 h-5" />
                </div>
                <ElDropdown
                  trigger="click"
                  class="wiki-space-card__actions"
                  @command="(cmd: string) => handleCommand(cmd, space.id, space.name)"
                >
                  <button class="wiki-space-card__more" @click.stop>
                    <Ellipsis class="w-4 h-4" />
                  </button>
                  <template #dropdown>
                    <ElDropdownMenu>
                      <ElDropdownItem command="edit">
                        <Settings class="w-3.5 h-3.5 mr-2" />
                        {{ t('wiki.editSpace') }}
                      </ElDropdownItem>
                      <ElDropdownItem command="rename">
                        <Pencil class="w-3.5 h-3.5 mr-2" />
                        {{ t('wiki.rename') }}
                      </ElDropdownItem>
                      <ElDropdownItem command="delete" divided>
                        <span style="color: var(--zq-danger-color);" class="flex items-center">
                          <Trash2 class="w-3.5 h-3.5 mr-2" />
                          {{ t('wiki.deleteSpace') }}
                        </span>
                      </ElDropdownItem>
                    </ElDropdownMenu>
                  </template>
                </ElDropdown>
              </div>
              <div class="wiki-space-card__body">
                <input
                  v-if="renamingId === space.id"
                  v-model="renameValue"
                  class="wiki-space-card__rename-input"
                  @blur="confirmRename(space.id)"
                  @keyup.enter="confirmRename(space.id)"
                  @keyup.escape="renamingId = null"
                  @click.stop
                />
                <h3 v-else class="wiki-space-card__name">{{ space.name }}</h3>
                <p v-if="space.description" class="wiki-space-card__desc">{{ space.description }}</p>
              </div>
              <div class="wiki-space-card__footer">
                <span class="wiki-space-card__tag">{{ getCategoryLabel(space.category) }}</span>
                <span class="wiki-space-card__count">
                  <FileText class="w-3 h-3" />
                  {{ t('wiki.documentCount', { count: space.documentCount ?? 0 }) }}
                </span>
              </div>
            </div>
          </div>
        </div>
      </template>
    </div>

    <CreateWikiDialog v-model="showCreateDialog" @created="handleSpaceCreated" />
    <EditWikiDialog v-model="showEditDialog" :space="editingSpace" />
  </div>
</template>

<style scoped>
.wiki-layout {
  display: flex;
  height: 100vh;
  overflow: hidden;
}

.wiki-layout__main {
  flex: 1;
  min-width: 0;
  height: 100%;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.wiki-home__header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 12px 24px;
  border-bottom: 1px solid var(--zq-border-color-light);
  flex-shrink: 0;
}

.wiki-home__header-left {
  display: flex;
  align-items: center;
  gap: 10px;
}

.wiki-home__title {
  font-size: 16px;
  font-weight: 600;
  margin: 0;
}

.wiki-home__header-right {
  display: flex;
  align-items: center;
}

.wiki-home__toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 16px 24px;
  flex-shrink: 0;
}

.wiki-home__search {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 12px;
  border-radius: 8px;
  background: var(--zq-bg-secondary);
  border: 1px solid transparent;
  transition: all 0.15s;
  width: 320px;
}

.wiki-home__search:focus-within {
  border-color: var(--zq-brand-color);
  box-shadow: 0 0 0 2px color-mix(in srgb, var(--zq-brand-color) 15%, transparent);
}

.wiki-home__search-icon {
  width: 14px;
  height: 14px;
  color: var(--zq-text-placeholder);
  flex-shrink: 0;
}

.wiki-home__search-input {
  flex: 1;
  min-width: 0;
  border: none;
  outline: none;
  background: transparent;
  font-size: 13px;
  color: var(--zq-text-primary);
}

.wiki-home__search-input::placeholder {
  color: var(--zq-text-placeholder);
}

.wiki-home__create-btn {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 8px 16px;
  border-radius: 8px;
  border: none;
  background: var(--zq-brand-color);
  color: #fff;
  font-size: 13px;
  font-weight: 500;
  cursor: pointer;
  transition: background 0.15s;
  white-space: nowrap;
}

.wiki-home__create-btn:hover {
  background: var(--zq-brand-color-hover);
}

.wiki-home__content {
  flex: 1;
  overflow-y: auto;
  padding: 0 24px 24px;
}

.wiki-home__loading {
  height: 200px;
}

.wiki-home__empty {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 80px 0;
  gap: 8px;
}

.wiki-home__empty-title {
  font-size: 15px;
  font-weight: 500;
  color: var(--zq-text-secondary);
  margin: 8px 0 0;
}

.wiki-home__empty-hint {
  font-size: 13px;
  color: var(--zq-text-placeholder);
  margin: 0;
}

.wiki-home__grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
  gap: 16px;
}

/* Space Card */
.wiki-space-card {
  display: flex;
  flex-direction: column;
  border-radius: 12px;
  border: 1px solid var(--zq-border-color-light);
  background: var(--zq-bg-primary);
  cursor: pointer;
  transition: all 0.2s;
  overflow: hidden;
}

.wiki-space-card:hover {
  border-color: var(--zq-brand-color);
  box-shadow: var(--zq-shadow-lg);
  //transform: translateY(-2px);
}

.wiki-space-card__header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 16px 16px 0;
}

.wiki-space-card__avatar {
  width: 40px;
  height: 40px;
  border-radius: 10px;
  object-fit: cover;
  flex-shrink: 0;
}

.wiki-space-card__icon {
  width: 40px;
  height: 40px;
  border-radius: 10px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: var(--zq-brand-color-light);
  color: var(--zq-brand-color);
}

.wiki-space-card__more {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 28px;
  height: 28px;
  border-radius: 6px;
  border: none;
  background: transparent;
  color: var(--zq-text-placeholder);
  cursor: pointer;
  opacity: 0;
  transition: all 0.15s;
}

.wiki-space-card:hover .wiki-space-card__more {
  opacity: 1;
}

.wiki-space-card__more:hover {
  background: var(--zq-bg-cell-hover);
  color: var(--zq-text-secondary);
}

.wiki-space-card__body {
  padding: 12px 16px;
  flex: 1;
}

.wiki-space-card__name {
  font-size: 15px;
  font-weight: 600;
  margin: 0 0 4px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.wiki-space-card__rename-input {
  font-size: 15px;
  font-weight: 600;
  width: 100%;
  border: 1px solid var(--zq-brand-color);
  border-radius: 4px;
  padding: 2px 6px;
  outline: none;
  background: var(--zq-bg-primary);
  color: var(--zq-text-primary);
}

.wiki-space-card__desc {
  font-size: 12px;
  color: var(--zq-text-secondary);
  margin: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
}

.wiki-space-card__footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 10px 16px;
  border-top: 1px solid var(--zq-border-color-light);
}

.wiki-space-card__tag {
  font-size: 11px;
  padding: 2px 8px;
  border-radius: 4px;
  background: var(--zq-bg-secondary);
  color: var(--zq-text-secondary);
}

.wiki-space-card__count {
  display: flex;
  align-items: center;
  gap: 4px;
  font-size: 12px;
  color: var(--zq-text-placeholder);
}
</style>
