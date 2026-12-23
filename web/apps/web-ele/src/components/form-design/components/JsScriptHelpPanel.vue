<script setup lang="ts">
import type { FormLifecycleEvent } from '../store/formDesignStore';

import { computed } from 'vue';

import { $t } from '@vben/locales';

import { ElScrollbar, ElTag, ElTooltip } from 'element-plus';

import type {
  ButtonScriptMode,
  JsScriptFieldInfo,
  JsScriptFieldRole,
  JsScriptScenario,
} from '../utils/jsScriptScenario';
import {
  buildHelpSectionsForScenario,
  getClickToInsertHint,
  getFieldInsertCode,
  getFieldsSectionTitle,
  getHelpNotesForScenario,
  getNotesSectionTitle,
  groupFieldsByGroup,
} from '../utils/jsScriptHelpBuilders';
import ScriptEditorDocItems from './ScriptEditorDocItems.vue';
import ScriptEditorDocSection from './ScriptEditorDocSection.vue';

const props = withDefaults(
  defineProps<{
    scenario: JsScriptScenario;
    fields: JsScriptFieldInfo[];
    currentField?: string;
    lifecycleEvent?: FormLifecycleEvent;
    scriptField?: JsScriptFieldRole;
    buttonEvent?: string;
    buttonScriptMode?: ButtonScriptMode;
  }>(),
  {
    scriptField: 'script',
    buttonScriptMode: 'action',
  },
);

const emit = defineEmits<{
  insertField: [code: string];
}>();

const fieldGroups = computed(() => groupFieldsByGroup(props.fields));

const apiDocs = computed(() =>
  buildHelpSectionsForScenario(props.scenario, {
    lifecycleEvent: props.lifecycleEvent,
    scriptField: props.scriptField,
    buttonEvent: props.buttonEvent,
    buttonScriptMode: props.buttonScriptMode,
  }),
);

const helpNotes = computed(() => getHelpNotesForScenario(props.scenario));
const fieldsSectionTitle = computed(() => getFieldsSectionTitle(props.scenario));
const notesSectionTitle = computed(() => getNotesSectionTitle(props.scenario));
const clickToInsertHint = computed(() => getClickToInsertHint(props.scenario));

const showFieldsSection = computed(
  () => props.scenario !== 'list_button_hook' || props.fields.length > 0,
);

function handleInsertField(field: JsScriptFieldInfo) {
  emit('insertField', getFieldInsertCode(props.scenario, field));
}
</script>

<template>
  <div
    class="bg-background flex h-full min-h-0 flex-col overflow-hidden rounded-lg"
  >
    <ElScrollbar class="flex-1">
      <div class="p-3">
        <ScriptEditorDocSection
          v-if="showFieldsSection"
          :title="fieldsSectionTitle"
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
                v-for="field in group.fields"
                :key="field.field"
                :content="`${getFieldInsertCode(scenario, field)} (${field.type || 'text'})`"
                placement="top"
              >
                <ElTag
                  size="small"
                  class="cursor-pointer"
                  :type="
                    field.field === currentField
                      ? 'warning'
                      : field.type === 'sub-table'
                        ? 'danger'
                        : undefined
                  "
                  @click="handleInsertField(field)"
                >
                  {{ field.label }}
                </ElTag>
              </ElTooltip>
            </div>
          </template>
          <div
            v-if="clickToInsertHint"
            class="mt-1 text-xs text-[var(--el-text-color-placeholder)]"
          >
            {{ clickToInsertHint }}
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
          v-if="helpNotes.length && notesSectionTitle"
          :title="notesSectionTitle"
        >
          <ul
            class="list-inside list-disc space-y-1 text-xs text-[var(--el-text-color-secondary)]"
          >
            <li v-for="note in helpNotes" :key="note.key">
              {{ $t(note.key) }}
            </li>
          </ul>
        </ScriptEditorDocSection>
      </div>
    </ElScrollbar>
  </div>
</template>
