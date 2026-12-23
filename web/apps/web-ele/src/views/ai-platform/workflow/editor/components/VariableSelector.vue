<script setup lang="ts">
import { computed, ref } from 'vue';

import {
  AppWindow,
  BookOpen,
  Bot,
  ChevronDown,
  ChevronRight,
  CircleHelp,
  ClipboardCheck,
  Code,
  Combine,
  Database,
  FileText,
  Globe,
  HelpCircle,
  LayoutDashboard,
  LayoutTemplate,
  ListChecks,
  MessageSquareText,
  Play,
  Search,
  Snowflake,
  Square,
} from '@vben/icons';
import { $t } from '@vben/locales';

import { ElInput, ElScrollbar, ElTooltip } from 'element-plus';

import { useWorkflowUpstreamVariables } from '../composables/useWorkflowUpstreamVariables';

const props = defineProps<{
  currentNodeId: string;
}>();

const emit = defineEmits(['select']);

const { availableNodes } = useWorkflowUpstreamVariables(
  () => props.currentNodeId,
);

const searchQuery = ref('');
const collapsedNodes = ref<Set<string>>(new Set());

// 定义不同节点的图标
const icons: any = {
  start: Play,
  llm: Bot,
  http: Globe,
  code: Code,
  template: LayoutTemplate,
  end: Square,
  db_query: Database,
  db_insert: Database,
  db_update: Database,
  db_delete: Database,
  db_sql: Database,
  // 对话流节点
  question: HelpCircle,
  choice: ListChecks,
  message: MessageSquareText,
  confirm: CircleHelp,
  // Snowflake Cortex 节点
  snowflake_cortex_llm: Snowflake,
  snowflake_cortex_analyst: Snowflake,
  // 循环节点
  loop: Play,
  // 合并节点
  merge: Combine,
  // 表单节点
  form_basic_info: FileText,
  form_database_design: Database,
  form_database_create: Database,
  // 应用节点
  app_create: AppWindow,
  app_design: LayoutDashboard,
  app_settings: LayoutDashboard,
  app_update: LayoutDashboard,
  // 仪表盘节点
  dashboard_basic_info: LayoutDashboard,
  dashboard_design: LayoutDashboard,
  dashboard_create: LayoutDashboard,
  dashboard_publish: LayoutDashboard,
  // 系统总结节点
  system_summary: ClipboardCheck,
  // 子流程节点
  subflow: Play,
  // 知识库检索节点
  knowledge_retrieval: BookOpen,
};


const filteredNodes = computed(() => {
  if (!searchQuery.value) return availableNodes.value;
  const query = searchQuery.value.toLowerCase();
  return availableNodes.value.filter((node) => {
    const matchNode = node.label.toLowerCase().includes(query);
    const matchVar = node.variables.some(
      (v: any) =>
        v.key.toLowerCase().includes(query) ||
        v.label.toLowerCase().includes(query),
    );
    return matchNode || matchVar;
  });
});

const toggleNodeCollapse = (nodeId: string) => {
  if (collapsedNodes.value.has(nodeId)) {
    collapsedNodes.value.delete(nodeId);
  } else {
    collapsedNodes.value.add(nodeId);
  }
};

const isNodeCollapsed = (nodeId: string) => {
  return collapsedNodes.value.has(nodeId);
};

const handleSelect = (nodeId: string, variable: string) => {
  emit('select', `{{${nodeId}.${variable}}}`);
};
</script>

<template>
  <div class="flex h-[390px] w-full flex-col rounded-lg">
    <div class="border-border bg-muted shrink-0 border-b p-2">
      <ElInput
        v-model="searchQuery"
        size="small"
        :placeholder="
          $t('ai-platform.workflow.editor.variableSelector.searchPlaceholder')
        "
        :prefix-icon="Search"
      />
    </div>
    <ElScrollbar class="flex-1">
      <div
        v-if="filteredNodes.length === 0"
        class="text-muted-foreground p-4 text-center text-xs"
      >
        {{ $t('ai-platform.workflow.editor.variableSelector.noVariables') }}
      </div>
      <div v-else class="p-2">
        <div v-for="node in filteredNodes" :key="node.id" class="mb-1">
          <div
            class="bg-muted/50 text-foreground hover:bg-muted flex cursor-pointer items-center gap-2 rounded px-2 py-1 text-xs font-medium transition-colors"
            @click="toggleNodeCollapse(node.id)"
          >
            <component
              :is="isNodeCollapsed(node.id) ? ChevronRight : ChevronDown"
              class="text-muted-foreground size-3 shrink-0"
            />
            <component
              :is="icons[node.type]"
              class="text-muted-foreground size-3 shrink-0"
            />
            <span class="flex-1 truncate">{{ node.label }}</span>
            <span class="text-muted-foreground text-[10px]">{{
              node.variables.length
            }}</span>
          </div>
          <div v-if="!isNodeCollapsed(node.id)" class="mt-1 space-y-0.5">
            <ElTooltip
              v-for="v in node.variables"
              :key="v.key"
              :content="v.label"
              placement="left"
              :show-after="500"
            >
              <div
                class="hover:bg-accent hover:text-primary flex cursor-pointer flex-col rounded px-2 py-1.5 text-xs transition-colors"
                :class="{
                  'bg-primary/5 text-primary': v.isSystem,
                  'bg-green-500/5 text-green-600 dark:text-green-400':
                    v.isField,
                  'bg-blue-500/5 text-blue-600 dark:text-blue-400':
                    v.isStructured,
                  'text-muted-foreground':
                    !v.isSystem && !v.isField && !v.isStructured,
                }"
                @click="handleSelect(node.id, v.key)"
              >
                <div class="flex items-center gap-1">
                  <span class="font-mono text-[10px]">{{ v.key }}</span>
                  <span
                    v-if="v.isSystem"
                    class="bg-primary/20 text-primary rounded px-1 text-[9px]"
                    >{{
                      $t('ai-platform.workflow.editor.variableSelector.system')
                    }}</span
                  >
                  <span
                    v-if="v.isField"
                    class="rounded bg-green-500/20 px-1 text-[9px] text-green-600 dark:text-green-400"
                    >{{
                      $t('ai-platform.workflow.editor.variableSelector.field')
                    }}</span
                  >
                  <span
                    v-if="v.isStructured"
                    class="rounded bg-blue-500/20 px-1 text-[9px] text-blue-600 dark:text-blue-400"
                    >{{
                      $t(
                        'ai-platform.workflow.editor.variableSelector.structured',
                      )
                    }}</span
                  >
                </div>
                <span
                  class="text-muted-foreground mt-0.5 truncate text-[10px]"
                  >{{ v.label }}</span>
              </div>
            </ElTooltip>
          </div>
        </div>
      </div>
    </ElScrollbar>
  </div>
</template>
