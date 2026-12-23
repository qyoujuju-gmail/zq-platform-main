<script setup lang="ts">
import { ZqDialog } from '#/components/zq-dialog';
import type { CodeEditorExpose } from '#/components/zq-form/code-editor/types';

import { computed, nextTick, ref, watch } from 'vue';

import { $t } from '@vben/locales';

import { ElScrollbar, ElTag, ElTooltip } from 'element-plus';

import ScriptEditorDocItems from '#/components/form-design/components/ScriptEditorDocItems.vue';
import ScriptEditorDocSection from '#/components/form-design/components/ScriptEditorDocSection.vue';

import { CodeEditor, CodeEditorToolbar } from '#/components/zq-form/code-editor';

interface FieldInfo {
  field: string;
  label: string;
  type?: string;
}

const props = defineProps<{
  fields: FieldInfo[];
  modelValue: string;
}>();

const emit = defineEmits<{
  (e: 'update:modelValue', value: string): void;
  (e: 'confirm', value: string): void;
}>();

const visible = ref(false);
const localCode = ref('');
const codeEditorRef = ref<CodeEditorExpose | null>(null);
const codeEditorToolbarRef = ref<InstanceType<typeof CodeEditorToolbar> | null>(
  null,
);

const open = () => {
  localCode.value = props.modelValue || '';
  visible.value = true;
  nextTick(() => {
    codeEditorToolbarRef.value?.resetHistoryState();
    codeEditorRef.value?.refreshLayout();
  });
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

const insertFieldRef = (field: string) => {
  localCode.value += field;
};

const insertVariable = (name: string) => {
  localCode.value += `:${name}`;
};

function handleHistoryChange(state: { canRedo: boolean; canUndo: boolean }) {
  codeEditorToolbarRef.value?.handleHistoryChange(state);
}

function handleClearCode() {
  localCode.value = '';
}

const variableItems = computed(() => [
  {
    name: ':currentUserId',
    desc: $t('form-manager.listDesign.defaultFilterSqlVarCurrentUserId'),
  },
  {
    name: ':currentDeptId',
    desc: $t('form-manager.listDesign.defaultFilterSqlVarCurrentDeptId'),
  },
]);

const exampleItems = computed(() => [
  {
    name: $t('form-manager.listDesign.defaultFilterSqlExCurrentUser'),
    desc: 'create_user_id = :currentUserId',
    isCode: true,
  },
  {
    name: $t('form-manager.listDesign.defaultFilterSqlExCurrentDept'),
    desc: 'dept_id = :currentDeptId',
    isCode: true,
  },
  {
    name: $t('form-manager.listDesign.defaultFilterSqlExCombined'),
    desc: "dept_id = :currentDeptId AND status = 'active'",
    isCode: true,
  },
  {
    name: $t('form-manager.listDesign.defaultFilterSqlExOr'),
    desc: '(create_user_id = :currentUserId OR dept_id = :currentDeptId)',
    isCode: true,
  },
]);

defineExpose({ open });
</script>

<template>
  <ZqDialog
    v-model="visible"
    :title="$t('form-manager.listDesign.defaultFilterSqlEditorTitle')"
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
              :title="$t('form-manager.listDesign.defaultFilterSqlSectionFields')"
              :default-expanded="true"
            >
              <div class="flex flex-wrap gap-1">
                <ElTooltip
                  v-for="f in fields"
                  :key="f.field"
                  :content="`${f.field} (${f.type || 'text'})`"
                  placement="top"
                >
                  <ElTag
                    class="cursor-pointer"
                    size="small"
                    effect="plain"
                    @click="insertFieldRef(f.field)"
                  >
                    {{ f.label }}
                  </ElTag>
                </ElTooltip>
              </div>
            </ScriptEditorDocSection>

            <ScriptEditorDocSection
              :title="$t('form-manager.listDesign.defaultFilterSqlSectionVariables')"
              :default-expanded="true"
            >
              <div class="flex flex-wrap gap-1">
                <ElTag
                  v-for="item in variableItems"
                  :key="item.name"
                  class="cursor-pointer font-mono"
                  size="small"
                  type="success"
                  effect="plain"
                  @click="insertVariable(item.name.replace(':', ''))"
                >
                  {{ item.name }}
                </ElTag>
              </div>
            </ScriptEditorDocSection>

            <ScriptEditorDocSection
              :title="$t('form-manager.listDesign.defaultFilterSqlSectionExamples')"
            >
              <ScriptEditorDocItems :items="exampleItems" />
            </ScriptEditorDocSection>

            <ScriptEditorDocSection
              :title="$t('form-manager.listDesign.defaultFilterSqlSectionNotes')"
            >
              <ul
                class="list-inside list-disc space-y-1 text-xs text-[var(--el-text-color-secondary)]"
              >
                <li>{{ $t('form-manager.listDesign.defaultFilterSqlNoteWhere') }}</li>
                <li>{{ $t('form-manager.listDesign.defaultFilterSqlNoteField') }}</li>
                <li>{{ $t('form-manager.listDesign.defaultFilterSqlNoteParam') }}</li>
                <li>{{ $t('form-manager.listDesign.defaultFilterSqlNoteSafe') }}</li>
              </ul>
            </ScriptEditorDocSection>
          </div>
        </ElScrollbar>
      </div>

      <div class="my-2 flex min-h-0 flex-1 flex-col overflow-hidden rounded-[8px] border border-[var(--el-border-color-lighter)]">
        <div
          class="bg-background flex flex-shrink-0 items-center gap-1 border-b border-[var(--el-border-color-lighter)] px-2 py-1"
        >
          <CodeEditorToolbar
            ref="codeEditorToolbarRef"
            :editor-ref="codeEditorRef"
            :code="localCode"
            :show-leading-divider="false"
            @clear="handleClearCode"
          />
        </div>

        <div class="min-h-0 flex-1 overflow-hidden p-2">
          <CodeEditor
            ref="codeEditorRef"
            v-model="localCode"
            language="sql"
            :line-numbers="false"
            :fold-gutter="false"
            line-wrapping
            height="100%"
            min-height="100%"
            :placeholder="$t('form-manager.listDesign.defaultFilterSqlPlaceholder')"
            @history-change="handleHistoryChange"
          />
        </div>
      </div>
    </div>
  </ZqDialog>
</template>
