<script setup lang="ts">
import type {
  FormLifecycleEvent,
} from '../store/formDesignStore';

import { computed, ref, watch } from 'vue';

import { $t } from '@vben/locales';

import { ElScrollbar, ElTag, ElTooltip } from 'element-plus';

import { ZqDialog } from '#/components/zq-dialog';

import { CodeEditor } from '../../zq-form/code-editor';
import {
  getElMessageApiDocsSection,
  getElMessageBoxApiDocsSection,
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

const props = withDefaults(
  defineProps<{
    currentField?: string;
    fields: FieldInfo[];
    lifecycleEvent?: FormLifecycleEvent;
    modelValue: string;
    scriptField?: 'callbackScript' | 'script';
  }>(),
  {
    scriptField: 'script',
  },
);

const emit = defineEmits<{
  (e: 'update:modelValue', value: string): void;
  (e: 'confirm', value: string): void;
}>();

const visible = ref(false);
const localCode = ref('');

const dialogTitle = computed(() =>
  props.scriptField === 'callbackScript'
    ? $t('form-design.formLifecycle.scriptEditor.titleCallback')
    : $t('form-design.formLifecycle.scriptEditor.title'),
);

const placeholder = computed(() =>
  props.scriptField === 'callbackScript'
    ? $t('form-design.formLifecycle.scriptEditor.placeholderCallback')
    : $t('form-design.formLifecycle.scriptEditor.placeholder'),
);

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

const contextVariableItems = computed(() => {
  const items: Array<{ desc: string; name: string }> = [
    {
      name: 'model / $root',
      desc: $t('form-design.formLifecycle.scriptEditor.varModelDesc'),
    },
    {
      name: '$mode',
      desc: $t('form-design.formLifecycle.scriptEditor.varModeDesc'),
    },
    {
      name: '$event',
      desc: $t('form-design.formLifecycle.scriptEditor.varEventDesc'),
    },
  ];

  if (props.scriptField === 'callbackScript') {
    items.push({
      name: '$result',
      desc: $t('form-design.formLifecycle.scriptEditor.varResultDesc'),
    });
    return items;
  }

  const event = props.lifecycleEvent;
  if (
    event === 'beforeLoad' ||
    event === 'afterLoadSuccess' ||
    !event
  ) {
    items.push(
      {
        name: '$editId',
        desc: $t('form-design.formLifecycle.scriptEditor.varEditIdDesc'),
      },
      {
        name: '$query',
        desc: $t('form-design.formLifecycle.scriptEditor.varQueryDesc'),
      },
    );
  }
  if (event === 'afterLoadSuccess' || event === 'afterSubmitSuccess' || !event) {
    items.push({
      name: '$savedId',
      desc: $t('form-design.formLifecycle.scriptEditor.varSavedIdDesc'),
    });
  }
  if (event === 'afterLoadFail' || event === 'afterSubmitFail' || !event) {
    items.push({
      name: '$error',
      desc: $t('form-design.formLifecycle.scriptEditor.varErrorDesc'),
    });
  }
  if (event === 'afterSubmitSuccess' || !event) {
    items.push({
      name: '$response',
      desc: $t('form-design.formLifecycle.scriptEditor.varResponseDesc'),
    });
  }

  return items;
});

const apiDocs = computed(() => [
  {
    title: $t('form-design.formLifecycle.scriptEditor.sectionVariables'),
    items: contextVariableItems.value,
  },
  {
    title: $t('form-design.formLifecycle.scriptEditor.sectionMethods'),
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
    ],
  },
  getElMessageApiDocsSection(),
  getElMessageBoxApiDocsSection(),
  {
    title: $t('form-design.formLifecycle.scriptEditor.sectionExamples'),
    items:
      props.scriptField === 'callbackScript'
        ? [
            {
              name: $t('form-design.formLifecycle.scriptEditor.exCallbackResult'),
              desc: `if (Array.isArray($result)) {\n  $clearSubTable('items');\n  $result.forEach(row => {\n    $addRow('items', { name: row.name, price: row.price });\n  });\n} else if ($result && typeof $result === 'object') {\n  $setValues($result);\n}`,
              isCode: true,
            },
          ]
        : [
            {
              name: $t('form-design.formLifecycle.scriptEditor.exBlockLoad'),
              desc: "if (!$editId) {\n  ElMessage.warning('缺少记录 ID');\n  return false;\n}",
              isCode: true,
            },
            {
              name: $t('form-design.formLifecycle.scriptEditor.exBlockSubmit'),
              desc: "if (!model.name) {\n  ElMessage.warning('请填写名称');\n  return false;\n}",
              isCode: true,
            },
            {
              name: $t('form-design.formLifecycle.scriptEditor.exAfterLoad'),
              desc: "if ($query.from === 'import') {\n  $setValue('source', '导入');\n}\nElMessage.info('数据已加载');",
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
    :title="dialogTitle"
    width="1200px"
    content-height="600px"
    @confirm="handleConfirm"
  >
    <div class="flex h-[600px] gap-0 overflow-hidden">
      <div
        class="my-2 flex w-[380px] flex-shrink-0 flex-col overflow-hidden rounded-[8px] border border-[var(--el-border-color-lighter)]"
      >
        <ElScrollbar class="flex-1">
          <div class="p-3">
            <ScriptEditorDocSection
              :title="$t('form-design.formLifecycle.scriptEditor.sectionFields')"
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
                {{ $t('form-design.formLifecycle.scriptEditor.clickToInsert') }}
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
              :title="$t('form-design.formLifecycle.scriptEditor.sectionNotes')"
            >
              <ul
                class="list-inside list-disc space-y-1 text-xs text-[var(--el-text-color-secondary)]"
              >
                <li>{{ $t('form-design.formLifecycle.scriptEditor.noteNoReturnRequired') }}</li>
                <li>{{ $t('form-design.formLifecycle.scriptEditor.noteAsync') }}</li>
                <li>{{ $t('form-design.formLifecycle.scriptEditor.noteContextVars') }}</li>
                <li>{{ $t('form-design.formLifecycle.scriptEditor.noteError') }}</li>
                <li>{{ $t('form-design.scriptRuntime.noteElMessage') }}</li>
                <li>{{ $t('form-design.scriptRuntime.noteElMessageBox') }}</li>
              </ul>
            </ScriptEditorDocSection>
          </div>
        </ElScrollbar>
      </div>

      <div class="flex flex-1 flex-col overflow-hidden">
        <div class="flex-1 overflow-auto p-2">
          <CodeEditor
            v-model="localCode"
            language="javascript"
            :line-numbers="false"
            :fold-gutter="false"
            line-wrapping
            height="100%"
            min-height="100%"
            :placeholder="placeholder"
          />
        </div>
      </div>
    </div>
  </ZqDialog>
</template>
