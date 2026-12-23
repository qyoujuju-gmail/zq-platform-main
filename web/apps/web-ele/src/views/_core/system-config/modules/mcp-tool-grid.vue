<script lang="ts" setup>
import type { McpToolItem } from '#/api/ai-platform/ai-platform';

import { Edit, Layers, Search, Server } from '@vben/icons';

import { ElCheckbox, ElCheckboxGroup, ElTag, ElTooltip } from 'element-plus';

defineOptions({ name: 'McpToolGrid' });

defineProps<{
  tools: McpToolItem[];
  risk: 'design' | 'read' | 'schema' | 'write';
}>();

const selectedTools = defineModel<string[]>('selectedTools', { required: true });

function getRiskIcon(risk: string) {
  switch (risk) {
    case 'write': {
      return Edit;
    }
    case 'design': {
      return Layers;
    }
    case 'schema': {
      return Server;
    }
    default: {
      return Search;
    }
  }
}

function getRiskTagType(risk: string) {
  switch (risk) {
    case 'write': {
      return 'warning';
    }
    case 'design': {
      return 'success';
    }
    case 'schema': {
      return 'danger';
    }
    default: {
      return 'info';
    }
  }
}

function getRiskIconClass(risk: string) {
  switch (risk) {
    case 'write': {
      return 'warning';
    }
    case 'design': {
      return 'success';
    }
    case 'schema': {
      return 'danger';
    }
    default: {
      return 'info';
    }
  }
}
</script>

<template>
  <ElCheckboxGroup v-model="selectedTools" class="mcp-tool-grid">
    <ElCheckbox
      v-for="tool in tools"
      :key="tool.name"
      :value="tool.name"
      class="mcp-tool-card"
    >
      <div class="mcp-tool-card__body">
        <div
          class="mcp-tool-icon"
          :class="getRiskIconClass(tool.risk || risk)"
        >
          <component
            :is="getRiskIcon(tool.risk || risk)"
            class="h-4 w-4 text-white"
          />
        </div>
        <div class="mcp-tool-card__main">
          <div class="mcp-tool-card__title-row">
            <span class="mcp-tool-card__title">{{ tool.name }}</span>
            <ElTag
              size="small"
              :type="getRiskTagType(tool.risk || risk)"
              class="mcp-tool-card__tag"
            >
              {{ tool.risk || risk }}
            </ElTag>
          </div>
          <ElTooltip
            v-if="tool.description"
            :content="tool.description"
            placement="top"
            :show-after="300"
          >
            <div class="mcp-tool-card__desc">{{ tool.description }}</div>
          </ElTooltip>
        </div>
      </div>
    </ElCheckbox>
  </ElCheckboxGroup>
</template>

<style scoped>
.mcp-tool-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 12px;
  width: 100%;
  padding-top: 4px;
  border-top: 1px dashed var(--el-border-color-lighter);
}

.mcp-tool-card {
  position: relative;
  display: flex;
  align-items: center;
  width: 100%;
  height: auto;
  margin-right: 0;
  padding: 10px 12px;
  border: 1px solid var(--el-border-color-lighter);
  border-radius: 8px;
  transition: all 0.2s;
}

.mcp-tool-card:hover {
  border-color: var(--el-color-primary-light-5);
  box-shadow: 0 2px 8px rgb(0 0 0 / 6%);
}

.mcp-tool-card.is-checked {
  border-color: var(--el-color-primary-light-5);
  background: var(--el-color-primary-light-9);
}

.mcp-tool-card :deep(.el-checkbox__label) {
  flex: 1;
  min-width: 0;
  padding: 0;
  line-height: 1.4;
  white-space: normal;
}

.mcp-tool-card :deep(.el-checkbox__input) {
  flex-shrink: 0;
  order: 2;
  margin-left: 10px;
}

.mcp-tool-card__body {
  display: flex;
  gap: 10px;
  align-items: center;
  width: 100%;
  min-width: 0;
}

.mcp-tool-icon {
  display: flex;
  flex-shrink: 0;
  align-items: center;
  justify-content: center;
  width: 32px;
  height: 32px;
  border-radius: 8px;
}

.mcp-tool-icon.info {
  background: linear-gradient(
    135deg,
    var(--el-color-info-light-3),
    var(--el-color-info)
  );
}

.mcp-tool-icon.warning {
  background: linear-gradient(
    135deg,
    var(--el-color-warning-light-3),
    var(--el-color-warning)
  );
}

.mcp-tool-icon.success {
  background: linear-gradient(
    135deg,
    var(--el-color-success-light-3),
    var(--el-color-success)
  );
}

.mcp-tool-icon.danger {
  background: linear-gradient(
    135deg,
    var(--el-color-danger-light-3),
    var(--el-color-danger)
  );
}

.mcp-tool-card__main {
  flex: 1;
  min-width: 0;
}

.mcp-tool-card__title-row {
  display: flex;
  gap: 6px;
  align-items: center;
  min-width: 0;
}

.mcp-tool-card__title {
  overflow: hidden;
  font-size: 13px;
  font-weight: 500;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.mcp-tool-card__tag {
  flex-shrink: 0;
}

.mcp-tool-card__desc {
  margin-top: 2px;
  overflow: hidden;
  font-size: 12px;
  color: var(--el-text-color-secondary);
  text-overflow: ellipsis;
  white-space: nowrap;
  cursor: default;
}
</style>
