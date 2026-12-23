<script setup lang="ts">
import type { TableConfig, FormItemSchema } from './store/formDesignStore';
import type { AIFormTableConfig } from '#/api/online-dev/form-manager';

import { computed, ref, watch } from 'vue';

import { $t } from '@vben/locales';
import { ElMessage, ElMessageBox } from 'element-plus';
import { storeToRefs } from 'pinia';

import FormAIFormPanel from '#/components/form-ai-assistant/FormAIFormPanel.vue';

import AttributePanel from './components/AttributePanel.vue';
import DesignCanvas from './components/DesignCanvas.vue';
import MaterialPanel from './components/MaterialPanel.vue';
import { useFormDesignStore } from './store/formDesignStore';

const LEFT_PANEL_WIDTH = 288;
const RIGHT_PANEL_WIDTH = 336;

const props = defineProps<{
  dataSource?: TableConfig[];
  /** 当前表单编码，用于按钮「生成单据」动作绑定模板 */
  formCode?: string;
  /** 当前表单名称 */
  formName?: string;
  /** 表单物理库连接 code（与 FormMeta.db_config 一致） */
  formDbConfig?: string;
  /** 是否启用 AI 生成表单 */
  enableAiGenerate?: boolean;
}>();

const store = useFormDesignStore();
const { leftPanelCollapsed, rightPanelCollapsed, formConf } = storeToRefs(store);

const aiFormPanelVisible = ref(false);
const aiFormResetOnOpen = ref(true);

async function handleOpenAiPanel() {
  if (formConf.value.items.length > 0) {
    try {
      await ElMessageBox.confirm(
        $t('form-manager.ai.formChatOpenWithItemsMessage'),
        $t('form-manager.ai.formChatOpenWithItemsTitle'),
        {
          confirmButtonText: $t('form-manager.ai.formChatReset'),
          cancelButtonText: $t('form-manager.ai.formChatKeepExisting'),
          distinguishCancelAndClose: true,
          type: 'warning',
        },
      );
      aiFormResetOnOpen.value = true;
    } catch (action) {
      if (action === 'cancel') {
        aiFormResetOnOpen.value = false;
      } else {
        return;
      }
    }
  } else {
    aiFormResetOnOpen.value = true;
  }
  aiFormPanelVisible.value = true;
}

const aiTableConfigs = computed<AIFormTableConfig[]>(() => {
  const { mainTable, subTables } = store.dataSource;
  const configs: AIFormTableConfig[] = [];
  if (mainTable) {
    configs.push({
      id: mainTable.id,
      type: 'main',
      tableName: mainTable.tableName,
      alias: mainTable.alias,
      fields: mainTable.fields,
      meta: mainTable.meta,
    });
  }
  for (const sub of subTables || []) {
    configs.push({
      id: sub.id,
      type: 'sub',
      tableName: sub.tableName,
      alias: sub.alias,
      foreignKey: sub.foreignKey,
      relatedField: sub.relatedField,
      relationType: sub.relationType,
      fields: sub.fields,
      meta: sub.meta,
    });
  }
  return configs;
});

async function handleApplyFormAI(payload: {
  items: FormItemSchema[];
  layout: Record<string, any>;
}) {
  formConf.value.items = payload.items || [];
  const layout = payload.layout || {};
  if (layout.labelWidth) {
    formConf.value.labelWidth = layout.labelWidth;
  }
  if (layout.labelPosition) {
    formConf.value.labelPosition = layout.labelPosition;
  }
  if (layout.size) {
    formConf.value.size = layout.size;
  }
  store.setActive(null);
  ElMessage.success($t('form-manager.ai.applySuccess'));
}

// 监听数据源变化，更新 Store
watch(
  () => props.dataSource,
  (val) => {
    if (val) {
      store.setDataSource(val);
    }
  },
  { immediate: true, deep: true },
);
</script>

<template>
  <div
    class="form-design-container bg-background-deep flex h-full w-full overflow-hidden"
    :class="
      leftPanelCollapsed && rightPanelCollapsed ? 'gap-0' : 'gap-3'
    "
  >
    <!-- Left: Material Panel -->
    <div
      v-if="!aiFormPanelVisible"
      class="h-full flex-shrink-0 overflow-hidden transition-[width] duration-300 ease-in-out rounded-[8px]"
      :style="{
        width: leftPanelCollapsed ? '0px' : `${LEFT_PANEL_WIDTH}px`,
      }"
    >
      <div class="h-full" :style="{ width: `${LEFT_PANEL_WIDTH}px` }">
        <MaterialPanel />
      </div>
    </div>

    <!-- Center: Design Canvas -->
    <div class="relative h-full min-w-0 flex-1 overflow-hidden rounded-[8px]">
      <DesignCanvas
        v-show="!aiFormPanelVisible"
        :form-code="formCode"
        :form-name="formName"
        :enable-ai-generate="enableAiGenerate"
        @open-ai-panel="handleOpenAiPanel"
      />
    </div>

    <!-- Right: Attribute Panel -->
    <div
      v-if="!aiFormPanelVisible"
      class="h-full flex-shrink-0 overflow-hidden transition-[width] duration-300 ease-in-out rounded-[8px]"
      :style="{
        width: rightPanelCollapsed ? '0px' : `${RIGHT_PANEL_WIDTH}px`,
      }"
    >
      <div class="h-full" :style="{ width: `${RIGHT_PANEL_WIDTH}px` }">
        <AttributePanel
          :form-code="formCode"
          :form-name="formName"
          :form-db-config="formDbConfig"
        />
      </div>
    </div>

    <FormAIFormPanel
      v-if="enableAiGenerate"
      v-model="aiFormPanelVisible"
      :reset-on-open="aiFormResetOnOpen"
      :table-configs="aiTableConfigs"
      :form-name="formName"
      :form-code="formCode"
      :form-db-config="formDbConfig"
      @apply="handleApplyFormAI"
    />
  </div>
</template>

<style scoped>
.form-design-container {
  /* Ensure container takes full height relative to its parent */
  height: 100%;
}
</style>
