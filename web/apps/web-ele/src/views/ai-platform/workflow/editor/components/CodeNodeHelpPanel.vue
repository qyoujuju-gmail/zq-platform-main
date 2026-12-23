<script setup lang="ts">
import type { CodeInputItem } from '../types/codeEditor';

import { computed } from 'vue';

import { $t } from '@vben/locales';

import { ElButton, ElScrollbar, ElTag, ElTooltip } from 'element-plus';

import ScriptEditorDocItems from '#/components/form-design/components/ScriptEditorDocItems.vue';
import ScriptEditorDocSection from '#/components/form-design/components/ScriptEditorDocSection.vue';

import { useWorkflowUpstreamVariables } from '../composables/useWorkflowUpstreamVariables';
import { getCodeNodeBuiltinExamples } from '../utils/codeNodeBuiltins';
import { getCodeNodeDemos } from '../utils/codeNodeDemos';
import {
  getCodeNodeApiDocSections,
  getCodeNodeHelpNoteKeys,
} from '../utils/codeNodeHelpDocs';
import { buildUpstreamVariableAccessSnippet } from '../utils/workflowPythonCodeValidation';

const props = defineProps<{
  nodeId: string;
  inputs: CodeInputItem[];
}>();

const emit = defineEmits<{
  insert: [snippet: string];
  applyDemo: [code: string, mode: 'append' | 'replace'];
}>();

const { flatUpstreamVariables } = useWorkflowUpstreamVariables(
  () => props.nodeId,
);

const demos = computed(() => getCodeNodeDemos());
const builtinExamples = computed(() => getCodeNodeBuiltinExamples());
const apiDocs = computed(() => getCodeNodeApiDocSections());
const helpNotes = computed(() => getCodeNodeHelpNoteKeys());

const configuredInputs = computed(() =>
  (props.inputs || []).filter((item) => item.variable?.trim()),
);

function handleInsertInput(variable: string) {
  emit('insert', `inputs.get("${variable.trim()}")`);
}

function handleInsertUpstream(nodeId: string, key: string) {
  emit('insert', buildUpstreamVariableAccessSnippet(nodeId, key));
}
</script>

<template>
  <div
    class="bg-background flex h-full min-h-0 flex-col overflow-hidden rounded-lg"
  >
    <ElScrollbar class="flex-1">
      <div class="p-3">
        <ScriptEditorDocSection
          :title="$t('ai-platform.workflow.panels.code.help.inputVarsTitle')"
          :default-expanded="true"
        >
          <div v-if="configuredInputs.length === 0" class="text-muted-foreground text-xs">
            {{ $t('ai-platform.workflow.panels.code.noInputVars') }}
          </div>
          <div v-else class="flex flex-wrap gap-1">
            <ElTooltip
              v-for="item in configuredInputs"
              :key="item.variable"
              :content="
                $t('ai-platform.workflow.panels.code.help.insertInputHint', {
                  code: `inputs.get('${item.variable}')`,
                })
              "
              placement="top"
            >
              <ElTag
                size="small"
                class="cursor-pointer"
                @click="handleInsertInput(item.variable)"
              >
                {{ item.variable }}
              </ElTag>
            </ElTooltip>
          </div>
        </ScriptEditorDocSection>

        <ScriptEditorDocSection
          :title="$t('ai-platform.workflow.panels.code.help.upstreamVarsTitle')"
          :default-expanded="true"
        >
          <div
            v-if="flatUpstreamVariables.length === 0"
            class="text-muted-foreground text-xs"
          >
            {{ $t('ai-platform.workflow.panels.code.help.noUpstreamVars') }}
          </div>
          <div v-else class="space-y-2">
            <div
              v-for="group in flatUpstreamVariables.slice(0, 40)"
              :key="`${group.nodeId}.${group.key}`"
              class="flex flex-wrap items-center gap-1"
            >
              <span class="text-muted-foreground mr-1 truncate text-xs">
                {{ group.nodeLabel }}:
              </span>
              <ElTooltip
                :content="
                  $t('ai-platform.workflow.panels.code.help.insertUpstreamHint', {
                    code: buildUpstreamVariableAccessSnippet(
                      group.nodeId,
                      group.key,
                    ),
                  })
                "
                placement="top"
              >
                <ElTag
                  size="small"
                  class="cursor-pointer"
                  @click="handleInsertUpstream(group.nodeId, group.key)"
                >
                  {{ group.key }}
                </ElTag>
              </ElTooltip>
            </div>
            <div
              v-if="flatUpstreamVariables.length > 40"
              class="text-muted-foreground text-xs"
            >
              {{
                $t('ai-platform.workflow.panels.code.help.upstreamTruncated', {
                  count: flatUpstreamVariables.length - 40,
                })
              }}
            </div>
          </div>
        </ScriptEditorDocSection>

        <ScriptEditorDocSection
          :title="$t('ai-platform.workflow.panels.code.help.codeModesTitle')"
        >
          <div class="text-muted-foreground space-y-2 text-xs">
            <p>{{ $t('ai-platform.workflow.panels.code.help.modeMain') }}</p>
            <pre class="bg-muted overflow-x-auto rounded p-2 font-mono text-[11px]">def main(inputs):
    return {"result": inputs.get("user_input")}</pre>
            <p>{{ $t('ai-platform.workflow.panels.code.help.modeResult') }}</p>
            <pre class="bg-muted overflow-x-auto rounded p-2 font-mono text-[11px]">result = inputs.get("user_input")</pre>
          </div>
        </ScriptEditorDocSection>

        <ScriptEditorDocSection
          v-for="section in apiDocs"
          :key="section.titleKey"
          :title="$t(section.titleKey)"
        >
          <ScriptEditorDocItems
            :items="
              section.items.map((item) => ({
                name: item.name,
                desc: $t(item.descKey),
              }))
            "
          />
        </ScriptEditorDocSection>

        <ScriptEditorDocSection
          :title="$t('ai-platform.workflow.panels.code.help.builtinsTitle')"
        >
          <div class="space-y-3">
            <div
              v-for="item in builtinExamples"
              :key="item.key"
              class="border-border bg-muted/50 rounded border p-2"
            >
              <div class="text-foreground text-xs font-medium">
                {{ $t(item.labelKey) }}
              </div>
              <div class="text-muted-foreground mt-1 text-xs">
                {{ $t(item.descKey) }}
              </div>
              <pre
                class="bg-muted text-foreground mt-2 overflow-x-auto rounded p-2 font-mono text-[11px]"
              >{{ item.code }}</pre>
              <div class="mt-2">
                <ElButton
                  size="small"
                  type="primary"
                  plain
                  @click="emit('insert', item.code)"
                >
                  {{ $t('ai-platform.workflow.panels.code.help.snippetInsert') }}
                </ElButton>
              </div>
            </div>
          </div>
        </ScriptEditorDocSection>

        <ScriptEditorDocSection
          :title="$t('ai-platform.workflow.panels.code.help.demosTitle')"
        >
          <div class="space-y-3">
            <div
              v-for="demo in demos"
              :key="demo.key"
              class="border-border bg-muted/50 rounded border p-2"
            >
              <div class="text-foreground text-xs font-medium">
                {{ $t(demo.labelKey) }}
              </div>
              <div class="text-muted-foreground mt-1 text-xs">
                {{ $t(demo.descKey) }}
              </div>
              <div class="mt-2 flex gap-2">
                <ElButton
                  size="small"
                  type="primary"
                  plain
                  @click="emit('applyDemo', demo.code, 'replace')"
                >
                  {{ $t('ai-platform.workflow.panels.code.help.demoReplace') }}
                </ElButton>
                <ElButton
                  size="small"
                  @click="emit('applyDemo', demo.code, 'append')"
                >
                  {{ $t('ai-platform.workflow.panels.code.help.demoAppend') }}
                </ElButton>
              </div>
            </div>
          </div>
        </ScriptEditorDocSection>

        <ScriptEditorDocSection
          :title="$t('ai-platform.workflow.panels.code.help.notesTitle')"
        >
          <ul
            class="text-muted-foreground list-inside list-disc space-y-1 text-xs"
          >
            <li v-for="noteKey in helpNotes" :key="noteKey">
              {{ $t(noteKey) }}
            </li>
          </ul>
        </ScriptEditorDocSection>
      </div>
    </ElScrollbar>
  </div>
</template>
