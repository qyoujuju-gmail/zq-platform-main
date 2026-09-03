<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { getFilesInfo } from '#/api/core/file'
import { getFileTypeIcon } from '#/assets/file-icons'
import { ElPopover, ElScrollbar } from 'element-plus'

const props = defineProps<{
  fileIds: string[]
}>()

interface FileInfo {
  id: string
  name: string
  file_ext?: string
}

// 模块级缓存：key 为 fileIds 排序后 join
const fileInfoCache = new Map<string, FileInfo[]>()

function cacheKey(ids: string[]): string {
  return [...ids].sort().join(',')
}

const files = ref<FileInfo[]>([])
const loading = ref(false)
const hasLoaded = ref(false)
const key = cacheKey(props.fileIds)

// 最多显示前 5 个图标
const MAX_VISIBLE = 5

const visibleFiles = computed(() => files.value.slice(0, MAX_VISIBLE))
const overflowCount = computed(() => Math.max(0, files.value.length - MAX_VISIBLE))

const hasFiles = computed(() => props.fileIds.length > 0)

const totalCount = computed(() => props.fileIds.length)

async function loadFiles() {
  if (hasLoaded.value || !props.fileIds.length) return
  loading.value = true
  try {
    const result = await getFilesInfo(props.fileIds)
    files.value = result.map((item: any) => ({
      id: item.id,
      name: item.name || '未知文件',
      file_ext: item.file_ext || item.name?.split('.').pop(),
    }))
    hasLoaded.value = true
  } catch {
    files.value = props.fileIds.map((id, i) => ({
      id,
      name: `文件 ${i + 1}`,
      file_ext: undefined,
    }))
    hasLoaded.value = true
  } finally {
    loading.value = false
  }
}

onMounted(() => {
  // 缓存命中：直接使用，零 API 请求
  const cached = fileInfoCache.get(key)
  if (cached) {
    files.value = cached
    hasLoaded.value = true
    return
  }
  // 未命中：立即加载，hover 时不再额外请求
  loadFiles().then(() => {
    // 缓存结果供后续复用（虚拟滚动销毁重建后直接命中）
    if (hasLoaded.value && files.value.length > 0) {
      fileInfoCache.set(key, files.value)
    }
  })
})

function handlePreview(file: FileInfo) {
  const query = new URLSearchParams({
    name: file.name || '',
    ext: file.file_ext || '',
  })
  window.open(`/file-preview/${file.id}?${query.toString()}`, '_blank')
}
</script>

<template>
  <ElPopover
    v-if="hasFiles"
    placement="bottom"
    :width="280"
    trigger="hover"
    popper-class="zq-attachment-popover-popper"
  >
    <template #reference>
      <span class="zq-attachment-trigger">
        <template v-if="!hasLoaded">
          <span class="zq-attachment-placeholder">{{ totalCount }}个文件</span>
        </template>
        <template v-else>
          <img
            v-for="f in visibleFiles"
            :key="f.id"
            :src="getFileTypeIcon(f.file_ext)"
            class="zq-attachment-icon"
          />
          <span v-if="overflowCount > 0" class="zq-attachment-overflow">+{{ overflowCount }}</span>
        </template>
      </span>
    </template>

    <!-- Popover 内容 -->
    <div class="zq-attachment-popover">
      <div class="zq-attachment-popover-header">
        <span>已选文件（{{ totalCount }}）</span>
      </div>
      <ElScrollbar max-height="240px">
        <div class="zq-attachment-popover-list">
          <div v-if="loading" class="zq-attachment-loading">加载中...</div>
          <div
            v-for="f in files"
            :key="f.id"
            class="zq-attachment-popover-item"
            @click="handlePreview(f)"
          >
            <img
              :src="getFileTypeIcon(f.file_ext)"
              class="zq-attachment-popover-icon"
            />
            <span class="zq-attachment-popover-name">{{ f.name }}</span>
          </div>
        </div>
      </ElScrollbar>
    </div>
  </ElPopover>
  <span v-else class="zq-attachment-empty"></span>
</template>

<style scoped>
.zq-attachment-trigger {
  display: inline-flex;
  align-items: center;
  gap: 2px;
  max-height: 32px;
  overflow: hidden;
  cursor: default;
}

.zq-attachment-placeholder {
  font-size: 12px;
  color: hsl(var(--foreground) / 0.45);
  white-space: nowrap;
  line-height: 22px;
}

.zq-attachment-icon {
  width: 18px;
  height: 18px;
  flex-shrink: 0;
  display: block;
}

.zq-attachment-overflow {
  font-size: 11px;
  color: hsl(var(--foreground) / 0.5);
  white-space: nowrap;
  line-height: 18px;
  margin-left: 1px;
}

.zq-attachment-empty {
  display: inline-block;
  min-height: 22px;
}

/* Popover 内容 */
.zq-attachment-popover {
  margin: -12px;
}

.zq-attachment-popover-header {
  padding: 8px 12px;
  font-size: 13px;
  font-weight: 600;
  color: hsl(var(--foreground));
  border-bottom: 1px solid hsl(var(--border));
}

.zq-attachment-popover-list {
  padding: 4px 8px;
}

.zq-attachment-popover-item {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 6px 8px;
  border-radius: 4px;
  transition: background-color 0.15s;
  cursor: pointer;
}

.zq-attachment-popover-item:hover {
  background-color: hsl(var(--primary) / 5%);
}

.zq-attachment-popover-icon {
  width: 18px;
  height: 18px;
  flex-shrink: 0;
}

.zq-attachment-popover-name {
  font-size: 13px;
  color: hsl(var(--foreground));
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.zq-attachment-loading {
  padding: 16px;
  text-align: center;
  font-size: 12px;
  color: hsl(var(--foreground) / 0.5);
}
</style>
