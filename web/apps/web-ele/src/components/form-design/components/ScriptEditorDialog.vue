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
  modelValue: string;
  fields: FieldInfo[];
  currentField?: string;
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

// 按 group 分组字段
const fieldGroups = computed(() => {
  const groups: Array<{ group: string; fields: FieldInfo[] }> = [];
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
    title: $t('form-design.scriptEditor.sectionVariables'),
    items: [
      {
        name: 'model',
        desc: $t('form-design.scriptEditor.varModelDesc'),
      },
      {
        name: 'field',
        desc: $t('form-design.scriptEditor.varFieldDesc'),
      },
      {
        name: 'value',
        desc: $t('form-design.scriptEditor.varValueDesc'),
      },
      {
        name: '$options',
        desc: $t('form-design.scriptEditor.varOptionsDesc'),
      },
      {
        name: 'model.xxx_selectedItem',
        desc: $t('form-design.scriptEditor.varSelectedItemDesc'),
      },
      {
        name: '$root',
        desc: $t('form-design.scriptEditor.varRootDesc'),
      },
      {
        name: '$rows',
        desc: $t('form-design.scriptEditor.varRowsDesc'),
      },
    ],
  },
  {
    title: $t('form-design.scriptEditor.sectionMethods'),
    items: [
      {
        name: '$show(field)',
        desc: $t('form-design.scriptEditor.methodShowDesc'),
      },
      {
        name: '$hide(field)',
        desc: $t('form-design.scriptEditor.methodHideDesc'),
      },
      {
        name: '$disable(field)',
        desc: $t('form-design.scriptEditor.methodDisableDesc'),
      },
      {
        name: '$enable(field)',
        desc: $t('form-design.scriptEditor.methodEnableDesc'),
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
    title: $t('form-design.scriptEditor.sectionExamples'),
    items: [
      {
        name: $t('form-design.scriptEditor.exConcat'),
        desc: "return model.field_a + ' ' + model.field_b;",
        isCode: true,
      },
      {
        name: $t('form-design.scriptEditor.exCondition'),
        desc: "return model.amount > 1000 ? '大额' : '普通';",
        isCode: true,
      },
      {
        name: $t('form-design.scriptEditor.exOptionLabel'),
        desc: "return $options.find(o => o.value === model.status)?.label || '';",
        isCode: true,
      },
      {
        name: $t('form-design.scriptEditor.exFormat'),
        desc: "return model.price ? '¥' + Number(model.price).toFixed(2) : '';",
        isCode: true,
      },
      {
        name: $t('form-design.scriptEditor.exSelectorField'),
        desc: "return model.customer_selectedItem?.company_name || '';",
        isCode: true,
      },
      {
        name: $t('form-design.scriptEditor.exSubGetRoot'),
        desc: "return $root.company_name;",
        isCode: true,
      },
      {
        name: $t('form-design.scriptEditor.exRootGetSub'),
        desc: "return $root.items?.reduce((s, r) => s + (r.amount || 0), 0);",
        isCode: true,
      },
      {
        name: $t('form-design.scriptEditor.exShowHide'),
        desc: "// 根据类型字段控制其他字段显隐\nif (model.type === 'company') {\n  $show('company_name');\n  $hide('person_name');\n} else {\n  $hide('company_name');\n  $show('person_name');\n}",
        isCode: true,
      },
      {
        name: $t('form-design.scriptEditor.exDisableEnable'),
        desc: "// 根据状态禁用/启用字段\nif (model.status === 'approved') {\n  $disable('amount');\n  $disable('description');\n} else {\n  $enable('amount');\n  $enable('description');\n}",
        isCode: true,
      },
      {
        name: $t('form-design.buttonScript.exRunDataSource'),
        desc: `// 依赖变化时主动触发数据源\nconst rows = await $runDataSource('product_list', {\n  category_id: $root.category_id,\n});\nreturn rows?.length || 0;`,
        isCode: true,
      },
      {
        name: $t('form-design.buttonScript.exRunWorkflow'),
        desc: `// 依赖变化时触发流程编排\nconst run = await $runWorkflow('wf_xxx', {\n  customer_id: $root.customer_id,\n});\nreturn run.outputs?.status || '';`,
        isCode: true,
      },
    ],
  },
  {
    title: $t('form-design.scriptEditor.sectionAggregate'),
    items: [
      {
        name: $t('form-design.scriptEditor.exSum'),
        desc: "// 子表 amount 字段求和\nreturn model.items?.reduce((s, r) => s + (Number(r.amount) || 0), 0) || 0;",
        isCode: true,
      },
      {
        name: $t('form-design.scriptEditor.exAvg'),
        desc: "// 子表 amount 字段平均值\nconst rows = model.items || [];\nif (!rows.length) return 0;\nreturn rows.reduce((s, r) => s + (Number(r.amount) || 0), 0) / rows.length;",
        isCode: true,
      },
      {
        name: $t('form-design.scriptEditor.exMax'),
        desc: "// 子表 amount 字段最大值\nconst vals = (model.items || []).map(r => Number(r.amount) || 0);\nreturn vals.length ? Math.max(...vals) : 0;",
        isCode: true,
      },
      {
        name: $t('form-design.scriptEditor.exMin'),
        desc: "// 子表 amount 字段最小值\nconst vals = (model.items || []).map(r => Number(r.amount) || 0);\nreturn vals.length ? Math.min(...vals) : 0;",
        isCode: true,
      },
      {
        name: $t('form-design.scriptEditor.exCount'),
        desc: "// 子表行数\nreturn (model.items || []).length;",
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
    :title="$t('form-design.scriptEditor.title')"
    width="1200px"
    content-height="600px"
    @confirm="handleConfirm"
  >
    <div class="flex h-[600px] gap-0 overflow-hidden">
      <!-- 左侧：说明面板 -->
      <div class="flex w-[380px] flex-shrink-0 my-2 flex-col overflow-hidden border rounded-[8px] border-[var(--el-border-color-lighter)]">
        <ElScrollbar class="flex-1">
          <div class="p-3">
            <ScriptEditorDocSection
              :title="$t('form-design.scriptEditor.sectionFields')"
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
                    :content="`${f.insertCode || ('model.' + f.field)} (${f.type || 'text'})`"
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
                {{ $t('form-design.scriptEditor.clickToInsert') }}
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
              :title="$t('form-design.scriptEditor.sectionNotes')"
            >
              <ul
                class="list-inside list-disc space-y-1 text-xs text-[var(--el-text-color-secondary)]"
              >
                <li>{{ $t('form-design.scriptEditor.noteReturn') }}</li>
                <li>{{ $t('form-design.scriptEditor.noteNull') }}</li>
                <li>{{ $t('form-design.scriptEditor.noteError') }}</li>
                <li>{{ $t('form-design.scriptEditor.notePriority') }}</li>
                <li>{{ $t('form-design.scriptEditor.noteAsync') }}</li>
                <li>{{ $t('form-design.scriptEditor.noteDataSourceWorkflow') }}</li>
                <li>{{ $t('form-design.scriptRuntime.noteElMessage') }}</li>
                <li>{{ $t('form-design.scriptRuntime.noteElMessageBox') }}</li>
              </ul>
            </ScriptEditorDocSection>
          </div>
        </ElScrollbar>
      </div>

      <!-- 右侧：代码编辑器 -->
      <div class="flex flex-1 flex-col overflow-hidden">
        <!-- <div class="flex items-center justify-between border-b border-[var(--el-border-color-lighter)] px-3 py-2">
          <span class="text-xs text-[var(--el-text-color-secondary)]">
            {{ $t('form-design.scriptEditor.editorTitle') }}
            <span v-if="currentField" class="ml-1 font-medium text-[var(--el-color-primary)]">
              {{ currentField }}
            </span>
          </span>
        </div> -->
        <div class="flex-1 overflow-auto p-2">
          <CodeEditor
            v-model="localCode"
            language="javascript"
            :line-numbers="false"
            :fold-gutter="false"
            line-wrapping
            height="100%"
            min-height="100%"
            :placeholder="$t('form-design.attribute.customScriptPlaceholder')"
          />
        </div>
      </div>
    </div>
  </ZqDialog>
</template>
