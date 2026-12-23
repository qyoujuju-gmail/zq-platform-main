<script setup lang="ts">
import type { FdFieldComponentDoc } from '../utils/fdFieldComponentDocs';

import { computed, ref, watch } from 'vue';

import { $t } from '@vben/locales';

import { CopyDocument } from '@element-plus/icons-vue';
import {
  ElAlert,
  ElButton,
  ElDivider,
  ElIcon,
  ElInput,
  ElMessage,
  ElScrollbar,
  ElTable,
  ElTableColumn,
  ElTag,
} from 'element-plus';

import { ZqDrawer } from '#/components/zq-drawer';

import { getCustomBlockThemeDemoDocument } from '../utils/customBlockScriptDemos';
import {
  getThemeDocsCssExample,
  getThemeDocsGradientExample,
  getThemeDocsScriptExample,
} from '../utils/customBlockThemeDocExamples';
import { CUSTOM_BLOCK_THEME_CSS_VAR_GROUPS } from '../utils/customBlockThemeCssVars';
import {
  buildAllFdFieldComponentDocs,
  FD_FIELD_DOC_GROUPS,
  FD_FIELD_RUNTIME_PROP_DOC_ID,
  FD_FIELD_THEME_DOC_ID,
  getRuntimeFieldPropDocFullExample,
  getRuntimeFieldPropDocUpdatedExample,
  RUNTIME_FIELD_PROP_API_ROWS,
} from '../utils/fdFieldComponentDocs';
import { filterCustomPageFdFieldDocs } from '#/components/custom-page-design/customPageScriptHelpContent';
import {
  CUSTOM_PAGE_WIKI_NAV_ITEMS,
  CUSTOM_PAGE_WIKI_OVERVIEW_ID,
  CUSTOM_PAGE_WIKI_PAGE_STATE_ID,
  CUSTOM_PAGE_WIKI_PG_WIDGET_ID,
  CUSTOM_PAGE_WIKI_SCRIPT_API_ID,
  CUSTOM_PAGE_WIKI_SCRIPT_API_ROWS,
  getCustomPageWikiChartLayoutStyle,
  getCustomPageWikiChartLinkageScript,
  getCustomPageWikiOverviewDocumentExample,
  getCustomPageWikiPgWidgetExample,
  getCustomPageWikiTwoColumnExample,
  isCustomPageWikiId,
} from '#/components/custom-page-design/customPageWikiContent';
import { getMaterialCatalogItem } from '../utils/materialComponentCatalog';

const props = defineProps<{
  modelValue: boolean;
  pageMode?: boolean;
}>();

const emit = defineEmits<{
  'update:modelValue': [value: boolean];
  insert: [snippet: string];
}>();

const visible = computed({
  get: () => props.modelValue,
  set: (val) => emit('update:modelValue', val),
});

const allDocs = computed(() => {
  const docs = buildAllFdFieldComponentDocs();
  return props.pageMode ? filterCustomPageFdFieldDocs(docs) : docs;
});
const searchKeyword = ref('');
const activeType = ref(
  props.pageMode ? CUSTOM_PAGE_WIKI_OVERVIEW_ID : allDocs.value[0]?.type || 'input',
);

const isPageWikiDoc = computed(
  () => props.pageMode && isCustomPageWikiId(activeType.value),
);
const isThemeDoc = computed(() => activeType.value === FD_FIELD_THEME_DOC_ID);
const isRuntimePropDoc = computed(
  () => activeType.value === FD_FIELD_RUNTIME_PROP_DOC_ID,
);

const runtimePropUpdatedExample = computed(() =>
  getRuntimeFieldPropDocUpdatedExample(),
);
const runtimePropFullExample = computed(() =>
  getRuntimeFieldPropDocFullExample(),
);
const runtimePropApiRows = RUNTIME_FIELD_PROP_API_ROWS;

const filteredDocs = computed(() => {
  const kw = searchKeyword.value.trim().toLowerCase();
  if (!kw) return allDocs.value;
  return allDocs.value.filter((doc) => {
    const label = $t(doc.labelKey).toLowerCase();
    return doc.type.includes(kw) || label.includes(kw);
  });
});

const showPageWikiNav = computed(() => {
  if (!props.pageMode) return false;
  const kw = searchKeyword.value.trim().toLowerCase();
  if (!kw) return true;
  const keywords = [
    $t('page-manager.customPage.wiki.navGroup').toLowerCase(),
    $t('page-manager.customPage.wiki.overviewNav').toLowerCase(),
    $t('page-manager.customPage.wiki.pgWidgetNav').toLowerCase(),
    $t('page-manager.customPage.wiki.pageStateNav').toLowerCase(),
    $t('page-manager.customPage.wiki.scriptApiNav').toLowerCase(),
    'pg-widget',
    'chart',
    '$page',
    '页面',
  ];
  return keywords.some((item) => item.includes(kw) || kw.includes(item));
});

const filteredPageWikiNav = computed(() => {
  const kw = searchKeyword.value.trim().toLowerCase();
  if (!kw) return CUSTOM_PAGE_WIKI_NAV_ITEMS;
  return CUSTOM_PAGE_WIKI_NAV_ITEMS.filter((item) => {
    const label = $t(item.labelKey).toLowerCase();
    return label.includes(kw) || item.id.includes(kw);
  });
});

const showRuntimePropNav = computed(() => {
  if (props.pageMode) return false;
  const kw = searchKeyword.value.trim().toLowerCase();
  if (!kw) return true;
  const title = $t(
    'form-design.customBlock.unifiedEditor.fdFieldDocs.runtimeFieldProp.navTitle',
  ).toLowerCase();
  const intro = $t(
    'form-design.customBlock.unifiedEditor.fdFieldDocs.runtimeFieldProp.intro',
  ).toLowerCase();
  return (
    title.includes(kw) ||
    intro.includes(kw) ||
    'required'.includes(kw) ||
    'props'.includes(kw) ||
    '必填'.includes(kw)
  );
});

const showThemeNav = computed(() => {
  const kw = searchKeyword.value.trim().toLowerCase();
  if (!kw) return true;
  const title = $t(
    'form-design.customBlock.unifiedEditor.theme.sectionTitle',
  ).toLowerCase();
  const intro = $t(
    'form-design.customBlock.unifiedEditor.theme.docsPage.intro',
  ).toLowerCase();
  return (
    title.includes(kw) ||
    intro.includes(kw) ||
    'theme'.includes(kw) ||
    '主题'.includes(kw) ||
    '明暗'.includes(kw)
  );
});

const groupedDocs = computed(() =>
  FD_FIELD_DOC_GROUPS.map((group) => ({
    ...group,
    items: filteredDocs.value.filter((doc) => doc.group === group.key),
  })).filter((group) => group.items.length > 0),
);

const activeDoc = computed(
  () => allDocs.value.find((doc) => doc.type === activeType.value) || allDocs.value[0],
);

const themeCssVarGroups = CUSTOM_BLOCK_THEME_CSS_VAR_GROUPS;

const themeScriptApiRows = computed(() => [
  {
    name: '$isDark()',
    descKey: 'form-design.customBlock.unifiedEditor.theme.apiIsDark',
  },
  {
    name: '$getColorScheme()',
    descKey: 'form-design.customBlock.unifiedEditor.theme.apiGetColorScheme',
  },
  {
    name: '$onThemeChange(cb)',
    descKey: 'form-design.customBlock.unifiedEditor.theme.apiOnThemeChange',
  },
]);

const themeCssExample = computed(() => getThemeDocsCssExample());

const themeGradientExample = computed(() => getThemeDocsGradientExample());

const themeScriptExample = computed(() => getThemeDocsScriptExample());

const themeFullExample = computed(() => getCustomBlockThemeDemoDocument());

const pageWikiOverviewExample = computed(() => getCustomPageWikiOverviewDocumentExample());
const pageWikiPgWidgetExample = computed(() => getCustomPageWikiPgWidgetExample());
const pageWikiTwoColumnExample = computed(() => getCustomPageWikiTwoColumnExample());
const pageWikiChartLayoutStyle = computed(() => getCustomPageWikiChartLayoutStyle());
const pageWikiChartLinkageScript = computed(() => getCustomPageWikiChartLinkageScript());
const pageWikiScriptApiRows = CUSTOM_PAGE_WIKI_SCRIPT_API_ROWS;

watch(
  () => props.pageMode,
  (pageMode) => {
    activeType.value = pageMode
      ? CUSTOM_PAGE_WIKI_OVERVIEW_ID
      : allDocs.value[0]?.type || 'input';
  },
);

watch(filteredDocs, (list) => {
  if (isThemeDoc.value || isPageWikiDoc.value || isRuntimePropDoc.value) return;
  if (!list.some((doc) => doc.type === activeType.value) && list[0]) {
    activeType.value = list[0].type;
  }
});

watch(showThemeNav, (show) => {
  if (!show && isThemeDoc.value && filteredDocs.value[0]) {
    activeType.value = filteredDocs.value[0].type;
  }
});

watch(showRuntimePropNav, (show) => {
  if (!show && isRuntimePropDoc.value && filteredDocs.value[0]) {
    activeType.value = filteredDocs.value[0].type;
  }
});

function selectType(type: string) {
  activeType.value = type;
}

function resolvePropDescription(row: { descriptionKey?: string; name: string }) {
  if (row.descriptionKey) {
    const text = $t(row.descriptionKey);
    if (text !== row.descriptionKey) return text;
  }
  return row.name;
}

function resolveSchemaDescription(doc: { descriptionKey: string; attr: string }) {
  const text = $t(doc.descriptionKey);
  return text !== doc.descriptionKey ? text : doc.attr;
}

function getExtraConfigRows(doc: FdFieldComponentDoc) {
  const catalog = getMaterialCatalogItem(doc.type);
  if (!catalog) return [];
  const rows: Array<{ name: string; type: string; defaultValue: string }> = [];
  const pushBlock = (name: string, value: unknown) => {
    rows.push({
      name,
      type: 'object',
      defaultValue: JSON.stringify(value, null, 0).slice(0, 120),
    });
  };
  if (catalog.aiOcrConfig) pushBlock('ai-ocr-config', catalog.aiOcrConfig);
  if (catalog.tableSelectorConfig) {
    pushBlock('table-selector-config', catalog.tableSelectorConfig);
  }
  if (catalog.formSelectorConfig) {
    pushBlock('form-selector-config', catalog.formSelectorConfig);
  }
  if (catalog.transferConfig !== undefined) {
    pushBlock('transfer-config', catalog.transferConfig);
  }
  if (catalog.dataSource) pushBlock('data-source', catalog.dataSource);
  if (catalog.options) pushBlock('options', catalog.options);
  return rows;
}

async function copyText(text: string) {
  if (!text?.trim()) return;
  try {
    await navigator.clipboard.writeText(text);
    ElMessage.success(
      $t('form-design.customBlock.unifiedEditor.fdFieldDocs.copySuccess'),
    );
  } catch {
    ElMessage.error($t('form-design.customBlock.unifiedEditor.copyFailed'));
  }
}

async function copyExample() {
  if (!activeDoc.value) return;
  await copyText(activeDoc.value.example);
}

function insertExample() {
  if (!activeDoc.value) return;
  insertText(activeDoc.value.example);
}

function insertThemeFullExample() {
  const doc = themeFullExample.value;
  if (!doc?.trim()) return;
  insertText(doc);
}

function insertText(snippet: string) {
  if (!snippet?.trim()) return;
  emit('insert', snippet.startsWith('\n') ? snippet : `\n${snippet}\n`);
}
</script>

<template>
  <ZqDrawer
    v-model="visible"
    :title="
      pageMode
        ? $t('page-manager.customPage.componentDocsTitle')
        : $t('form-design.customBlock.unifiedEditor.fdFieldDocs.drawerTitle')
    "
    size="72%"
    direction="ltr"
    :show-footer="false"
    :body-padding="false"
    :destroy-on-close="false"
  >
    <div class="fd-field-docs flex h-full min-h-0">
      <!-- 左侧导航 -->
      <aside
        class="fd-field-docs__nav flex w-[240px] shrink-0 flex-col border-r border-[var(--el-border-color-lighter)] bg-[var(--el-fill-color-blank)]"
      >
        <div class="border-b border-[var(--el-border-color-lighter)] p-3">
          <ElInput
            v-model="searchKeyword"
            size="small"
            clearable
            :placeholder="
              $t('form-design.customBlock.unifiedEditor.fdFieldDocs.searchPlaceholder')
            "
          />
        </div>
        <ElScrollbar class="min-h-0 flex-1">
          <div class="p-2">
            <div v-if="pageMode && showPageWikiNav" class="mb-3">
              <div
                class="mb-1 px-2 text-[11px] font-semibold uppercase tracking-wide text-[var(--el-text-color-secondary)]"
              >
                {{ $t('page-manager.customPage.wiki.navGroup') }}
              </div>
              <button
                v-for="item in filteredPageWikiNav"
                :key="item.id"
                type="button"
                class="mb-0.5 flex w-full cursor-pointer items-center gap-2 rounded-md px-2 py-1.5 text-left text-xs transition-colors"
                :class="
                  activeType === item.id
                    ? 'bg-[var(--el-color-primary-light-9)] text-[var(--el-color-primary)]'
                    : 'text-[var(--el-text-color-regular)] hover:bg-[var(--el-fill-color-light)]'
                "
                @click="selectType(item.id)"
              >
                <ElTag size="small" :type="item.tagType" effect="plain" class="shrink-0">
                  {{ $t(item.tagKey) }}
                </ElTag>
                <span class="min-w-0 truncate">{{ $t(item.labelKey) }}</span>
              </button>
            </div>

            <div v-if="showRuntimePropNav" class="mb-3">
              <div
                class="mb-1 px-2 text-[11px] font-semibold uppercase tracking-wide text-[var(--el-text-color-secondary)]"
              >
                {{ $t('form-design.customBlock.unifiedEditor.fdFieldDocs.runtimeFieldProp.navGroup') }}
              </div>
              <button
                type="button"
                class="mb-0.5 flex w-full cursor-pointer items-center gap-2 rounded-md px-2 py-1.5 text-left text-xs transition-colors"
                :class="
                  isRuntimePropDoc
                    ? 'bg-[var(--el-color-primary-light-9)] text-[var(--el-color-primary)]'
                    : 'text-[var(--el-text-color-regular)] hover:bg-[var(--el-fill-color-light)]'
                "
                @click="selectType(FD_FIELD_RUNTIME_PROP_DOC_ID)"
              >
                <ElTag size="small" type="primary" effect="plain" class="shrink-0">
                  {{ $t('form-design.customBlock.unifiedEditor.fdFieldDocs.runtimeFieldProp.navTag') }}
                </ElTag>
                <span class="min-w-0 truncate">
                  {{ $t('form-design.customBlock.unifiedEditor.fdFieldDocs.runtimeFieldProp.navTitle') }}
                </span>
              </button>
            </div>

            <div v-if="showThemeNav" class="mb-3">
              <div
                class="mb-1 px-2 text-[11px] font-semibold uppercase tracking-wide text-[var(--el-text-color-secondary)]"
              >
                {{ $t('form-design.customBlock.unifiedEditor.theme.docsPage.navGroup') }}
              </div>
              <button
                type="button"
                class="mb-0.5 flex w-full cursor-pointer items-center gap-2 rounded-md px-2 py-1.5 text-left text-xs transition-colors"
                :class="
                  isThemeDoc
                    ? 'bg-[var(--el-color-primary-light-9)] text-[var(--el-color-primary)]'
                    : 'text-[var(--el-text-color-regular)] hover:bg-[var(--el-fill-color-light)]'
                "
                @click="selectType(FD_FIELD_THEME_DOC_ID)"
              >
                <ElTag size="small" type="success" effect="plain" class="shrink-0">
                  {{ $t('form-design.customBlock.unifiedEditor.theme.docsPage.navTag') }}
                </ElTag>
                <span class="min-w-0 truncate">
                  {{ $t('form-design.customBlock.unifiedEditor.theme.sectionTitle') }}
                </span>
              </button>
            </div>

            <div v-for="group in groupedDocs" :key="group.key" class="mb-3">
              <div
                class="mb-1 px-2 text-[11px] font-semibold uppercase tracking-wide text-[var(--el-text-color-secondary)]"
              >
                {{ $t(group.labelKey) }}
              </div>
              <button
                v-for="doc in group.items"
                :key="doc.type"
                type="button"
                class="mb-0.5 flex w-full cursor-pointer items-center gap-2 rounded-md px-2 py-1.5 text-left text-xs transition-colors"
                :class="
                  activeType === doc.type
                    ? 'bg-[var(--el-color-primary-light-9)] text-[var(--el-color-primary)]'
                    : 'text-[var(--el-text-color-regular)] hover:bg-[var(--el-fill-color-light)]'
                "
                @click="selectType(doc.type)"
              >
                <code class="shrink-0 rounded bg-[var(--el-fill-color)] px-1 py-0.5 text-[10px]">
                  {{ doc.type }}
                </code>
                <span class="min-w-0 truncate">{{ $t(doc.labelKey) }}</span>
              </button>
            </div>
          </div>
        </ElScrollbar>
      </aside>

      <!-- 右侧：页面 Wiki -->
      <ElScrollbar v-if="isPageWikiDoc" class="min-h-0 min-w-0 flex-1">
        <article class="fd-field-docs__content mx-auto max-w-4xl px-6 py-5">
          <template v-if="activeType === CUSTOM_PAGE_WIKI_OVERVIEW_ID">
            <header class="mb-4">
              <h2 class="text-xl font-semibold text-[var(--el-text-color-primary)]">
                {{ $t('page-manager.customPage.wiki.overviewTitle') }}
              </h2>
              <p class="mt-2 text-sm leading-relaxed text-[var(--el-text-color-secondary)]">
                {{ $t('page-manager.customPage.wiki.overviewIntro') }}
              </p>
            </header>
            <section class="mb-6">
              <h3 class="mb-2 text-base font-semibold">
                {{ $t('page-manager.customPage.helpFormatSection') }}
              </h3>
              <ul class="list-disc space-y-1 pl-5 text-sm text-[var(--el-text-color-regular)]">
                <li>{{ $t('page-manager.customPage.helpFormatTemplate') }}</li>
                <li>{{ $t('page-manager.customPage.helpFormatMounted') }}</li>
                <li>{{ $t('page-manager.customPage.helpFormatUpdated') }}</li>
                <li>{{ $t('page-manager.customPage.helpFormatStyle') }}</li>
              </ul>
            </section>
            <section class="mb-6">
              <h3 class="mb-2 text-base font-semibold">
                {{ $t('page-manager.customPage.wiki.overviewWorkflowTitle') }}
              </h3>
              <ol class="list-decimal space-y-1 pl-5 text-sm text-[var(--el-text-color-regular)]">
                <li>{{ $t('page-manager.customPage.wiki.overviewStep1') }}</li>
                <li>{{ $t('page-manager.customPage.wiki.overviewStep2') }}</li>
                <li>{{ $t('page-manager.customPage.wiki.overviewStep3') }}</li>
                <li>{{ $t('page-manager.customPage.wiki.overviewStep4') }}</li>
              </ol>
            </section>
            <section class="mb-4">
              <h3 class="mb-2 text-base font-semibold">
                {{ $t('page-manager.customPage.wiki.fullExampleTitle') }}
              </h3>
              <div class="relative rounded-lg border border-[var(--el-border-color-lighter)] bg-[var(--el-fill-color-darker)]">
                <pre class="max-h-[420px] overflow-auto p-4 text-xs leading-relaxed"><code>{{ pageWikiOverviewExample }}</code></pre>
                <div class="absolute right-2 top-2 flex gap-1">
                  <ElButton size="small" link @click="copyText(pageWikiOverviewExample)">
                    <ElIcon :size="14"><CopyDocument /></ElIcon>
                  </ElButton>
                  <ElButton size="small" type="primary" plain @click="insertText(pageWikiOverviewExample)">
                    {{ $t('form-design.customBlock.unifiedEditor.fdFieldDocs.insertExample') }}
                  </ElButton>
                </div>
              </div>
            </section>
          </template>

          <template v-else-if="activeType === CUSTOM_PAGE_WIKI_PG_WIDGET_ID">
            <header class="mb-4">
              <h2 class="text-xl font-semibold text-[var(--el-text-color-primary)]">
                {{ $t('page-manager.customPage.wiki.pgWidgetTitle') }}
              </h2>
              <p class="mt-2 text-sm leading-relaxed text-[var(--el-text-color-secondary)]">
                {{ $t('page-manager.customPage.wiki.pgWidgetIntro') }}
              </p>
            </header>
            <section class="mb-6">
              <h3 class="mb-2 text-base font-semibold">{{ $t('page-manager.customPage.wiki.pgWidgetUsageTitle') }}</h3>
              <ul class="list-disc space-y-1 pl-5 text-sm text-[var(--el-text-color-regular)]">
                <li>{{ $t('page-manager.customPage.wiki.pgWidgetTip1') }}</li>
                <li>{{ $t('page-manager.customPage.wiki.pgWidgetTip2') }}</li>
                <li>{{ $t('page-manager.customPage.wiki.pgWidgetTip3') }}</li>
              </ul>
            </section>
            <section class="mb-6">
              <h3 class="mb-2 text-base font-semibold">{{ $t('page-manager.customPage.wiki.pgWidgetSnippetTitle') }}</h3>
              <div class="relative rounded-lg border border-[var(--el-border-color-lighter)] bg-[var(--el-fill-color-darker)]">
                <pre class="overflow-x-auto p-4 text-xs"><code>{{ pageWikiPgWidgetExample }}</code></pre>
                <div class="absolute right-2 top-2 flex gap-1">
                  <ElButton size="small" link @click="copyText(pageWikiPgWidgetExample)">
                    <ElIcon :size="14"><CopyDocument /></ElIcon>
                  </ElButton>
                  <ElButton size="small" type="primary" plain @click="insertText(pageWikiPgWidgetExample)">
                    {{ $t('form-design.customBlock.unifiedEditor.fdFieldDocs.insertExample') }}
                  </ElButton>
                </div>
              </div>
            </section>
            <section class="mb-4">
              <h3 class="mb-2 text-base font-semibold">{{ $t('page-manager.customPage.wiki.twoColumnTitle') }}</h3>
              <p class="mb-2 text-sm text-[var(--el-text-color-secondary)]">
                {{ $t('page-manager.customPage.wiki.twoColumnDesc') }}
              </p>
              <div class="relative rounded-lg border border-[var(--el-border-color-lighter)] bg-[var(--el-fill-color-darker)]">
                <pre class="overflow-x-auto p-4 text-xs"><code>{{ pageWikiTwoColumnExample }}</code></pre>
                <div class="absolute right-2 top-2">
                  <ElButton size="small" link @click="copyText(pageWikiTwoColumnExample)">
                    <ElIcon :size="14"><CopyDocument /></ElIcon>
                  </ElButton>
                </div>
              </div>
              <div class="relative mt-3 rounded-lg border border-[var(--el-border-color-lighter)] bg-[var(--el-fill-color-darker)]">
                <pre class="overflow-x-auto p-4 text-xs"><code>{{ pageWikiChartLayoutStyle }}</code></pre>
                <div class="absolute right-2 top-2">
                  <ElButton
                    size="small"
                    type="primary"
                    plain
                    @click="insertText(`<style>\n${pageWikiChartLayoutStyle}\n</style>`)"
                  >
                    {{ $t('form-design.customBlock.unifiedEditor.fdFieldDocs.insertExample') }}
                  </ElButton>
                </div>
              </div>
            </section>
          </template>

          <template v-else-if="activeType === CUSTOM_PAGE_WIKI_PAGE_STATE_ID">
            <header class="mb-4">
              <h2 class="text-xl font-semibold text-[var(--el-text-color-primary)]">
                {{ $t('page-manager.customPage.wiki.pageStateTitle') }}
              </h2>
              <p class="mt-2 text-sm leading-relaxed text-[var(--el-text-color-secondary)]">
                {{ $t('page-manager.customPage.wiki.pageStateIntro') }}
              </p>
            </header>
            <section class="mb-6">
              <h3 class="mb-2 text-base font-semibold">{{ $t('page-manager.customPage.wiki.pageStateBindingTitle') }}</h3>
              <p class="mb-2 text-sm text-[var(--el-text-color-secondary)]">
                {{ $t('page-manager.customPage.helpParamBinding') }}
              </p>
              <ElAlert type="info" :closable="false" show-icon>
                {{ $t('page-manager.customPage.wiki.pageStateBindingHint') }}
              </ElAlert>
            </section>
            <section class="mb-4">
              <h3 class="mb-2 text-base font-semibold">{{ $t('page-manager.customPage.wiki.pageStateScriptTitle') }}</h3>
              <div class="relative rounded-lg border border-[var(--el-border-color-lighter)] bg-[var(--el-fill-color-darker)]">
                <pre class="overflow-x-auto p-4 text-xs"><code>{{ pageWikiChartLinkageScript }}</code></pre>
                <div class="absolute right-2 top-2 flex gap-1">
                  <ElButton size="small" link @click="copyText(pageWikiChartLinkageScript)">
                    <ElIcon :size="14"><CopyDocument /></ElIcon>
                  </ElButton>
                  <ElButton
                    size="small"
                    type="primary"
                    plain
                    @click="insertText(`<script updated>\n${pageWikiChartLinkageScript}\n${'</' + 'script>'}`)"
                  >
                    {{ $t('form-design.customBlock.unifiedEditor.fdFieldDocs.insertExample') }}
                  </ElButton>
                </div>
              </div>
            </section>
          </template>

          <template v-else-if="activeType === CUSTOM_PAGE_WIKI_SCRIPT_API_ID">
            <header class="mb-4">
              <h2 class="text-xl font-semibold text-[var(--el-text-color-primary)]">
                {{ $t('page-manager.customPage.wiki.scriptApiTitle') }}
              </h2>
              <p class="mt-2 text-sm leading-relaxed text-[var(--el-text-color-secondary)]">
                {{ $t('page-manager.customPage.wiki.scriptApiIntro') }}
              </p>
            </header>
            <ElTable :data="pageWikiScriptApiRows" size="small" border stripe class="w-full">
              <ElTableColumn prop="name" :label="$t('page-manager.customPage.wiki.apiColName')" width="240">
                <template #default="{ row }">
                  <code class="text-xs">{{ row.name }}</code>
                </template>
              </ElTableColumn>
              <ElTableColumn :label="$t('form-design.customBlock.unifiedEditor.fdFieldDocs.colDescription')">
                <template #default="{ row }">
                  {{ $t(row.descKey) }}
                </template>
              </ElTableColumn>
            </ElTable>
            <section class="mt-6">
              <h3 class="mb-2 text-base font-semibold">{{ $t('page-manager.customPage.wiki.scriptApiNoteTitle') }}</h3>
              <ul class="list-disc space-y-1 pl-5 text-sm text-[var(--el-text-color-regular)]">
                <li>{{ $t('page-manager.customPage.wiki.scriptApiNote1') }}</li>
                <li>{{ $t('page-manager.customPage.wiki.scriptApiNote2') }}</li>
                <li>{{ $t('page-manager.customPage.wiki.scriptApiNote3') }}</li>
              </ul>
            </section>
          </template>
        </article>
      </ElScrollbar>

      <!-- 右侧：运行时 props 文档 -->
      <ElScrollbar v-else-if="isRuntimePropDoc" class="min-h-0 min-w-0 flex-1">
        <article class="fd-field-docs__content mx-auto max-w-4xl px-6 py-5">
          <header class="mb-4">
            <div class="mb-2 flex flex-wrap items-center gap-2">
              <h2 class="text-xl font-semibold text-[var(--el-text-color-primary)]">
                {{ $t('form-design.customBlock.unifiedEditor.fdFieldDocs.runtimeFieldProp.title') }}
              </h2>
              <ElTag size="small" type="primary">
                {{ $t('form-design.customBlock.unifiedEditor.fdFieldDocs.runtimeFieldProp.navTag') }}
              </ElTag>
            </div>
            <p class="text-sm leading-relaxed text-[var(--el-text-color-secondary)]">
              {{ $t('form-design.customBlock.unifiedEditor.fdFieldDocs.runtimeFieldProp.intro') }}
            </p>
          </header>

          <section class="mb-6">
            <h3 class="mb-2 text-base font-semibold text-[var(--el-text-color-primary)]">
              {{ $t('form-design.customBlock.unifiedEditor.fdFieldDocs.runtimeFieldProp.howItWorksTitle') }}
            </h3>
            <ul class="list-disc space-y-1 pl-5 text-sm text-[var(--el-text-color-regular)]">
              <li>{{ $t('form-design.customBlock.unifiedEditor.fdFieldDocs.runtimeFieldProp.howItWorksItem1') }}</li>
              <li>{{ $t('form-design.customBlock.unifiedEditor.fdFieldDocs.runtimeFieldProp.howItWorksItem2') }}</li>
              <li>{{ $t('form-design.customBlock.unifiedEditor.fdFieldDocs.runtimeFieldProp.howItWorksItem3') }}</li>
              <li>{{ $t('form-design.customBlock.unifiedEditor.fdFieldDocs.runtimeFieldProp.howItWorksItem4') }}</li>
            </ul>
          </section>

          <section class="mb-6">
            <h3 class="mb-2 text-base font-semibold text-[var(--el-text-color-primary)]">
              {{ $t('form-design.customBlock.unifiedEditor.fdFieldDocs.runtimeFieldProp.apiTitle') }}
            </h3>
            <ElTable
              :data="runtimePropApiRows"
              size="small"
              border
              stripe
              class="w-full"
            >
              <ElTableColumn
                prop="name"
                :label="$t('form-design.customBlock.unifiedEditor.fdFieldDocs.colProp')"
                width="280"
              >
                <template #default="{ row }">
                  <code class="text-xs">{{ row.name }}</code>
                </template>
              </ElTableColumn>
              <ElTableColumn
                :label="$t('form-design.customBlock.unifiedEditor.fdFieldDocs.colDescription')"
              >
                <template #default="{ row }">
                  {{ $t(row.descKey) }}
                </template>
              </ElTableColumn>
            </ElTable>
          </section>

          <section class="mb-6">
            <h3 class="mb-2 text-base font-semibold text-[var(--el-text-color-primary)]">
              {{ $t('form-design.customBlock.unifiedEditor.fdFieldDocs.runtimeFieldProp.exampleTitle') }}
            </h3>
            <p class="mb-3 text-sm text-[var(--el-text-color-secondary)]">
              {{ $t('form-design.customBlock.unifiedEditor.fdFieldDocs.runtimeFieldProp.exampleDesc') }}
            </p>
            <div
              class="relative rounded-lg border border-[var(--el-border-color-lighter)] bg-[var(--el-fill-color-darker)]"
            >
              <pre
                class="overflow-x-auto p-4 text-xs leading-relaxed text-[var(--el-text-color-primary)]"
              ><code>{{ runtimePropFullExample }}</code></pre>
              <div class="absolute right-2 top-2 flex gap-1">
                <ElButton size="small" link @click="copyText(runtimePropFullExample)">
                  <ElIcon :size="14"><CopyDocument /></ElIcon>
                </ElButton>
                <ElButton
                  size="small"
                  type="primary"
                  plain
                  @click="insertText(runtimePropFullExample)"
                >
                  {{ $t('form-design.customBlock.unifiedEditor.fdFieldDocs.insertExample') }}
                </ElButton>
              </div>
            </div>
            <p class="mt-3 text-sm text-[var(--el-text-color-secondary)]">
              {{ $t('form-design.customBlock.unifiedEditor.fdFieldDocs.runtimeFieldProp.updatedOnlyDesc') }}
            </p>
            <div
              class="relative mt-2 rounded-lg border border-[var(--el-border-color-lighter)] bg-[var(--el-fill-color-darker)]"
            >
              <pre
                class="overflow-x-auto p-4 text-xs leading-relaxed text-[var(--el-text-color-primary)]"
              ><code>{{ runtimePropUpdatedExample }}</code></pre>
              <div class="absolute right-2 top-2">
                <ElButton size="small" link @click="copyText(runtimePropUpdatedExample)">
                  <ElIcon :size="14"><CopyDocument /></ElIcon>
                </ElButton>
              </div>
            </div>
          </section>

          <section class="mb-4">
            <h3 class="mb-2 text-base font-semibold text-[var(--el-text-color-primary)]">
              {{ $t('form-design.customBlock.unifiedEditor.fdFieldDocs.runtimeFieldProp.tipsTitle') }}
            </h3>
            <ul class="list-disc space-y-1 pl-5 text-sm text-[var(--el-text-color-regular)]">
              <li>{{ $t('form-design.customBlock.unifiedEditor.fdFieldDocs.runtimeFieldProp.tip1') }}</li>
              <li>{{ $t('form-design.customBlock.unifiedEditor.fdFieldDocs.runtimeFieldProp.tip2') }}</li>
              <li>{{ $t('form-design.customBlock.unifiedEditor.fdFieldDocs.runtimeFieldProp.tip3') }}</li>
              <li>{{ $t('form-design.customBlock.unifiedEditor.fdFieldDocs.runtimeFieldProp.tip4') }}</li>
              <li>{{ $t('form-design.customBlock.unifiedEditor.fdFieldDocs.runtimeFieldProp.tip5') }}</li>
            </ul>
          </section>
        </article>
      </ElScrollbar>

      <!-- 右侧：明暗主题文档 -->
      <ElScrollbar v-else-if="isThemeDoc" class="min-h-0 min-w-0 flex-1">
        <article class="fd-field-docs__content mx-auto max-w-4xl px-6 py-5">
          <header class="mb-4">
            <div class="mb-2 flex flex-wrap items-center gap-2">
              <h2 class="text-xl font-semibold text-[var(--el-text-color-primary)]">
                {{ $t('form-design.customBlock.unifiedEditor.theme.sectionTitle') }}
              </h2>
              <ElTag size="small" type="success">
                {{ $t('form-design.customBlock.unifiedEditor.theme.docsPage.navTag') }}
              </ElTag>
            </div>
            <p class="text-sm leading-relaxed text-[var(--el-text-color-secondary)]">
              {{ $t('form-design.customBlock.unifiedEditor.theme.docsPage.intro') }}
            </p>
          </header>

          <section class="mb-6">
            <h3 class="mb-2 text-base font-semibold text-[var(--el-text-color-primary)]">
              {{ $t('form-design.customBlock.unifiedEditor.theme.docsPage.howItWorksTitle') }}
            </h3>
            <p class="mb-3 text-sm leading-relaxed text-[var(--el-text-color-secondary)]">
              {{ $t('form-design.customBlock.unifiedEditor.theme.docsPage.howItWorksDesc') }}
            </p>
            <ul class="list-disc space-y-1 pl-5 text-sm text-[var(--el-text-color-regular)]">
              <li>{{ $t('form-design.customBlock.unifiedEditor.theme.docsPage.howItWorksItem1') }}</li>
              <li>{{ $t('form-design.customBlock.unifiedEditor.theme.docsPage.howItWorksItem2') }}</li>
              <li>{{ $t('form-design.customBlock.unifiedEditor.theme.docsPage.howItWorksItem3') }}</li>
            </ul>
          </section>

          <section class="mb-6">
            <h3 class="mb-2 text-base font-semibold text-[var(--el-text-color-primary)]">
              {{ $t('form-design.customBlock.unifiedEditor.theme.docsPage.cssTitle') }}
            </h3>
            <p class="mb-3 text-sm leading-relaxed text-[var(--el-text-color-secondary)]">
              {{ $t('form-design.customBlock.unifiedEditor.theme.docsPage.cssDesc') }}
            </p>

            <h4 class="mb-2 text-sm font-semibold text-[var(--el-text-color-primary)]">
              {{ $t('form-design.customBlock.unifiedEditor.theme.docsPage.cssVarsTitle') }}
            </h4>
            <p class="mb-3 text-xs text-[var(--el-text-color-secondary)]">
              {{ $t('form-design.customBlock.unifiedEditor.theme.docsPage.cssVarsHint') }}
            </p>
            <div
              v-for="group in themeCssVarGroups"
              :key="group.titleKey"
              class="mb-4"
            >
              <div
                class="mb-1.5 text-xs font-medium text-[var(--el-text-color-regular)]"
              >
                {{ $t(group.titleKey) }}
              </div>
              <ElTable
                :data="group.vars"
                size="small"
                border
                stripe
                class="w-full"
              >
                <ElTableColumn
                  prop="name"
                  :label="$t('form-design.customBlock.unifiedEditor.theme.docsPage.colVarName')"
                  width="240"
                >
                  <template #default="{ row }">
                    <code class="text-xs">{{ row.name }}</code>
                  </template>
                </ElTableColumn>
                <ElTableColumn
                  :label="$t('form-design.customBlock.unifiedEditor.fdFieldDocs.colDescription')"
                >
                  <template #default="{ row }">
                    {{ $t(row.descKey) }}
                  </template>
                </ElTableColumn>
              </ElTable>
            </div>

            <h4 class="mb-2 mt-6 text-sm font-semibold text-[var(--el-text-color-primary)]">
              {{ $t('form-design.customBlock.unifiedEditor.theme.docsPage.gradientTitle') }}
            </h4>
            <p class="mb-3 text-sm leading-relaxed text-[var(--el-text-color-secondary)]">
              {{ $t('form-design.customBlock.unifiedEditor.theme.docsPage.gradientDesc') }}
            </p>
            <div
              class="relative rounded-lg border border-[var(--el-border-color-lighter)] bg-[var(--el-fill-color-darker)]"
            >
              <pre
                class="overflow-x-auto p-4 text-xs leading-relaxed text-[var(--el-text-color-primary)]"
              ><code>{{ themeGradientExample }}</code></pre>
              <div class="absolute right-2 top-2">
                <ElButton size="small" link @click="copyText(themeGradientExample)">
                  <ElIcon :size="14"><CopyDocument /></ElIcon>
                </ElButton>
              </div>
            </div>

            <h4 class="mb-2 text-sm font-semibold text-[var(--el-text-color-primary)]">
              {{ $t('form-design.customBlock.unifiedEditor.theme.docsPage.cssSelectorTitle') }}
            </h4>
            <p class="mb-3 text-sm text-[var(--el-text-color-secondary)]">
              {{ $t('form-design.customBlock.unifiedEditor.theme.ruleDarkSelectorDesc') }}
            </p>
            <div
              class="relative rounded-lg border border-[var(--el-border-color-lighter)] bg-[var(--el-fill-color-darker)]"
            >
              <pre
                class="overflow-x-auto p-4 text-xs leading-relaxed text-[var(--el-text-color-primary)]"
              ><code>{{ themeCssExample }}</code></pre>
              <div class="absolute right-2 top-2">
                <ElButton size="small" link @click="copyText(themeCssExample)">
                  <ElIcon :size="14"><CopyDocument /></ElIcon>
                </ElButton>
              </div>
            </div>
          </section>

          <ElDivider />

          <section class="mb-6">
            <h3 class="mb-2 text-base font-semibold text-[var(--el-text-color-primary)]">
              {{ $t('form-design.customBlock.unifiedEditor.theme.docsPage.scriptTitle') }}
            </h3>
            <p class="mb-3 text-sm leading-relaxed text-[var(--el-text-color-secondary)]">
              {{ $t('form-design.customBlock.unifiedEditor.theme.docsPage.scriptDesc') }}
            </p>
            <ElTable
              :data="themeScriptApiRows"
              size="small"
              border
              stripe
              class="mb-4 w-full"
            >
              <ElTableColumn
                prop="name"
                :label="$t('form-design.customBlock.unifiedEditor.theme.docsPage.colApiName')"
                width="200"
              >
                <template #default="{ row }">
                  <code class="text-xs">{{ row.name }}</code>
                </template>
              </ElTableColumn>
              <ElTableColumn
                :label="$t('form-design.customBlock.unifiedEditor.fdFieldDocs.colDescription')"
              >
                <template #default="{ row }">
                  {{ $t(row.descKey) }}
                </template>
              </ElTableColumn>
            </ElTable>
            <div
              class="relative rounded-lg border border-[var(--el-border-color-lighter)] bg-[var(--el-fill-color-darker)]"
            >
              <pre
                class="overflow-x-auto p-4 text-xs leading-relaxed text-[var(--el-text-color-primary)]"
              ><code>{{ themeScriptExample }}</code></pre>
              <div class="absolute right-2 top-2">
                <ElButton size="small" link @click="copyText(themeScriptExample)">
                  <ElIcon :size="14"><CopyDocument /></ElIcon>
                </ElButton>
              </div>
            </div>
          </section>

          <section class="mb-6">
            <h3 class="mb-2 text-base font-semibold text-[var(--el-text-color-primary)]">
              {{ $t('form-design.customBlock.unifiedEditor.theme.docsPage.fullExampleTitle') }}
            </h3>
            <p class="mb-3 text-sm text-[var(--el-text-color-secondary)]">
              {{ $t('form-design.customBlock.unifiedEditor.demos.themeAware.desc') }}
            </p>
            <div
              class="relative rounded-lg border border-[var(--el-border-color-lighter)] bg-[var(--el-fill-color-darker)]"
            >
              <pre
                class="max-h-[360px] overflow-auto p-4 text-xs leading-relaxed text-[var(--el-text-color-primary)]"
              ><code>{{ themeFullExample }}</code></pre>
              <div class="absolute right-2 top-2 flex gap-1">
                <ElButton size="small" link @click="copyText(themeFullExample)">
                  <ElIcon :size="14"><CopyDocument /></ElIcon>
                </ElButton>
                <ElButton size="small" type="primary" plain @click="insertThemeFullExample">
                  {{ $t('form-design.customBlock.unifiedEditor.fdFieldDocs.insertExample') }}
                </ElButton>
              </div>
            </div>
          </section>

          <section class="mb-4">
            <h3 class="mb-2 text-base font-semibold text-[var(--el-text-color-primary)]">
              {{ $t('form-design.customBlock.unifiedEditor.theme.docsPage.tipsTitle') }}
            </h3>
            <ul class="list-disc space-y-1 pl-5 text-sm text-[var(--el-text-color-regular)]">
              <li>{{ $t('form-design.customBlock.unifiedEditor.theme.docsPage.tip1') }}</li>
              <li>{{ $t('form-design.customBlock.unifiedEditor.theme.docsPage.tip2') }}</li>
              <li>{{ $t('form-design.customBlock.unifiedEditor.theme.docsPage.tip3') }}</li>
              <li>{{ $t('form-design.customBlock.unifiedEditor.theme.docsPage.tip4') }}</li>
              <li>{{ $t('form-design.customBlock.unifiedEditor.theme.docsPage.tip5') }}</li>
            </ul>
          </section>
        </article>
      </ElScrollbar>

      <!-- 右侧：组件文档 -->
      <ElScrollbar v-else-if="activeDoc" class="min-h-0 min-w-0 flex-1">
        <article class="fd-field-docs__content mx-auto max-w-4xl px-6 py-5">
          <header class="mb-4">
            <div class="mb-2 flex flex-wrap items-center gap-2">
              <h2 class="text-xl font-semibold text-[var(--el-text-color-primary)]">
                {{ $t(activeDoc.labelKey) }}
              </h2>
              <ElTag size="small" type="info">{{ activeDoc.type }}</ElTag>
              <ElTag v-if="activeDoc.isContainer" size="small" type="warning">
                {{ $t('form-design.customBlock.unifiedEditor.fdFieldDocs.containerTag') }}
              </ElTag>
            </div>
            <p class="text-sm leading-relaxed text-[var(--el-text-color-secondary)]">
              {{
                pageMode
                  ? $t('page-manager.customPage.componentDocsIntro')
                  : $t('form-design.customBlock.unifiedEditor.fdFieldDocs.intro')
              }}
              <template v-if="!activeDoc.needsField">
                {{ $t('form-design.customBlock.unifiedEditor.fdFieldDocs.noFieldHint') }}
              </template>
            </p>
          </header>

          <!-- 基础用法 -->
          <section class="mb-6">
            <h3 class="mb-2 text-base font-semibold text-[var(--el-text-color-primary)]">
              {{ $t('form-design.customBlock.unifiedEditor.fdFieldDocs.basicUsage') }}
            </h3>
            <div
              class="relative rounded-lg border border-[var(--el-border-color-lighter)] bg-[var(--el-fill-color-darker)]"
            >
              <pre
                class="overflow-x-auto p-4 text-xs leading-relaxed text-[var(--el-text-color-primary)]"
              ><code>{{ activeDoc.example }}</code></pre>
              <div class="absolute right-2 top-2 flex gap-1">
                <ElButton size="small" link @click="copyExample">
                  <ElIcon :size="14"><CopyDocument /></ElIcon>
                </ElButton>
                <ElButton size="small" type="primary" plain @click="insertExample">
                  {{ $t('form-design.customBlock.unifiedEditor.fdFieldDocs.insertExample') }}
                </ElButton>
              </div>
            </div>
            <p class="mt-2 text-xs text-[var(--el-text-color-secondary)]">
              {{ $t('form-design.customBlock.unifiedEditor.fdFieldDocs.closingTagTip') }}
            </p>
          </section>

          <!-- 容器嵌套 -->
          <section v-if="activeDoc.containerSyntaxKey" class="mb-6">
            <h3 class="mb-2 text-base font-semibold">
              {{ $t('form-design.customBlock.unifiedEditor.fdFieldDocs.containerSection') }}
            </h3>
            <ElAlert type="info" :closable="false" show-icon>
              <template #title>
                {{ $t(activeDoc.containerSyntaxKey) }}
              </template>
            </ElAlert>
          </section>

          <!-- fd-field 顶层属性 -->
          <section class="mb-6">
            <h3 class="mb-2 text-base font-semibold">
              {{ $t('form-design.customBlock.unifiedEditor.fdFieldDocs.topLevelAttrs') }}
            </h3>
            <ElTable
              :data="activeDoc.topLevelAttrs"
              size="small"
              border
              stripe
              class="w-full"
            >
              <ElTableColumn
                prop="attr"
                :label="$t('form-design.customBlock.unifiedEditor.fdFieldDocs.colAttr')"
                width="160"
              >
                <template #default="{ row }">
                  <code class="text-xs">{{ row.attr }}</code>
                </template>
              </ElTableColumn>
              <ElTableColumn
                prop="schemaKey"
                :label="$t('form-design.customBlock.unifiedEditor.fdFieldDocs.colSchemaKey')"
                width="140"
              />
              <ElTableColumn
                :label="$t('form-design.customBlock.unifiedEditor.fdFieldDocs.colDescription')"
              >
                <template #default="{ row }">
                  {{ resolveSchemaDescription(row) }}
                </template>
              </ElTableColumn>
            </ElTable>
          </section>

          <ElDivider />

          <!-- props 属性（与属性面板一致） -->
          <section class="mb-6">
            <h3 class="mb-2 text-base font-semibold">
              {{ $t('form-design.customBlock.unifiedEditor.fdFieldDocs.propsSection') }}
            </h3>
            <p class="mb-3 text-xs text-[var(--el-text-color-secondary)]">
              {{ $t('form-design.customBlock.unifiedEditor.fdFieldDocs.propsHint') }}
            </p>
            <ElTable
              :data="activeDoc.props"
              size="small"
              border
              stripe
              class="w-full"
            >
              <ElTableColumn
                prop="name"
                :label="$t('form-design.customBlock.unifiedEditor.fdFieldDocs.colProp')"
                width="180"
              >
                <template #default="{ row }">
                  <code class="text-xs">{{ row.name }}</code>
                </template>
              </ElTableColumn>
              <ElTableColumn
                prop="type"
                :label="$t('form-design.customBlock.unifiedEditor.fdFieldDocs.colType')"
                width="90"
              />
              <ElTableColumn
                prop="defaultValue"
                :label="$t('form-design.customBlock.unifiedEditor.fdFieldDocs.colDefault')"
                min-width="160"
              >
                <template #default="{ row }">
                  <code class="break-all text-xs">{{ row.defaultValue }}</code>
                </template>
              </ElTableColumn>
              <ElTableColumn
                :label="$t('form-design.customBlock.unifiedEditor.fdFieldDocs.colDescription')"
                min-width="160"
              >
                <template #default="{ row }">
                  {{ resolvePropDescription(row) }}
                </template>
              </ElTableColumn>
            </ElTable>
          </section>

          <!-- 扩展 JSON 配置块 -->
          <section v-if="getExtraConfigRows(activeDoc).length" class="mb-6">
            <h3 class="mb-2 text-base font-semibold">
              {{ $t('form-design.customBlock.unifiedEditor.fdFieldDocs.extraConfigSection') }}
            </h3>
            <ElTable
              :data="getExtraConfigRows(activeDoc)"
              size="small"
              border
              stripe
              class="w-full"
            >
              <ElTableColumn prop="name" :label="'JSON 属性'" width="200">
                <template #default="{ row }">
                  <code class="text-xs">{{ row.name }}</code>
                </template>
              </ElTableColumn>
              <ElTableColumn prop="type" label="Type" width="90" />
              <ElTableColumn prop="defaultValue" label="Default">
                <template #default="{ row }">
                  <code class="break-all text-xs">{{ row.defaultValue }}</code>
                </template>
              </ElTableColumn>
            </ElTable>
          </section>

          <!-- 校验说明（页面模式省略表单校验细节） -->
          <section v-if="!pageMode" class="mb-4">
            <h3 class="mb-2 text-base font-semibold">
              {{ $t('form-design.customBlock.unifiedEditor.fdFieldDocs.validationSection') }}
            </h3>
            <ul class="list-disc space-y-1 pl-5 text-sm text-[var(--el-text-color-regular)]">
              <li>{{ $t('form-design.customBlock.unifiedEditor.fdFieldDocs.validationRegList') }}</li>
              <li>{{ $t('form-design.customBlock.unifiedEditor.fdFieldDocs.validationRules') }}</li>
              <li>{{ $t('form-design.customBlock.unifiedEditor.fdFieldDocs.validationRequired') }}</li>
              <li>{{ $t('form-design.customBlock.unifiedEditor.fdFieldDocs.validationRuntimeRequired') }}</li>
              <li>{{ $t('form-design.customBlock.unifiedEditor.fdFieldDocs.validationOptions') }}</li>
            </ul>
          </section>
        </article>
      </ElScrollbar>
    </div>
  </ZqDrawer>
</template>

<style scoped>
.fd-field-docs {
  min-height: 70vh;
  height: 100%;
}

:deep(.fd-field-docs__content h3) {
  scroll-margin-top: 12px;
}
</style>
