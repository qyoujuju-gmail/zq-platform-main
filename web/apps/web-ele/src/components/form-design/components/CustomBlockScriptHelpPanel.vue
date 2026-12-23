<script setup lang="ts">
import { computed } from 'vue';

import { $t } from '@vben/locales';

import { ElButton, ElScrollbar, ElTag, ElTooltip } from 'element-plus';

import {
  getDataSourceApiDocsSection,
  getElMessageApiDocsSection,
  getElMessageBoxApiDocsSection,
  getRequestApiDocsSection,
  getWorkflowApiDocsSection,
} from '../utils/scriptRuntimeHelpers';
import {
  getCustomBlockScriptDemos,
  getCustomBlockScriptSnippets,
} from '../utils/customBlockScriptDemos';
import { flattenCustomBlockThemeCssVars } from '../utils/customBlockThemeCssVars';
import { getThemeDocsGradientExample } from '../utils/customBlockThemeDocExamples';
import { getDefaultCustomBlockScriptDocument } from '../utils/customBlockScriptDocument';
import {
  FD_FIELD_TYPE_GROUPS,
  getFdFieldSkeleton,
} from '../utils/fdFieldSnippets';
import { getScriptIconApiDocsSection } from '../utils/scriptIconHelpers';
import {
  buildFieldControlScriptApiItems,
  buildFieldPropScriptApiItems,
} from '../utils/jsScriptHelpBuilders';
import { getRuntimeFieldPropDocUpdatedExample } from '../utils/fdFieldComponentDocs';
import ScriptEditorDocItems from './ScriptEditorDocItems.vue';
import ScriptEditorDocSection from './ScriptEditorDocSection.vue';

export interface CustomBlockScriptFieldInfo {
  field: string;
  label: string;
  type?: string;
  group?: string;
  insertCode?: string;
}

const props = withDefaults(
  defineProps<{
    fields?: CustomBlockScriptFieldInfo[];
  }>(),
  {
    fields: () => [],
  },
);

const emit = defineEmits<{
  insert: [snippet: string];
  applyDemo: [document: string, mode: 'append' | 'replace'];
}>();

const demos = computed(() => getCustomBlockScriptDemos());
const snippets = computed(() => getCustomBlockScriptSnippets());
const fdFieldTypeGroups = FD_FIELD_TYPE_GROUPS;
const fieldPropApiItems = buildFieldPropScriptApiItems('buttonScript');
const dynamicRequiredExample = getRuntimeFieldPropDocUpdatedExample();

function insertFdFieldSkeleton(type: string) {
  emit('insert', `\n${getFdFieldSkeleton(type)}\n`);
}

function insertFdIconSnippet(icon = 'lucide:graduation-cap') {
  emit(
    'insert',
    `\n<fd-icon icon="${icon}" class="size-5"></fd-icon>\n`,
  );
}

function insertRenderIconSnippet() {
  emit(
    'insert',
    `\nconst iconHtml = await $renderIcon('lucide:check', { size: 20, color: '#67c23a' });\nconst badge = $container.querySelector('.badge');\nif (badge) badge.innerHTML = iconHtml;\n`,
  );
}

const scriptExamples = computed(() => [
  {
    name: $t('form-design.customBlock.unifiedEditor.exBindClick'),
    desc: `$container.addEventListener('click', async (e) => {
  const btn = e.target.closest('[data-action="approve"]');
  if (!btn) return;
  $setValue('status', '已审核');
  ElMessage.success('审核成功');
});`,
    isCode: true,
  },
  {
    name: $t('form-design.customBlock.unifiedEditor.exUpdateDom'),
    desc: `const el = $container.querySelector('.total');
if (el) {
  const total = (Number(model.amount) || 0) * (Number(model.qty) || 1);
  el.textContent = '合计：' + total.toFixed(2);
}`,
    isCode: true,
  },
  {
    name: $t('form-design.customBlock.unifiedEditor.exConfirm'),
    desc: `await ElMessageBox.confirm('确认提交？', '提示', { type: 'warning' });
$setValue('status', '已提交');
ElMessage.success('提交成功');`,
    isCode: true,
  },
  {
    name: $t('form-design.customBlock.unifiedEditor.exDataSource'),
    desc: `const rows = await $runDataSource('product_list', {
  category_id: model.category_id,
});
$clearSubTable('items');
(rows || []).forEach((row) => {
  $addRow('items', { name: row.name, price: row.price });
});`,
    isCode: true,
  },
  {
    name: $t('form-design.customBlock.unifiedEditor.exRequest'),
    desc: `const res = await $request.get('/api/online_dev/form-data/order_form/list', {
  params: { customer_id: model.customer_id, page: 1, page_size: 10 },
});
if (res?.items?.length) {
  $setValue('order_name', res.items[0].name);
}`,
    isCode: true,
  },
  {
    name: $t('form-design.customBlock.unifiedEditor.exFieldControl'),
    desc: `$show('approve_section');
$disable('amount');
$hide('draft_tip');`,
    isCode: true,
  },
  {
    name: $t('form-design.customBlock.unifiedEditor.exDynamicRequired'),
    desc: `$setRequired('gender', model.type === 'person');
// 或：$setFieldProp('gender', 'placeholder', '请输入性别');`,
    isCode: true,
  },
]);

const fieldGroups = computed(() => {
  const groups: Array<{ fields: CustomBlockScriptFieldInfo[]; group: string }> =
    [];
  const map = new Map<string, CustomBlockScriptFieldInfo[]>();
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

const formatDocs = computed(() => [
  {
    title: $t('form-design.customBlock.unifiedEditor.sectionFormat'),
    items: [
      {
        name: '<template>',
        desc: $t('form-design.customBlock.unifiedEditor.formatTemplateDesc'),
        isCode: true,
      },
      {
        name: '<script mounted>',
        desc: $t('form-design.customBlock.unifiedEditor.formatMountedDesc'),
        isCode: true,
      },
      {
        name: '<script updated>',
        desc: $t('form-design.customBlock.unifiedEditor.formatUpdatedDesc'),
        isCode: true,
      },
      {
        name: '<script unmounted>',
        desc: $t('form-design.customBlock.unifiedEditor.formatUnmountedDesc'),
        isCode: true,
      },
      {
        name: '<style>',
        desc: $t('form-design.customBlock.unifiedEditor.formatStyleDesc'),
        isCode: true,
      },
    ],
  },
]);

const themeDocs = computed(() => {
  const cssVarItems = flattenCustomBlockThemeCssVars().map((item) => ({
    name: item.name,
    desc: $t(item.descKey),
  }));
  return [
    {
      title: $t('form-design.customBlock.unifiedEditor.theme.sectionTitle'),
      items: [
        {
          name: $t('form-design.customBlock.unifiedEditor.theme.overviewTitle'),
          desc: $t('form-design.customBlock.unifiedEditor.theme.overview'),
        },
        {
          name: $t('form-design.customBlock.unifiedEditor.theme.ruleCssVars'),
          desc: $t('form-design.customBlock.unifiedEditor.theme.ruleCssVarsDesc'),
        },
        {
          name: $t('form-design.customBlock.unifiedEditor.theme.ruleDarkSelector'),
          desc: $t(
            'form-design.customBlock.unifiedEditor.theme.ruleDarkSelectorDesc',
          ),
          isCode: true,
        },
        {
          name: $t('form-design.customBlock.unifiedEditor.theme.ruleGradient'),
          desc: $t('form-design.customBlock.unifiedEditor.theme.ruleGradientDesc'),
        },
        {
          name: $t('form-design.customBlock.unifiedEditor.theme.docsPage.gradientTitle'),
          desc: getThemeDocsGradientExample(),
          isCode: true,
        },
        {
          name: '$isDark()',
          desc: $t('form-design.customBlock.unifiedEditor.theme.apiIsDark'),
          isCode: true,
        },
        {
          name: '$getColorScheme()',
          desc: $t('form-design.customBlock.unifiedEditor.theme.apiGetColorScheme'),
          isCode: true,
        },
        {
          name: '$onThemeChange(cb)',
          desc: $t('form-design.customBlock.unifiedEditor.theme.apiOnThemeChange'),
          isCode: true,
        },
        {
          name: 'data-color-scheme',
          desc: $t('form-design.customBlock.unifiedEditor.theme.hostAttrDesc'),
          isCode: true,
        },
      ],
    },
    {
      title: $t('form-design.customBlock.unifiedEditor.theme.docsPage.cssVarsTitle'),
      items: cssVarItems,
    },
  ];
});

const iconApiDocsSection = getScriptIconApiDocsSection();

const apiDocs = computed(() => [
  ...formatDocs.value,
  ...themeDocs.value,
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
        name: '$container',
        desc: $t('form-design.customBlock.scriptEditor.varContainerDesc'),
      },
    ],
  },
  {
    title: $t('form-design.customBlock.scriptEditor.sectionTemplate'),
    items: [
      {
        name: '{{ model.field }}',
        desc: $t('form-design.customBlock.scriptEditor.templateModelDesc'),
      },
      {
        name: '{{ $root.field }}',
        desc: $t('form-design.customBlock.scriptEditor.templateRootDesc'),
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
        name: '$getValue(field)',
        desc: $t('form-design.buttonScript.methodGetValue'),
      },
      {
        name: '$container.querySelector(...)',
        desc: $t('form-design.customBlock.scriptEditor.methodContainerDesc'),
      },
      ...buildFieldControlScriptApiItems('buttonScript'),
      ...buildFieldPropScriptApiItems('buttonScript'),
      {
        name: '$runDataSource(code, params?)',
        desc: $t('form-design.buttonScript.methodRunDataSource'),
      },
      {
        name: '$runWorkflow(workflowIdOrCode, inputs?)',
        desc: $t('form-design.buttonScript.methodRunWorkflow'),
      },
      {
        name: '$request.get/post/put/delete/patch',
        desc: $t('form-design.buttonScript.methodRunRequest'),
      },
      {
        name: '$isDark() / $getColorScheme()',
        desc: $t('form-design.customBlock.unifiedEditor.theme.methodTheme'),
      },
      {
        name: '$onThemeChange(cb)',
        desc: $t('form-design.customBlock.unifiedEditor.theme.apiOnThemeChange'),
      },
    ],
  },
  getDataSourceApiDocsSection(),
  getWorkflowApiDocsSection(),
  getRequestApiDocsSection(),
  ...(iconApiDocsSection ? [iconApiDocsSection] : []),
  getElMessageApiDocsSection(),
  getElMessageBoxApiDocsSection(),
]);

function insertFieldRef(f: CustomBlockScriptFieldInfo) {
  emit('insert', f.insertCode || `model.${f.field}`);
}

function insertSnippet(snippet: string) {
  emit('insert', snippet);
}
</script>

<template>
  <ElScrollbar class="h-full flex-1">
    <div class="p-3">
      <ScriptEditorDocSection
        :title="$t('form-design.customBlock.unifiedEditor.fdField.sectionTitle')"
        :default-expanded="true"
      >
        <div
          v-for="group in fdFieldTypeGroups"
          :key="group.key"
          class="fd-field-type-group mb-2 pl-3"
        >
          <div
            class="mb-1 text-[11px] font-medium text-[var(--el-text-color-regular)]"
          >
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
              class="fd-field-type-tag cursor-pointer"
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
        :default-expanded="true"
      >
        <p
          class="mb-2 text-xs leading-relaxed text-[var(--el-text-color-secondary)]"
        >
          {{ $t('form-design.customBlock.unifiedEditor.fdIcon.sectionDesc') }}
        </p>
        <div class="mb-2 flex flex-wrap gap-1">
          <ElTag
            class="cursor-pointer"
            size="small"
            @click="insertFdIconSnippet('lucide:graduation-cap')"
          >
            {{ $t('form-design.customBlock.unifiedEditor.fdIcon.insertGraduation') }}
          </ElTag>
          <ElTag
            class="cursor-pointer"
            size="small"
            @click="insertFdIconSnippet('lucide:bar-chart-2')"
          >
            {{ $t('form-design.customBlock.unifiedEditor.fdIcon.insertChart') }}
          </ElTag>
          <ElTag
            class="cursor-pointer"
            size="small"
            @click="insertFdIconSnippet('lucide:user')"
          >
            {{ $t('form-design.customBlock.unifiedEditor.fdIcon.insertUser') }}
          </ElTag>
          <ElTag
            class="cursor-pointer"
            size="small"
            @click="insertRenderIconSnippet()"
          >
            {{ $t('form-design.customBlock.unifiedEditor.fdIcon.insertRenderIcon') }}
          </ElTag>
        </div>
        <div
          class="rounded bg-[var(--el-fill-color-light)] px-2 py-1.5 font-mono text-xs text-[var(--el-text-color-secondary)]"
        >
          {{ $t('form-design.customBlock.unifiedEditor.fdIcon.syntaxExample') }}
        </div>
      </ScriptEditorDocSection>
      <ScriptEditorDocSection
        :title="$t('form-design.customBlock.unifiedEditor.fdFieldDocs.runtimeFieldProp.navTitle')"
        :default-expanded="true"
      >
        <p
          class="mb-2 text-xs leading-relaxed text-[var(--el-text-color-secondary)]"
        >
          {{ $t('form-design.customBlock.unifiedEditor.fdFieldDocs.runtimeFieldProp.intro') }}
        </p>
        <ScriptEditorDocItems :items="fieldPropApiItems" />
        <div
          class="mt-2 rounded bg-[var(--el-fill-color-light)] px-2 py-1.5 font-mono text-xs text-[var(--el-text-color-secondary)] whitespace-pre-wrap"
        >
          {{ dynamicRequiredExample }}
        </div>
        <div class="mt-2">
          <ElTag
            class="cursor-pointer"
            size="small"
            @click="insertSnippet(`\n${dynamicRequiredExample}\n`)"
          >
            {{ $t('form-design.customBlock.unifiedEditor.snippets.dynamicRequired') }}
          </ElTag>
        </div>
      </ScriptEditorDocSection>
      <ScriptEditorDocSection
        :title="$t('form-design.customBlock.unifiedEditor.sectionAllFields')"
        :default-expanded="true"
      >
        <div
          v-if="fields.length === 0"
          class="rounded bg-[var(--el-fill-color-light)] px-2 py-2 text-xs text-[var(--el-text-color-secondary)]"
        >
          {{ $t('form-design.customBlock.unifiedEditor.fieldsEmpty') }}
        </div>
        <template v-else>
          <template v-for="group in fieldGroups" :key="group.group">
            <div
              v-if="group.group"
              class="mb-1.5 mt-2 text-xs font-medium text-[var(--el-text-color-secondary)]"
            >
              {{ group.group }}
            </div>
            <div class="space-y-1">
              <button
                v-for="f in group.fields"
                :key="`${group.group}-${f.field}`"
                type="button"
                class="flex w-full items-center gap-2 rounded-md border border-transparent px-2 py-1.5 text-left transition-colors hover:border-[var(--el-border-color-lighter)] hover:bg-[var(--el-fill-color-light)]"
                @click="insertFieldRef(f)"
              >
                <div class="min-w-0 flex-1">
                  <div
                    class="truncate text-xs font-medium text-[var(--el-text-color-primary)]"
                  >
                    {{ f.label }}
                  </div>
                  <div
                    class="truncate font-mono text-[11px] text-[var(--el-text-color-secondary)]"
                  >
                    {{ f.field }}
                  </div>
                </div>
                <span
                  class="flex-shrink-0 text-xs text-[var(--el-color-primary)]"
                >
                  {{ $t('form-design.customBlock.unifiedEditor.insertField') }}
                </span>
              </button>
            </div>
          </template>
        </template>
      </ScriptEditorDocSection>
      <ScriptEditorDocSection
        :title="$t('form-design.customBlock.unifiedEditor.sectionSnippets')"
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
      >
        <div class="space-y-2">
          <div
            v-for="item in scriptExamples"
            :key="item.name"
            class="rounded bg-[var(--el-fill-color-light)] px-2 py-1.5"
          >
            <div class="flex items-center justify-between gap-2">
              <div
                class="text-xs font-medium text-[var(--el-text-color-primary)]"
              >
                {{ item.name }}
              </div>
              <ElButton
                link
                size="small"
                type="primary"
                @click="insertSnippet(`\n${item.desc}\n`)"
              >
                {{ $t('form-design.customBlock.unifiedEditor.insertSnippet') }}
              </ElButton>
            </div>
            <div
              class="mt-0.5 whitespace-pre-wrap font-mono text-xs text-[var(--el-text-color-secondary)]"
            >
              {{ item.desc }}
            </div>
          </div>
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
        :title="$t('form-design.customBlock.unifiedEditor.sectionDemos')"
        :default-expanded="false"
        class="mt-3"
      >
        <div class="mb-2">
          <ElButton
            size="small"
            @click="emit('applyDemo', getDefaultCustomBlockScriptDocument(), 'replace')"
          >
            {{ $t('form-design.customBlock.unifiedEditor.insertTemplate') }}
          </ElButton>
        </div>
        <div class="space-y-2">
          <div
            v-for="demo in demos"
            :key="demo.key"
            class="rounded border border-[var(--el-border-color-lighter)] bg-[var(--el-fill-color-blank)] p-2"
          >
            <div
              class="text-xs font-medium text-[var(--el-text-color-primary)]"
            >
              {{ $t(demo.labelKey) }}
            </div>
            <div
              class="mt-0.5 text-xs text-[var(--el-text-color-secondary)]"
            >
              {{ $t(demo.descKey) }}
            </div>
            <div class="mt-2 flex flex-wrap gap-1">
              <ElButton
                size="small"
                type="primary"
                @click="emit('applyDemo', demo.document, 'replace')"
              >
                {{ $t('form-design.customBlock.unifiedEditor.useDemo') }}
              </ElButton>
              <ElButton
                size="small"
                @click="emit('applyDemo', demo.document, 'append')"
              >
                {{ $t('form-design.customBlock.unifiedEditor.appendDemo') }}
              </ElButton>
            </div>
          </div>
        </div>
      </ScriptEditorDocSection>
    </div>
  </ElScrollbar>
</template>

<style scoped>
.fd-field-type-tag {
  height: 20px;
  padding: 0 6px;
  font-size: 10px;
  line-height: 18px;
}
</style>
