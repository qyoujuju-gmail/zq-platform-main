<script setup lang="ts">
import { computed } from 'vue';

import { $t } from '@vben/locales';

import { ElButton, ElScrollbar, ElTag, ElTooltip } from 'element-plus';

import { getCustomPageChartDemos } from '#/components/custom-page-design/customPageChartDemos';
import {
  buildChartLinkageUpdatedScript,
  buildPgWidgetSnippet,
} from '#/components/custom-page-design/customPageWidgetUtils';
import ScriptEditorDocItems from '#/components/form-design/components/ScriptEditorDocItems.vue';
import ScriptEditorDocSection from '#/components/form-design/components/ScriptEditorDocSection.vue';
import {
  getCustomPageApiDocs,
  getCustomPageFdFieldTypeGroups,
  getCustomPageFdFieldSkeleton,
  getCustomPageScriptExamples,
  getCustomPageScriptSnippets,
} from './customPageScriptHelpContent';

const props = withDefaults(
  defineProps<{
    pageWidgets?: Array<{ id: string; type: string; title?: string }>;
  }>(),
  {
    pageWidgets: () => [],
  },
);

const emit = defineEmits<{
  insert: [snippet: string];
  applyDemo: [document: string, mode: 'append' | 'replace'];
}>();

const fdFieldTypeGroups = getCustomPageFdFieldTypeGroups();
const apiDocs = computed(() => getCustomPageApiDocs());
const snippets = computed(() => getCustomPageScriptSnippets());
const scriptExamples = computed(() => getCustomPageScriptExamples());
const pageChartDemos = computed(() => getCustomPageChartDemos());

const pageApiDocItems = computed(() => [
  {
    name: '$page / $getPageState / $setPageState',
    desc: $t('page-manager.customPage.helpPageState'),
  },
  {
    name: '<pg-widget widget-id="...">',
    desc: $t('page-manager.customPage.helpPgWidget'),
  },
  {
    name: 'paramBindings.globalKey',
    desc: $t('page-manager.customPage.helpParamBinding'),
  },
  {
    name: '$refreshWidget(id)',
    desc: $t('page-manager.customPage.helpRefreshWidget'),
  },
]);

const pageWidgetDocItems = computed(() =>
  props.pageWidgets.map((item) => ({
    name: item.id,
    desc: `${item.title || item.type} (${item.type})`,
  })),
);

function insertSnippet(snippet: string) {
  emit('insert', snippet);
}

function insertFdFieldSkeleton(type: string) {
  insertSnippet(`\n${getCustomPageFdFieldSkeleton(type)}\n`);
}

function insertFdIconSnippet(icon = 'lucide:bar-chart-2') {
  insertSnippet(`\n<fd-icon icon="${icon}" class="size-5"></fd-icon>\n`);
}

function insertPgWidgetSnippet() {
  const id = props.pageWidgets[0]?.id || 'widget_id_1';
  insertSnippet(`\n${buildPgWidgetSnippet(id)}\n`);
}

function insertChartLinkageScript() {
  const scriptClose = '</' + 'script>';
  insertSnippet(`\n<script updated>\n${buildChartLinkageUpdatedScript()}\n${scriptClose}\n`);
}

function applyPageChartDemo(document: string, mode: 'append' | 'replace') {
  emit('applyDemo', document, mode);
}
</script>

<template>
  <ElScrollbar class="h-full flex-1">
    <div class="p-3">
      <ScriptEditorDocSection
        :title="$t('page-manager.customPage.helpSectionTitle')"
      >
        <ScriptEditorDocItems :items="pageApiDocItems" />
        <div v-if="pageWidgetDocItems.length" class="mt-2">
          <ScriptEditorDocItems :items="pageWidgetDocItems" />
        </div>
        <div class="mt-2 flex flex-wrap gap-1">
          <ElButton size="small" type="primary" @click="insertPgWidgetSnippet">
            {{ $t('page-manager.customPage.insertPgWidgetSnippet') }}
          </ElButton>
          <ElButton size="small" @click="insertChartLinkageScript">
            {{ $t('page-manager.customPage.insertChartLinkageScript') }}
          </ElButton>
        </div>
      </ScriptEditorDocSection>

      <ScriptEditorDocSection
        :title="$t('page-manager.customPage.chartDemoSectionTitle')"
        class="mt-3"
      >
        <div class="space-y-2">
          <div
            v-for="demo in pageChartDemos"
            :key="demo.key"
            class="rounded border border-[var(--el-border-color-lighter)] p-2"
          >
            <div class="text-xs font-medium">{{ $t(demo.labelKey) }}</div>
            <div class="mt-0.5 text-xs text-[var(--el-text-color-secondary)]">
              {{ $t(demo.descKey) }}
            </div>
            <div class="mt-2 flex flex-wrap gap-1">
              <ElButton
                size="small"
                type="primary"
                @click="
                  applyPageChartDemo(
                    demo.buildDocument(pageWidgets.map((w) => w.id)),
                    'replace',
                  )
                "
              >
                {{ $t('form-design.customBlock.unifiedEditor.useDemo') }}
              </ElButton>
              <ElButton
                size="small"
                @click="
                  applyPageChartDemo(
                    demo.buildDocument(pageWidgets.map((w) => w.id)),
                    'append',
                  )
                "
              >
                {{ $t('form-design.customBlock.unifiedEditor.appendDemo') }}
              </ElButton>
            </div>
          </div>
        </div>
      </ScriptEditorDocSection>

      <ScriptEditorDocSection
        :title="$t('page-manager.customPage.helpFdFieldSection')"
        class="mt-3"
      >
        <p class="mb-2 text-xs text-[var(--el-text-color-secondary)]">
          {{ $t('page-manager.customPage.helpFdFieldDesc') }}
        </p>
        <div
          v-for="group in fdFieldTypeGroups"
          :key="group.key"
          class="fd-field-type-group mb-2 pl-3"
        >
          <div class="mb-1 text-[11px] font-medium text-[var(--el-text-color-regular)]">
            {{
              $t(
                `form-design.customBlock.unifiedEditor.fdField.type${group.key.charAt(0).toUpperCase()}${group.key.slice(1)}`,
              )
            }}
          </div>
          <div class="flex flex-wrap gap-1 pl-2">
            <ElTag
              v-for="t in group.types"
              :key="t"
              class="cursor-pointer"
              size="small"
              @click="insertFdFieldSkeleton(t)"
            >
              {{ t }}
            </ElTag>
          </div>
        </div>
      </ScriptEditorDocSection>

      <ScriptEditorDocSection
        :title="$t('form-design.customBlock.unifiedEditor.fdIcon.sectionTitle')"
        class="mt-3"
      >
        <div class="mb-2 flex flex-wrap gap-1">
          <ElTag size="small" class="cursor-pointer" @click="insertFdIconSnippet('lucide:bar-chart-2')">
            chart
          </ElTag>
          <ElTag size="small" class="cursor-pointer" @click="insertFdIconSnippet('lucide:home')">
            home
          </ElTag>
          <ElTag size="small" class="cursor-pointer" @click="insertFdIconSnippet('lucide:user')">
            user
          </ElTag>
          <ElTag size="small" class="cursor-pointer" @click="insertFdIconSnippet('lucide:settings')">
            settings
          </ElTag>
        </div>
      </ScriptEditorDocSection>

      <ScriptEditorDocSection
        :title="$t('form-design.customBlock.unifiedEditor.sectionSnippets')"
        class="mt-3"
      >
        <div class="flex flex-wrap gap-1">
          <ElTooltip
            v-for="snippet in snippets"
            :key="snippet.key"
            :content="$t('form-design.customBlock.unifiedEditor.insertSnippetTip')"
            placement="top"
          >
            <ElTag
              class="cursor-pointer"
              size="small"
              @click="insertSnippet(`\n${snippet.code}\n`)"
            >
              {{ $t(snippet.labelKey) }}
            </ElTag>
          </ElTooltip>
        </div>
      </ScriptEditorDocSection>

      <ScriptEditorDocSection
        :title="$t('form-design.customBlock.unifiedEditor.sectionExamples')"
        class="mt-3"
      >
        <div class="space-y-2">
          <div
            v-for="item in scriptExamples"
            :key="item.name"
            class="rounded bg-[var(--el-fill-color-light)] px-2 py-1.5"
          >
            <div class="flex items-center justify-between gap-2">
              <div class="text-xs font-medium text-[var(--el-text-color-primary)]">
                {{ item.name }}
              </div>
              <ElButton link size="small" type="primary" @click="insertSnippet(`\n${item.desc}\n`)">
                {{ $t('form-design.customBlock.unifiedEditor.insertSnippet') }}
              </ElButton>
            </div>
            <div class="mt-0.5 whitespace-pre-wrap font-mono text-xs text-[var(--el-text-color-secondary)]">
              {{ item.desc }}
            </div>
          </div>
        </div>
      </ScriptEditorDocSection>

      <ScriptEditorDocSection
        v-for="section in apiDocs"
        :key="section.title"
        :title="section.title"
        class="mt-3"
      >
        <ScriptEditorDocItems :items="section.items" />
      </ScriptEditorDocSection>
    </div>
  </ElScrollbar>
</template>
