<script setup lang="ts">
import { computed, ref, watch } from 'vue';

import { $t } from '@vben/locales';

import { ElScrollbar, ElTag, ElTooltip } from 'element-plus';

import { ZqDialog } from '#/components/zq-dialog';

import { CodeEditor } from '../../zq-form/code-editor';
import {
  getDataSourceApiDocsSection,
  getElMessageApiDocsSection,
  getElMessageBoxApiDocsSection,
  getWorkflowApiDocsSection,
} from '../utils/scriptRuntimeHelpers';
import ScriptEditorDocItems from './ScriptEditorDocItems.vue';
import ScriptEditorDocSection from './ScriptEditorDocSection.vue';

interface FieldInfo {
  field: string;
  label: string;
  type?: string;
  group?: string;
  insertCode?: string;
}

const props = defineProps<{
  currentField?: string;
  fields: FieldInfo[];
  modelValue: string;
}>();

const emit = defineEmits<{
  (e: 'update:modelValue', value: string): void;
  (e: 'confirm', value: string): void;
}>();

const visible = ref(false);
const localCode = ref('');

const open = () => {
  localCode.value = props.modelValue || '';
  visible.value = true;
};

const handleConfirm = () => {
  emit('update:modelValue', localCode.value);
  emit('confirm', localCode.value);
  visible.value = false;
};

watch(
  () => props.modelValue,
  (val) => {
    if (visible.value) {
      localCode.value = val || '';
    }
  },
);

const insertFieldRef = (f: FieldInfo) => {
  localCode.value += f.insertCode || `model.${f.field}`;
};

const fieldGroups = computed(() => {
  const groups: Array<{ fields: FieldInfo[]; group: string }> = [];
  const map = new Map<string, FieldInfo[]>();
  for (const f of props.fields) {
    const g = f.group || '';
    if (!map.has(g)) {
      map.set(g, []);
    }
    map.get(g)!.push(f);
  }
  for (const [group, fields] of map) {
    groups.push({ group, fields });
  }
  return groups;
});

const apiDocs = computed(() => [
  {
    title: $t('form-design.buttonScript.sectionVariables'),
    items: [
      {
        name: 'model',
        desc: $t('form-design.buttonScript.varModelDesc'),
      },
      {
        name: '$root',
        desc: $t('form-design.buttonScript.varRootDesc'),
      },
      {
        name: '$result',
        desc: $t('form-design.buttonScript.varResultDesc'),
      },
    ],
  },
  {
    title: $t('form-design.buttonScript.sectionMethods'),
    items: [
      {
        name: '$setValue(field, value)',
        desc: $t('form-design.buttonScript.methodSetValue'),
      },
      {
        name: '$setValues({ field1: val1, ... })',
        desc: $t('form-design.buttonScript.methodSetValues'),
      },
      {
        name: '$getValue(field)',
        desc: $t('form-design.buttonScript.methodGetValue'),
      },
      {
        name: '$getSubTable(field)',
        desc: $t('form-design.buttonScript.methodGetSubTable'),
      },
      {
        name: '$setSubTable(field, rows)',
        desc: $t('form-design.buttonScript.methodSetSubTable'),
      },
      {
        name: '$addRow(field, row)',
        desc: $t('form-design.buttonScript.methodAddRow'),
      },
      {
        name: '$removeRow(field, index)',
        desc: $t('form-design.buttonScript.methodRemoveRow'),
      },
      {
        name: '$updateRow(field, index, data)',
        desc: $t('form-design.buttonScript.methodUpdateRow'),
      },
      {
        name: '$clearSubTable(field)',
        desc: $t('form-design.buttonScript.methodClearSubTable'),
      },
      {
        name: '$show(field)',
        desc: $t('form-design.buttonScript.methodShowDesc'),
      },
      {
        name: '$hide(field)',
        desc: $t('form-design.buttonScript.methodHideDesc'),
      },
      {
        name: '$disable(field)',
        desc: $t('form-design.buttonScript.methodDisableDesc'),
      },
      {
        name: '$enable(field)',
        desc: $t('form-design.buttonScript.methodEnableDesc'),
      },
      {
        name: '$runDataSource(code, params?)',
        desc: $t('form-design.buttonScript.methodRunDataSource'),
      },
      {
        name: '$runWorkflow(workflowId, inputs?)',
        desc: $t('form-design.buttonScript.methodRunWorkflow'),
      },
    ],
  },
  getDataSourceApiDocsSection(),
  getWorkflowApiDocsSection(),
  getElMessageApiDocsSection(),
  getElMessageBoxApiDocsSection(),
  {
    title: $t('form-design.buttonScript.sectionExamples'),
    items: [
      {
        name: $t('form-design.buttonScript.exSetField'),
        desc: `$setValue('status', '已审核');\n$setValue('approve_time', new Date().toLocaleString());`,
        isCode: true,
      },
      {
        name: $t('form-design.buttonScript.exBatchSet'),
        desc: `$setValues({\n  status: '已提交',\n  submit_time: new Date().toLocaleString(),\n  submitter: model.current_user\n});`,
        isCode: true,
      },
      {
        name: $t('form-design.buttonScript.exMainGetSub'),
        desc: `// 主表从子表汇总\nconst rows = $getSubTable('items');\nconst total = rows.reduce((s, r) => s + (Number(r.amount) || 0), 0);\n$setValue('total_amount', total);`,
        isCode: true,
      },
      {
        name: $t('form-design.buttonScript.exMainSetSub'),
        desc: `// 主表向子表批量赋值\nconst rows = $getSubTable('items');\nrows.forEach((r, i) => {\n  $updateRow('items', i, { ...r, status: model.batch_status });\n});`,
        isCode: true,
      },
      {
        name: $t('form-design.buttonScript.exAddRow'),
        desc: `// 添加一行到子表\n$addRow('items', {\n  name: '新商品',\n  price: 0,\n  quantity: 1\n});`,
        isCode: true,
      },
      {
        name: $t('form-design.buttonScript.exClearAndFill'),
        desc: `// 清空子表后重新填充\n$clearSubTable('items');\nconst sources = $getSubTable('source_items');\nsources.forEach(s => {\n  $addRow('items', { name: s.name, price: s.price, quantity: 1 });\n});`,
        isCode: true,
      },
      {
        name: $t('form-design.buttonScript.exCondition'),
        desc: `// 条件判断赋值\nif (model.total_amount > 10000) {\n  $setValue('discount', 0.9);\n  $setValue('level', 'VIP');\n} else {\n  $setValue('discount', 1);\n  $setValue('level', '普通');\n}`,
        isCode: true,
      },
      {
        name: $t('form-design.buttonScript.exDataSourceResult'),
        desc: `// 数据源返回数据使用（$result）\n// $result 为数据源返回的原始数据\nif (Array.isArray($result)) {\n  $clearSubTable('items');\n  $result.forEach(row => {\n    $addRow('items', { name: row.name, price: row.price });\n  });\n} else {\n  $setValues($result);\n}`,
        isCode: true,
      },
      {
        name: $t('form-design.buttonScript.exRunDataSource'),
        desc: `// 在 JS 脚本中主动触发数据源\nconst rows = await $runDataSource('product_list', {\n  category_id: model.category_id,\n});\n$clearSubTable('items');\nrows.forEach(row => {\n  $addRow('items', { name: row.name, price: row.price });\n});`,
        isCode: true,
      },
      {
        name: $t('form-design.buttonScript.exRunWorkflow'),
        desc: `// 在 JS 脚本中触发流程编排\nconst run = await $runWorkflow('wf_xxx', {\n  customer_id: model.customer_id,\n});\nif (run.outputs?.status) {\n  $setValue('sync_status', run.outputs.status);\n}\nElMessage.success('流程执行完成');`,
        isCode: true,
      },
      {
        name: $t('form-design.buttonScript.exShowHideDisable'),
        desc: `// 点击按钮后控制字段显示/隐藏/禁用\n$show('approve_section');\n$disable('name');\n$disable('amount');\n$hide('draft_tip');`,
        isCode: true,
      },
      {
        name: $t('form-design.scriptRuntime.exButtonTip'),
        desc: `$setValue('status', '已审核');\nElMessage.success('审核完成');`,
        isCode: true,
      },
    ],
  },
]);

defineExpose({ open });
</script>

<template>
  <ZqDialog
    v-model="visible"
    :title="$t('form-design.buttonScript.title')"
    width="1200px"
    content-height="600px"
    @confirm="handleConfirm"
  >
    <div class="flex h-[600px] gap-0 overflow-hidden">
      <!-- 左侧：说明面板 -->
      <div
        class="my-2 flex w-[380px] flex-shrink-0 flex-col overflow-hidden rounded-[8px] border border-[var(--el-border-color-lighter)]"
      >
        <ElScrollbar class="flex-1">
          <div class="p-3">
            <ScriptEditorDocSection
              :title="$t('form-design.buttonScript.sectionFields')"
              :default-expanded="true"
            >
              <template v-for="group in fieldGroups" :key="group.group">
                <div
                  v-if="group.group"
                  class="mb-1 mt-2 text-xs text-[var(--el-text-color-secondary)]"
                >
                  {{ group.group }}
                </div>
                <div class="flex flex-wrap gap-1">
                  <ElTooltip
                    v-for="f in group.fields"
                    :key="f.field"
                    :content="`${f.insertCode || `model.${f.field}`} (${f.type || 'text'})`"
                    placement="top"
                  >
                    <ElTag
                      size="small"
                      class="cursor-pointer"
                      :type="
                        f.field === currentField
                          ? 'warning'
                          : f.type === 'sub-table'
                            ? 'danger'
                            : undefined
                      "
                      @click="insertFieldRef(f)"
                    >
                      {{ f.label }}
                    </ElTag>
                  </ElTooltip>
                </div>
              </template>
              <div class="mt-1 text-xs text-[var(--el-text-color-placeholder)]">
                {{ $t('form-design.buttonScript.clickToInsert') }}
              </div>
            </ScriptEditorDocSection>

            <ScriptEditorDocSection
              v-for="section in apiDocs"
              :key="section.title"
              :title="section.title"
            >
              <ScriptEditorDocItems :items="section.items" />
            </ScriptEditorDocSection>

            <ScriptEditorDocSection
              :title="$t('form-design.buttonScript.sectionNotes')"
            >
              <ul
                class="list-inside list-disc space-y-1 text-xs text-[var(--el-text-color-secondary)]"
              >
                <li>{{ $t('form-design.buttonScript.noteNoReturn') }}</li>
                <li>{{ $t('form-design.buttonScript.noteAsync') }}</li>
                <li>{{ $t('form-design.buttonScript.noteDataSourceWorkflow') }}</li>
                <li>{{ $t('form-design.buttonScript.noteError') }}</li>
                <li>{{ $t('form-design.scriptRuntime.noteElMessage') }}</li>
                <li>{{ $t('form-design.scriptRuntime.noteElMessageBox') }}</li>
              </ul>
            </ScriptEditorDocSection>
          </div>
        </ElScrollbar>
      </div>

      <!-- 右侧：代码编辑器 -->
      <div class="flex flex-1 flex-col overflow-hidden">
        <!--        <div class="flex items-center justify-between border-b border-[var(&#45;&#45;el-border-color-lighter)] px-3 py-2">-->
        <!--          <span class="text-xs text-[var(&#45;&#45;el-text-color-secondary)]">-->
        <!--            {{ $t('form-design.buttonScript.editorTitle') }}-->
        <!--          </span>-->
        <!--        </div>-->
        <div class="flex-1 overflow-auto p-2">
          <CodeEditor
            v-model="localCode"
            language="javascript"
            :line-numbers="false"
            :fold-gutter="false"
            line-wrapping
            height="100%"
            min-height="100%"
            :placeholder="$t('form-design.attribute.buttonScriptPlaceholder')"
          />
        </div>
      </div>
    </div>
  </ZqDialog>
</template>
