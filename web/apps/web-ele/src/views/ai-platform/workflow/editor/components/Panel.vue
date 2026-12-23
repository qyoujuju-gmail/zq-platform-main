<script setup lang="ts">
import { computed, defineAsyncComponent, ref } from 'vue';

import { X } from '@vben/icons';
import { $t } from '@vben/locales';

import { useVueFlow } from '@vue-flow/core';
import { ElButton, ElScrollbar } from 'element-plus';

const props = defineProps<{
  node: any;
}>();

const emit = defineEmits(['close', 'update:node']);

const { updateNodeData, updateNode } = useVueFlow();

// 全屏状态
const isFullscreen = ref(false);

const toggleFullscreen = () => {
  isFullscreen.value = !isFullscreen.value;
};

// 动态加载面板组件
const components: Record<string, any> = {
  start: defineAsyncComponent(() => import('../panels/StartPanel.vue')),
  llm: defineAsyncComponent(() => import('../panels/LLMPanel.vue')),
  end: defineAsyncComponent(() => import('../panels/EndPanel.vue')),
  http: defineAsyncComponent(() => import('../panels/HttpPanel.vue')),
  code: defineAsyncComponent(() => import('../panels/CodePanel.vue')),
  condition: defineAsyncComponent(() => import('../panels/ConditionPanel.vue')),
  template: defineAsyncComponent(() => import('../panels/TemplatePanel.vue')),
  parallel: defineAsyncComponent(() => import('../panels/ParallelPanel.vue')),
  merge: defineAsyncComponent(() => import('../panels/MergePanel.vue')),
  db_insert: defineAsyncComponent(() => import('../panels/DbInsertPanel.vue')),
  db_update: defineAsyncComponent(() => import('../panels/DbUpdatePanel.vue')),
  db_query: defineAsyncComponent(() => import('../panels/DbQueryPanel.vue')),
  db_delete: defineAsyncComponent(() => import('../panels/DbDeletePanel.vue')),
  db_sql: defineAsyncComponent(() => import('../panels/DbSqlPanel.vue')),
  // 对话流节点
  question: defineAsyncComponent(() => import('../panels/QuestionPanel.vue')),
  choice: defineAsyncComponent(() => import('../panels/ChoicePanel.vue')),
  message: defineAsyncComponent(() => import('../panels/MessagePanel.vue')),
  confirm: defineAsyncComponent(() => import('../panels/ConfirmPanel.vue')),
  // 意图识别节点
  intent: defineAsyncComponent(() => import('../panels/IntentPanel.vue')),
  // Snowflake Cortex 节点
  snowflake_cortex_llm: defineAsyncComponent(
    () => import('../panels/SnowflakeCortexLLMPanel.vue'),
  ),
  snowflake_cortex_analyst: defineAsyncComponent(
    () => import('../panels/SnowflakeCortexAnalystPanel.vue'),
  ),
  // 循环节点
  loop: defineAsyncComponent(() => import('../panels/LoopPanel.vue')),
  // 表单节点
  form_basic_info: defineAsyncComponent(
    () => import('../panels/FormBasicInfoPanel.vue'),
  ),
  form_database_design: defineAsyncComponent(
    () => import('../panels/FormDatabaseDesignPanel.vue'),
  ),
  form_database_create: defineAsyncComponent(
    () => import('../panels/FormDatabaseCreatePanel.vue'),
  ),
  form_ui_design: defineAsyncComponent(
    () => import('../panels/FormUIDesignPanel.vue'),
  ),
  form_list_design: defineAsyncComponent(
    () => import('../panels/FormListDesignPanel.vue'),
  ),
  form_create: defineAsyncComponent(
    () => import('../panels/FormCreatePanel.vue'),
  ),
  form_publish: defineAsyncComponent(
    () => import('../panels/FormPublishPanel.vue'),
  ),
  // 应用节点
  app_create: defineAsyncComponent(
    () => import('../panels/AppCreatePanel.vue'),
  ),
  app_design: defineAsyncComponent(
    () => import('../panels/AppDesignPanel.vue'),
  ),
  app_settings: defineAsyncComponent(
    () => import('../panels/AppSettingsPanel.vue'),
  ),
  app_update: defineAsyncComponent(
    () => import('../panels/AppUpdatePanel.vue'),
  ),
  // 仪表盘节点
  dashboard_basic_info: defineAsyncComponent(
    () => import('../panels/DashboardBasicInfoPanel.vue'),
  ),
  dashboard_design: defineAsyncComponent(
    () => import('../panels/DashboardDesignPanel.vue'),
  ),
  dashboard_create: defineAsyncComponent(
    () => import('../panels/DashboardCreatePanel.vue'),
  ),
  dashboard_publish: defineAsyncComponent(
    () => import('../panels/DashboardPublishPanel.vue'),
  ),
  // 系统总结节点
  system_summary: defineAsyncComponent(
    () => import('../panels/SystemSummaryPanel.vue'),
  ),
  // 子流程节点
  subflow: defineAsyncComponent(() => import('../panels/SubflowPanel.vue')),
  // 表单数据节点
  form_data_create: defineAsyncComponent(
    () => import('../panels/FormDataPanel.vue'),
  ),
  form_data_read: defineAsyncComponent(
    () => import('../panels/FormDataPanel.vue'),
  ),
  form_data_update: defineAsyncComponent(
    () => import('../panels/FormDataPanel.vue'),
  ),
  form_data_delete: defineAsyncComponent(
    () => import('../panels/FormDataPanel.vue'),
  ),
  form_data_list: defineAsyncComponent(
    () => import('../panels/FormDataPanel.vue'),
  ),
  form_schema_to_llm: defineAsyncComponent(
    () => import('../panels/FormDataPanel.vue'),
  ),
  // Text-to-SQL 节点
  text_to_sql: defineAsyncComponent(
    () => import('../panels/TextToSqlPanel.vue'),
  ),
  // 知识库节点
  knowledge_retrieval: defineAsyncComponent(
    () => import('../panels/KnowledgeRetrievalPanel.vue'),
  ),
  message_push: defineAsyncComponent(
    () => import('../panels/MessagePushPanel.vue'),
  ),
  excel_parse: defineAsyncComponent(
    () => import('../panels/ExcelParsePanel.vue'),
  ),
  word_generate: defineAsyncComponent(
    () => import('../panels/WordGeneratePanel.vue'),
  ),
};

const CurrentPanel = computed(() => {
  if (!props.node) return null;
  return components[props.node.type] || null;
});

const handleUpdate = (newData: any) => {
  if (!props.node?.id) {
    return;
  }
  const nextLabel =
    typeof newData?.label === 'string' ? newData.label.trim() : undefined;
  updateNodeData(props.node.id, newData);
  // 同步顶层 label，与右键重命名、新建节点行为一致
  if (nextLabel !== undefined) {
    updateNode(props.node.id, { label: nextLabel });
  }
};
</script>

<template>
  <aside
    class="bg-card z-20 flex h-full flex-col rounded-[8px] py-3 transition-all duration-300"
    :class="isFullscreen ? 'w-full' : 'w-96'"
  >
    <div class="flex items-center justify-between px-4 pb-4 pt-1">
      <div class="text-foreground font-medium">
        {{ node.data.label || node.label }}
        {{ $t('ai-platform.workflow.editor.panel.propertyConfig') }}
      </div>
      <div class="flex items-center gap-1">
        <!-- <ElButton
          link
          :icon="isFullscreen ? Minimize : Maximize"
          @click="toggleFullscreen"
        /> -->
        <ElButton link :icon="X" @click="$emit('close')" />
      </div>
    </div>

    <ElScrollbar class="flex-1">
      <div class="p-4">
        <component
          :is="CurrentPanel"
          v-if="CurrentPanel"
          :key="node.id"
          :data="node.data"
          :node-id="node.id"
          :node-type="node.type"
          @update="handleUpdate"
        />
        <div v-else class="text-muted-foreground py-10 text-center">
          {{ $t('ai-platform.workflow.editor.panel.noConfig') }}
        </div>
      </div>
    </ElScrollbar>
  </aside>
</template>
