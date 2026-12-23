import { $t } from '@vben/locales';

import {
  getDataSourceApiDocsSection,
  getElMessageApiDocsSection,
  getElMessageBoxApiDocsSection,
  getRequestApiDocsSection,
  getWorkflowApiDocsSection,
} from '#/components/form-design/utils/scriptRuntimeHelpers';
import { flattenCustomBlockThemeCssVars } from '#/components/form-design/utils/customBlockThemeCssVars';
import { FD_FIELD_TYPE_GROUPS } from '#/components/form-design/utils/fdFieldSnippets';
import {
  FD_FIELD_SUPPORTED_TYPES,
  type FdFieldType,
} from '#/components/form-design/utils/fdFieldTypes';
import { getScriptIconApiDocsSection } from '#/components/form-design/utils/scriptIconHelpers';

/** 自定义页面不需要的 fd-field 类型（表单/从表/选择器等） */
export const CUSTOM_PAGE_FD_FIELD_EXCLUDED = new Set<string>([
  'sub-table',
  'form-selector',
  'table-selector',
  'transfer',
  'rich-text',
  'file-selector',
  'image-selector',
  'cron-selector',
  'code-generator',
  'formula-input',
  'linked-field',
  'ai-image-ocr',
  'signature-pad',
  'qrcode-generator',
  'barcode-generator',
  'scan-input',
  'custom-block',
]);

export function isCustomPageFdFieldType(type: string): boolean {
  return (
    (FD_FIELD_SUPPORTED_TYPES as readonly string[]).includes(type) &&
    !CUSTOM_PAGE_FD_FIELD_EXCLUDED.has(type)
  );
}

export function getCustomPageFdFieldTypeGroups() {
  return FD_FIELD_TYPE_GROUPS.map((group) => ({
    ...group,
    types: group.types.filter((type) => isCustomPageFdFieldType(type)),
  })).filter((group) => group.types.length > 0);
}

export function filterCustomPageFdFieldDocs<T extends { type: string }>(docs: T[]): T[] {
  return docs.filter((doc) => isCustomPageFdFieldType(doc.type));
}

export function getCustomPageFormatDocs() {
  return [
    {
      title: $t('page-manager.customPage.helpFormatSection'),
      items: [
        {
          name: '<template>',
          desc: $t('page-manager.customPage.helpFormatTemplate'),
          isCode: true,
        },
        {
          name: '<script mounted>',
          desc: $t('page-manager.customPage.helpFormatMounted'),
          isCode: true,
        },
        {
          name: '<script updated>',
          desc: $t('page-manager.customPage.helpFormatUpdated'),
          isCode: true,
        },
        {
          name: '<script unmounted>',
          desc: $t('page-manager.customPage.helpFormatUnmounted'),
          isCode: true,
        },
        {
          name: '<style>',
          desc: $t('page-manager.customPage.helpFormatStyle'),
          isCode: true,
        },
      ],
    },
  ];
}

export function getCustomPageThemeDocs() {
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
          name: '$isDark() / $getColorScheme() / $onThemeChange(cb)',
          desc: $t('form-design.customBlock.unifiedEditor.theme.methodTheme'),
        },
      ],
    },
    {
      title: $t('form-design.customBlock.unifiedEditor.theme.docsPage.cssVarsTitle'),
      items: cssVarItems,
    },
  ];
}

export function getCustomPageApiDocs() {
  const iconApiDocsSection = getScriptIconApiDocsSection();
  return [
    ...getCustomPageFormatDocs(),
    ...getCustomPageThemeDocs(),
    {
      title: $t('page-manager.customPage.helpVariablesSection'),
      items: [
        {
          name: '$page / model',
          desc: $t('page-manager.customPage.helpPageState'),
        },
        {
          name: '$container',
          desc: $t('form-design.customBlock.scriptEditor.varContainerDesc'),
        },
      ],
    },
    {
      title: $t('page-manager.customPage.helpTemplateSection'),
      items: [
        {
          name: '{{ model.field }}',
          desc: $t('page-manager.customPage.helpTemplateModel'),
        },
        {
          name: '<pg-widget widget-id="...">',
          desc: $t('page-manager.customPage.helpPgWidget'),
        },
        {
          name: '<fd-field> / <fd-icon>',
          desc: $t('page-manager.customPage.helpFdFieldIcon'),
        },
      ],
    },
    {
      title: $t('page-manager.customPage.helpMethodsSection'),
      items: [
        {
          name: '$getPageState(key?) / $setPageState(key, value)',
          desc: $t('page-manager.customPage.helpPageState'),
        },
        {
          name: '$refreshWidget(id)',
          desc: $t('page-manager.customPage.helpRefreshWidget'),
        },
        {
          name: '$container.querySelector(...)',
          desc: $t('form-design.customBlock.scriptEditor.methodContainerDesc'),
        },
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
          name: '$printTemplate(options?)',
          desc: $t('print-manager.action.printTemplate'),
        },
      ],
    },
    getDataSourceApiDocsSection(),
    getWorkflowApiDocsSection(),
    getRequestApiDocsSection(),
    ...(iconApiDocsSection ? [iconApiDocsSection] : []),
    getElMessageApiDocsSection(),
    getElMessageBoxApiDocsSection(),
  ];
}

export function getCustomPageScriptSnippets() {
  return [
    {
      key: 'bindClick',
      labelKey: 'form-design.customBlock.unifiedEditor.snippets.bindClick',
      code: `$container.addEventListener('click', async (e) => {
  const btn = e.target.closest('[data-action="my-action"]');
  if (!btn) return;
  ElMessage.success('操作成功');
});`,
    },
    {
      key: 'setPageState',
      labelKey: 'page-manager.customPage.snippetSetPageState',
      code: `$setPageState('status', 'active');
$setPageState('dateRange', '2024-01');`,
    },
    {
      key: 'refreshCharts',
      labelKey: 'page-manager.customPage.snippetRefreshCharts',
      code: `['chart_bar', 'chart_line'].forEach((id) => $refreshWidget(id));`,
    },
    {
      key: 'queryDom',
      labelKey: 'form-design.customBlock.unifiedEditor.snippets.queryDom',
      code: `const el = $container.querySelector('.page-title');
if (el) {
  el.textContent = $getPageState('title') || '工作台';
}`,
    },
    {
      key: 'confirmBox',
      labelKey: 'form-design.customBlock.unifiedEditor.snippets.confirmBox',
      code: `await ElMessageBox.confirm('确认执行此操作？', '提示', {
  type: 'warning',
});`,
    },
    {
      key: 'runDataSource',
      labelKey: 'page-manager.customPage.snippetRunDataSource',
      code: `const rows = await $runDataSource('sales_summary', {
  date_range: $getPageState('dateRange'),
});
console.log(rows);`,
    },
    {
      key: 'runRequest',
      labelKey: 'form-design.customBlock.unifiedEditor.snippets.runRequest',
      code: `const res = await $request.get('/api/example/list', {
  params: { keyword: $getPageState('keyword'), page: 1 },
});
console.log(res);`,
    },
    {
      key: 'fdIcon',
      labelKey: 'form-design.customBlock.unifiedEditor.snippets.fdIcon',
      code: `<fd-icon icon="lucide:bar-chart-2" class="size-6"></fd-icon>`,
    },
    {
      key: 'renderIcon',
      labelKey: 'form-design.customBlock.unifiedEditor.snippets.renderIcon',
      code: `const iconHtml = await $renderIcon('lucide:check', { size: 20, color: '#67c23a' });
const badge = $container.querySelector('.badge');
if (badge) badge.innerHTML = iconHtml;`,
    },
  ];
}

export function getCustomPageScriptExamples() {
  return [
    {
      name: $t('page-manager.customPage.exampleNavSwitch'),
      desc: `$container.addEventListener('click', (e) => {
  const nav = e.target.closest('.nav-item');
  if (!nav) return;
  e.preventDefault();
  $container.querySelectorAll('.nav-item').forEach((el) => el.classList.remove('active'));
  nav.classList.add('active');
  const panel = nav.dataset.panel;
  $container.querySelectorAll('.panel').forEach((el) => {
    el.classList.toggle('active', el.dataset.panel === panel);
  });
});`,
      isCode: true,
    },
    {
      name: $t('page-manager.customPage.exampleChartLinkage'),
      desc: `$setPageState('dateRange', '2024-Q1');
$refreshWidget('chart_bar');
$refreshWidget('chart_line');`,
      isCode: true,
    },
    {
      name: $t('page-manager.customPage.exampleDataSource'),
      desc: `const rows = await $runDataSource('dashboard_kpi', {
  dept_id: $getPageState('deptId'),
});
const el = $container.querySelector('.kpi-value');
if (el && rows?.[0]) el.textContent = rows[0].value;`,
      isCode: true,
    },
  ];
}

export function getCustomPageFdFieldSkeleton(type: FdFieldType | string = 'input') {
  return `<fd-field type="${type}" field="field_name" label="字段标签" props='{"placeholder":"请输入"}' />`;
}
