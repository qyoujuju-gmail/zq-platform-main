<script lang="ts" setup>
/**
 * AI SQL 配置面板
 * 左侧面板：表选择、表关系、AI 模型配置
 */
import type { TableFieldInfo, TableRelation } from '#/api/core/data-source';
import type {
  DbConfigInfo,
  SelectedTableInfo,
  TableRelation as TableRelationType,
} from '#/views/ai-platform/workflow/editor/components/TableSelectModal.vue';

import { computed, onMounted, ref } from 'vue';

import { Database, Sparkles } from '@vben/icons';
import { $t } from '@vben/locales';

import {
  ElAlert,
  ElButton,
  ElOption,
  ElScrollbar,
  ElSelect,
  ElSwitch,
  ElTag,
} from 'element-plus';

import { getActiveModelsApi } from '#/api/ai-platform/ai-platform';
import TableSelectModal from '#/views/ai-platform/workflow/editor/components/TableSelectModal.vue';

interface Props {
  dbConnection?: string;
}

const props = defineProps<Props>();

const emit = defineEmits<{
  generate: [config: GenerateConfig];
  /** 选表后同步连接上下文到数据源表单 */
  'context-change': [
    context: { database?: string; dbName: string; schema?: string },
  ];
}>();

export interface GenerateConfig {
  userQuestion: string;
  dbConnection: string;
  database: string;
  schemaName: string;
  selectedTables: string[];
  tableFields: Record<string, TableFieldInfo[]>;
  tableRelations: TableRelation[];
  includeRelations: boolean;
  modelId: string;
}

// 表选择相关
const tableSelectVisible = ref(false);
const dbConfig = ref<DbConfigInfo | null>(null);
const selectedTables = ref<string[]>([]);
const tableFields = ref<Record<string, TableFieldInfo[]>>({});
const tableRelations = ref<TableRelation[]>([]);
const includeRelations = ref(true);

// 模型相关
const modelId = ref('');
const models = ref<any[]>([]);
const modelsLoading = ref(false);

// 已选表数量
const selectedTableCount = computed(() => selectedTables.value.length);

// 加载模型列表
const loadModels = async () => {
  modelsLoading.value = true;
  try {
    const res = await getActiveModelsApi();
    models.value = res.filter((m) => m.model_type === 'chat');
    if (models.value.length > 0 && !modelId.value) {
      const firstModel = models.value[0];
      if (firstModel) {
        modelId.value = firstModel.id;
      }
    }
  } catch (error) {
    console.error('加载模型失败:', error);
  } finally {
    modelsLoading.value = false;
  }
};

onMounted(() => {
  loadModels();
});

// 处理表选择
const handleTableSelect = (
  tables: SelectedTableInfo[],
  config: DbConfigInfo,
  relations: TableRelationType[],
) => {
  dbConfig.value = config;
  selectedTables.value = tables.map((t) => t.tableName);

  // 保存表字段信息
  const fields: Record<string, TableFieldInfo[]> = {};
  tables.forEach((t) => {
    fields[t.tableName] = t.fields.map((f) => ({
      name: f.name,
      type: f.type,
      comment: f.comment,
      isPrimaryKey: f.isPrimaryKey,
    }));
  });
  tableFields.value = fields;

  // 保存表关系
  tableRelations.value = relations.map((r) => ({
    id: r.id,
    sourceTable: r.sourceTable,
    sourceField: r.sourceField,
    targetTable: r.targetTable,
    targetField: r.targetField,
    relationType: r.relationType,
  }));

  emit('context-change', {
    dbName: config.dbName,
    database: config.database,
    schema: config.schema,
  });
};

// 移除已选表
const removeTable = (tableName: string) => {
  selectedTables.value = selectedTables.value.filter((t) => t !== tableName);
  delete tableFields.value[tableName];
  tableRelations.value = tableRelations.value.filter(
    (r) => r.sourceTable !== tableName && r.targetTable !== tableName,
  );
  if (selectedTables.value.length === 0) {
    dbConfig.value = null;
  }
};

// 清空所有选中的表
const clearAllTables = () => {
  selectedTables.value = [];
  tableFields.value = {};
  tableRelations.value = [];
  dbConfig.value = null;
};

// 获取当前配置
const getConfig = (): Omit<GenerateConfig, 'userQuestion'> => ({
  dbConnection: dbConfig.value?.dbName || props.dbConnection || 'default',
  database: dbConfig.value?.database || '',
  schemaName: dbConfig.value?.schema || '',
  selectedTables: selectedTables.value,
  tableFields: tableFields.value,
  tableRelations: tableRelations.value,
  includeRelations: includeRelations.value,
  modelId: modelId.value,
});

// 暴露方法给父组件
defineExpose({
  getConfig,
  selectedTableCount,
  modelId,
});
</script>

<template>
  <div class="flex h-full flex-col">
    <!-- 标题 -->
    <div class="border-border flex items-center gap-2 border-b px-4 py-3">
      <Sparkles class="text-primary h-5 w-5" />
      <span class="text-sm font-medium">{{ $t('data-source.aiConfig') }}</span>
    </div>

    <ElScrollbar class="flex-1">
      <div class="space-y-4 p-4">
        <!-- 选择数据表 -->
        <div>
          <div class="mb-2 text-sm font-medium">
            {{ $t('data-source.selectDataTable') }}
          </div>
          <div class="space-y-2">
            <!-- 选择按钮 -->
            <ElButton
              type="primary"
              plain
              class="w-full"
              @click="tableSelectVisible = true"
            >
              <Database class="mr-1 h-4 w-4" />
              {{
                selectedTableCount > 0
                  ? $t('data-source.modifySelection')
                  : $t('data-source.selectTable')
              }}
            </ElButton>

            <!-- 数据库配置信息 -->
            <div v-if="dbConfig" class="bg-muted rounded px-3 py-2">
              <div class="text-muted-foreground text-xs">
                <span class="font-medium">{{
                  dbConfig.database || dbConfig.dbName
                }}</span>
                <span v-if="dbConfig.schema">.{{ dbConfig.schema }}</span>
                <span class="text-muted-foreground ml-2">({{ dbConfig.dbType }})</span>
              </div>
            </div>

            <!-- 已选表列表 -->
            <div v-if="selectedTableCount > 0" class="space-y-1">
              <div class="flex items-center justify-between">
                <span class="text-muted-foreground text-xs">{{
                  $t('data-source.selectedTables', {
                    count: selectedTableCount,
                  })
                }}</span>
                <ElButton
                  link
                  size="small"
                  type="danger"
                  @click="clearAllTables"
                >
                  {{ $t('data-source.clear') }}
                </ElButton>
              </div>
              <div class="flex flex-wrap gap-1">
                <ElTag
                  v-for="tableName in selectedTables"
                  :key="tableName"
                  closable
                  size="small"
                  @close="removeTable(tableName)"
                >
                  {{ tableName }}
                </ElTag>
              </div>
            </div>
            <div v-else class="text-muted-foreground text-xs">
              {{ $t('data-source.pleaseSelectTableFirst') }}
            </div>

            <!-- 表关系信息 -->
            <div
              v-if="tableRelations.length > 0"
              class="bg-muted/50 rounded px-3 py-2"
            >
              <div class="text-muted-foreground text-xs">
                {{
                  $t('data-source.tableRelationsCount', {
                    count: tableRelations.length,
                  })
                }}
              </div>
            </div>
          </div>
        </div>

        <!-- 包含表关系开关 -->
        <div class="flex items-center justify-between">
          <span class="text-muted-foreground text-xs">{{
            $t('data-source.includeTableRelations')
          }}</span>
          <ElSwitch v-model="includeRelations" size="small" />
        </div>

        <!-- 选择模型 -->
        <div>
          <div class="mb-2 text-sm font-medium">
            {{ $t('data-source.aiModel') }}
          </div>
          <ElSelect
            v-model="modelId"
            :placeholder="$t('data-source.selectModel')"
            :loading="modelsLoading"
            class="w-full"
            size="default"
          >
            <ElOption
              v-for="model in models"
              :key="model.id"
              :label="model.model_name"
              :value="model.id"
            >
              <div class="flex items-center justify-between">
                <span>{{ model.model_name }}</span>
                <span class="text-muted-foreground text-xs">{{
                  model.provider_name
                }}</span>
              </div>
            </ElOption>
          </ElSelect>
        </div>

        <!-- 提示 -->
        <ElAlert type="info" :closable="false" show-icon>
          <template #title>
            <span class="text-xs">
              {{ $t('data-source.aiSqlAssistantTip') }}
            </span>
          </template>
        </ElAlert>
        <ElAlert type="warning" :closable="false" show-icon>
          <template #title>
            <span class="text-xs">{{ $t('data-source.sqlWritingTip') }}</span>
          </template>
        </ElAlert>
      </div>
    </ElScrollbar>

    <!-- 表选择对话框 -->
    <TableSelectModal
      v-model:visible="tableSelectVisible"
      :selected-tables="selectedTables"
      :db-config="dbConfig || undefined"
      :table-relations="tableRelations"
      @select="handleTableSelect"
    />
  </div>
</template>
