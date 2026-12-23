<script setup lang="ts">
import type { SqlAiConfig } from '#/api/core/data-source';

import { computed, ref, watch } from 'vue';

import { Maximize2 } from '@vben/icons';
import { $t } from '@vben/locales';

import {
  ElAlert,
  ElButton,
  ElForm,
  ElFormItem,
  ElInput,
  ElRadioButton,
  ElRadioGroup,
} from 'element-plus';

import DbConfigSummary from '../components/DbConfigSummary.vue';
import DbSqlEditorDialog from '../components/DbSqlEditorDialog.vue';

interface SqlParam {
  name: string;
  type: string;
  value: string;
}

const props = defineProps<{ data: any; nodeId: string; nodeType?: string }>();
const emit = defineEmits(['update']);

const sourceDbConfig = props.data?.db_config || {};
const initialDbConfig = {
  database: sourceDbConfig.database,
  schema: sourceDbConfig.schema,
  dbName: sourceDbConfig.dbName || 'default',
  dbType: sourceDbConfig.dbType || 'postgresql',
};

function normalizeParam(raw: Partial<SqlParam> & { default?: string }): SqlParam {
  return {
    name: raw.name ?? '',
    type: raw.type ?? 'string',
    value: raw.value ?? raw.default ?? '',
  };
}

const form = ref({
  label: $t('ai-platform.workflow.panels.dbSql.label'),
  sql_type: 'query',
  sql: '',
  params: [] as SqlParam[],
  output_variable: 'sql_result',
  sql_ai_config: {} as SqlAiConfig,
  ...props.data,
  db_config: initialDbConfig,
});

form.value.params = (form.value.params || []).map(normalizeParam);
if (!form.value.db_config) {
  form.value.db_config = initialDbConfig;
}
if (!form.value.sql_ai_config || typeof form.value.sql_ai_config !== 'object') {
  form.value.sql_ai_config = {};
}

watch(
  form,
  (val) => {
    emit('update', val);
  },
  { deep: true },
);

const sqlEditorVisible = ref(false);

const sqlPreview = computed(() => {
  const sql = form.value.sql?.trim();
  if (!sql) return '';
  const lines = sql.split('\n');
  if (lines.length <= 4) return sql;
  return `${lines.slice(0, 4).join('\n')}\n...`;
});

const hasSql = computed(() => !!form.value.sql?.trim());

const paramCount = computed(
  () => form.value.params?.filter((item) => item.name?.trim()).length ?? 0,
);

const hasDbTarget = computed(
  () => !!(form.value.db_config?.database || form.value.db_config?.schema),
);

function handleEditorUpdate(patch: {
  sql?: string;
  db_config?: typeof form.value.db_config;
  params?: SqlParam[];
  sql_ai_config?: SqlAiConfig;
}) {
  if (patch.sql !== undefined) {
    form.value.sql = patch.sql;
  }
  if (patch.db_config) {
    form.value.db_config = {
      ...form.value.db_config,
      ...patch.db_config,
    };
  }
  if (patch.params) {
    form.value.params = patch.params.map(normalizeParam);
  }
  if (patch.sql_ai_config !== undefined) {
    form.value.sql_ai_config = patch.sql_ai_config;
  }
}
</script>

<template>
  <ElForm label-position="top" size="small" class="space-y-4">
    <ElAlert type="warning" :closable="false" show-icon>
      <template #title>
        <span class="text-xs font-medium">{{
          $t('ai-platform.workflow.panels.dbSql.cautionWarning')
        }}</span>
      </template>
    </ElAlert>

    <ElFormItem :label="$t('ai-platform.workflow.panels.common.nodeName')">
      <ElInput
        v-model="form.label"
        :placeholder="$t('ai-platform.workflow.panels.dbSql.placeholder')"
      />
    </ElFormItem>

    <ElFormItem :label="$t('ai-platform.workflow.editor.dbConnection.connectionLabel')">
      <DbConfigSummary
        v-if="hasDbTarget"
        :db-config="form.db_config"
        :show-default-write-warning="form.sql_type === 'execute'"
      />
      <div
        v-else
        class="border-border bg-muted text-muted-foreground rounded border px-3 py-2 text-xs"
      >
        {{ $t('ai-platform.workflow.panels.dbSql.dbContextEmpty') }}
      </div>
      <p class="text-muted-foreground mt-1 text-xs">
        {{ $t('ai-platform.workflow.panels.dbSql.dbContextHint') }}
      </p>
    </ElFormItem>

    <ElFormItem :label="$t('ai-platform.workflow.panels.dbSql.execType')">
      <ElRadioGroup v-model="form.sql_type">
        <ElRadioButton value="query">
          {{ $t('ai-platform.workflow.panels.dbSql.queryType') }}
        </ElRadioButton>
        <ElRadioButton value="execute">
          {{ $t('ai-platform.workflow.panels.dbSql.executeType') }}
        </ElRadioButton>
      </ElRadioGroup>
    </ElFormItem>

    <div>
      <div class="mb-2 flex items-center justify-between">
        <span class="text-foreground text-xs">{{
          $t('ai-platform.workflow.panels.dbSql.sqlStatement')
        }}</span>
        <ElButton link type="primary" @click="sqlEditorVisible = true">
          <Maximize2 class="mr-1 size-4" />
          {{ $t('ai-platform.workflow.panels.dbSql.openSqlEditor') }}
        </ElButton>
      </div>

      <button
        type="button"
        class="border-border bg-muted hover:border-primary/40 w-full rounded-lg border px-3 py-3 text-left transition-colors"
        @click="sqlEditorVisible = true"
      >
        <pre
          v-if="hasSql"
          class="text-foreground max-h-28 overflow-hidden whitespace-pre-wrap font-mono text-xs leading-5"
        >{{ sqlPreview }}</pre>
        <span v-else class="text-muted-foreground text-xs">
          {{ $t('ai-platform.workflow.panels.dbSql.sqlPreviewEmpty') }}
        </span>
      </button>

      <div class="text-muted-foreground mt-2 flex flex-wrap items-center gap-x-3 gap-y-1 text-xs">
        <span>{{ $t('ai-platform.workflow.panels.dbSql.sqlParamHint') }}</span>
        <span v-if="paramCount > 0">
          {{
            $t('ai-platform.workflow.panels.dbSql.paramCountHint', {
              count: paramCount,
            })
          }}
        </span>
      </div>
    </div>

    <ElFormItem :label="$t('ai-platform.workflow.panels.common.outputVarName')">
      <ElInput v-model="form.output_variable" placeholder="sql_result" />
      <div class="text-muted-foreground mt-1 text-xs">
        <span v-if="form.sql_type === 'query'">{{
          $t('ai-platform.workflow.panels.dbSql.queryResultHint')
        }}</span>
        <span v-else>{{
          $t('ai-platform.workflow.panels.dbSql.affectedRowsHint')
        }}</span>
      </div>
    </ElFormItem>
  </ElForm>

  <DbSqlEditorDialog
    v-model="sqlEditorVisible"
    :data="{
      sql: form.sql,
      db_config: form.db_config,
      params: form.params,
      sql_type: form.sql_type,
      sql_ai_config: form.sql_ai_config,
    }"
    :node-id="nodeId"
    @update="handleEditorUpdate"
  />
</template>
