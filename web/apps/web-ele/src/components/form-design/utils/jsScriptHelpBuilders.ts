import type { FormLifecycleEvent } from '../store/formDesignStore';

import { $t } from '@vben/locales';

import {
  getDataSourceApiDocsSection,
  getElMessageApiDocsSection,
  getElMessageBoxApiDocsSection,
  getListDataSourceApiDocsSection,
  getListRequestApiDocsSection,
  getListWorkflowApiDocsSection,
  getRequestApiDocsSection,
  getWorkflowApiDocsSection,
} from './scriptRuntimeHelpers';
import { getScriptIconApiDocsSection } from './scriptIconHelpers';
import type {
  ButtonScriptMode,
  JsScriptFieldInfo,
  JsScriptFieldRole,
  JsScriptScenario,
} from './jsScriptScenario';

export interface JsScriptDocItem {
  name: string;
  desc: string;
  isCode?: boolean;
}

export interface JsScriptDocSection {
  title: string;
  items: JsScriptDocItem[];
}

export interface JsScriptHelpNote {
  key: string;
}

export function groupFieldsByGroup(fields: JsScriptFieldInfo[]) {
  const groups: Array<{ fields: JsScriptFieldInfo[]; group: string }> = [];
  const map = new Map<string, JsScriptFieldInfo[]>();
  for (const field of fields) {
    const group = field.group || '';
    if (!map.has(group)) {
      map.set(group, []);
    }
    map.get(group)!.push(field);
  }
  for (const [group, groupFields] of map) {
    groups.push({ group, fields: groupFields });
  }
  return groups;
}

/** 显隐 / 禁用脚本 API（左侧面板复用） */
export function buildFieldControlScriptApiItems(
  i18nScope: 'scriptEditor' | 'buttonScript' = 'buttonScript',
): JsScriptDocItem[] {
  const key = (suffix: string) =>
    $t(`form-design.${i18nScope}.${suffix}` as any);
  return [
    { name: '$show(field)', desc: key('methodShowDesc') },
    { name: '$hide(field)', desc: key('methodHideDesc') },
    { name: '$disable(field)', desc: key('methodDisableDesc') },
    { name: '$enable(field)', desc: key('methodEnableDesc') },
  ];
}

/** 运行时 field props 脚本 API（左侧面板复用） */
export function buildFieldPropScriptApiItems(
  i18nScope: 'scriptEditor' | 'buttonScript' = 'buttonScript',
): JsScriptDocItem[] {
  const key = (suffix: string) =>
    $t(`form-design.${i18nScope}.${suffix}` as any);
  return [
    {
      name: '$setFieldProp(field, key, value)',
      desc: key('methodSetFieldProp'),
    },
    {
      name: '$getFieldProp(field, key)',
      desc: key('methodGetFieldProp'),
    },
    {
      name: '$setFieldProps(field, propsObj)',
      desc: key('methodSetFieldProps'),
    },
    {
      name: '$resetFieldProp(field, key?)',
      desc: key('methodClearFieldProp'),
    },
    {
      name: '$setRequired(field, required)',
      desc: key('methodSetRequired'),
    },
  ];
}

export function buildFieldCustomHelpSections(): JsScriptDocSection[] {
  return [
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
        ...buildFieldPropScriptApiItems('scriptEditor'),
        {
          name: '$setValue(field, value)',
          desc: $t('form-design.buttonScript.methodSetValue'),
        },
        {
          name: '$getValue(field)',
          desc: $t('form-design.buttonScript.methodGetValue'),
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
      ],
    },
    getDataSourceApiDocsSection(),
    getWorkflowApiDocsSection(),
    getRequestApiDocsSection(),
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
          desc: 'return $root.company_name;',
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
          name: $t('form-design.scriptEditor.exDynamicRequired'),
          desc: "// 字段 A 决定字段 B 是否必填（配置 scriptDeps: type）\n$setRequired('gender', model.type === 'person');\nreturn model.gender;",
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
          desc: '// 子表行数\nreturn (model.items || []).length;',
          isCode: true,
        },
      ],
    },
  ];
}

export function buildButtonActionHelpSections(
  scriptMode: ButtonScriptMode = 'action',
): JsScriptDocSection[] {
  const renderIconDocs = getScriptIconApiDocsSection({
    includeFdIcon: false,
    includeRenderIcon: true,
  });
  const variableItems: JsScriptDocItem[] = [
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
  ];

  return [
    {
      title: $t('form-design.buttonScript.sectionVariables'),
      items: variableItems,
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
      ],
    },
    getDataSourceApiDocsSection(),
    getWorkflowApiDocsSection(),
    getRequestApiDocsSection(),
    ...(renderIconDocs ? [renderIconDocs] : []),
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
        ...(scriptMode === 'callback'
          ? [
              {
                name: $t('form-design.buttonScript.exDataSourceResult'),
                desc: `// 数据源返回数据使用（$result）\n// $result 为数据源返回的原始数据\nif (Array.isArray($result)) {\n  $clearSubTable('items');\n  $result.forEach(row => {\n    $addRow('items', { name: row.name, price: row.price });\n  });\n} else {\n  $setValues($result);\n}`,
                isCode: true,
              },
            ]
          : []),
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
          name: $t('form-design.buttonScript.exDynamicRequired'),
          desc: `// 根据类型字段动态切换必填\n$setRequired('gender', model.type === 'person');\nElMessage.success('已更新必填规则');`,
          isCode: true,
        },
        {
          name: $t('form-design.scriptRuntime.exButtonTip'),
          desc: `$setValue('status', '已审核');\nElMessage.success('审核完成');`,
          isCode: true,
        },
      ],
    },
  ];
}

function buildLifecycleContextVariables(
  lifecycleEvent?: FormLifecycleEvent,
  scriptField: JsScriptFieldRole = 'script',
): JsScriptDocItem[] {
  const items: JsScriptDocItem[] = [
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

  if (scriptField === 'callbackScript') {
    items.push({
      name: '$result',
      desc: $t('form-design.formLifecycle.scriptEditor.varResultDesc'),
    });
    return items;
  }

  const event = lifecycleEvent;
  if (event === 'beforeLoad' || event === 'afterLoadSuccess' || !event) {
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
}

export function buildFormLifecycleHelpSections(
  lifecycleEvent?: FormLifecycleEvent,
  scriptField: JsScriptFieldRole = 'script',
): JsScriptDocSection[] {
  return [
    {
      title: $t('form-design.formLifecycle.scriptEditor.sectionVariables'),
      items: buildLifecycleContextVariables(lifecycleEvent, scriptField),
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
      ],
    },
    getDataSourceApiDocsSection(),
    getWorkflowApiDocsSection(),
    getRequestApiDocsSection(),
    getElMessageApiDocsSection(),
    getElMessageBoxApiDocsSection(),
    {
      title: $t('form-design.formLifecycle.scriptEditor.sectionExamples'),
      items:
        scriptField === 'callbackScript'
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
  ];
}

function buildListButtonContextVariables(
  buttonEvent?: string,
  scriptField: JsScriptFieldRole = 'script',
): JsScriptDocItem[] {
  const isCustomButtonContext = !buttonEvent;
  const items: JsScriptDocItem[] = [
    {
      name: 'row',
      desc: $t('form-manager.listDesign.buttonHooks.scriptEditor.varRowDesc'),
    },
  ];

  if (!isCustomButtonContext) {
    items.push(
      {
        name: 'selectedRows',
        desc: $t(
          'form-manager.listDesign.buttonHooks.scriptEditor.varSelectedRowsDesc',
        ),
      },
      {
        name: 'selectedIds',
        desc: $t(
          'form-manager.listDesign.buttonHooks.scriptEditor.varSelectedIdsDesc',
        ),
      },
      {
        name: '$button',
        desc: $t(
          'form-manager.listDesign.buttonHooks.scriptEditor.varButtonDesc',
        ),
      },
      {
        name: '$event',
        desc: $t(
          'form-manager.listDesign.buttonHooks.scriptEditor.varEventDesc',
        ),
      },
    );
  } else {
    items.push({
      name: '$button',
      desc: $t(
        'form-manager.listDesign.buttonHooks.scriptEditor.varCustomButtonDesc',
      ),
    });
    items.push(
      {
        name: 'selectedRows',
        desc: $t(
          'form-manager.listDesign.buttonHooks.scriptEditor.varSelectedRowsDesc',
        ),
      },
      {
        name: 'selectedIds',
        desc: $t(
          'form-manager.listDesign.buttonHooks.scriptEditor.varSelectedIdsDesc',
        ),
      },
    );
  }

  items.push({
    name: '$getRowField(name)',
    desc: $t(
      'form-manager.listDesign.buttonHooks.scriptEditor.varGetRowFieldDesc',
    ),
  });

  if (scriptField === 'callbackScript') {
    items.push({
      name: '$result',
      desc: $t(
        'form-manager.listDesign.buttonHooks.scriptEditor.varResultDesc',
      ),
    });
  }

  if (buttonEvent === 'afterClickFail') {
    items.push({
      name: '$error',
      desc: $t('form-design.formLifecycle.scriptEditor.varErrorDesc'),
    });
  }

  if (buttonEvent === 'afterClickSuccess') {
    items.push({
      name: '$response',
      desc: $t('form-design.formLifecycle.scriptEditor.varResponseDesc'),
    });
  }

  if (scriptField === 'script') {
    items.push(
      {
        name: '$runDataSource(code, params?)',
        desc: $t('form-design.scriptRuntime.runDataSourceIntro'),
      },
      {
        name: '$runWorkflow(workflowId, inputs?)',
        desc: $t('form-design.scriptRuntime.runWorkflowIntro'),
      },
      {
        name: '$request.get/post/put/delete/patch',
        desc: $t('form-design.buttonScript.methodRunRequest'),
      },
    );
  }

  return items;
}

export function buildListButtonHookHelpSections(
  buttonEvent?: string,
  scriptField: JsScriptFieldRole = 'script',
): JsScriptDocSection[] {
  const isCustomButtonContext = !buttonEvent;

  return [
    {
      title: $t(
        'form-manager.listDesign.buttonHooks.scriptEditor.sectionVariables',
      ),
      items: buildListButtonContextVariables(buttonEvent, scriptField),
    },
    ...(scriptField === 'script'
      ? [
          getListDataSourceApiDocsSection(),
          getListWorkflowApiDocsSection(),
          getListRequestApiDocsSection(),
        ]
      : [getListDataSourceApiDocsSection()]),
    getElMessageApiDocsSection(),
    getElMessageBoxApiDocsSection(),
    {
      title: $t(
        'form-manager.listDesign.buttonHooks.scriptEditor.sectionExamples',
      ),
      items: [
        ...(isCustomButtonContext
          ? [
              {
                name: $t(
                  'form-manager.listDesign.buttonHooks.scriptEditor.exBatch',
                ),
                desc: "if (selectedRows.length === 0) {\n  ElMessage.warning('请先选择数据');\n  return;\n}",
                isCode: true,
              },
            ]
          : [
              {
                name: $t(
                  'form-manager.listDesign.buttonHooks.scriptEditor.exBlock',
                ),
                desc: "if (row.status === 'locked') {\n  ElMessage.warning('记录已锁定');\n  return false;\n}",
                isCode: true,
              },
              {
                name: $t(
                  'form-manager.listDesign.buttonHooks.scriptEditor.exBatch',
                ),
                desc: "if (selectedRows.length === 0) {\n  ElMessage.warning('请先选择数据');\n  return false;\n}",
                isCode: true,
              },
            ]),
        ...(scriptField === 'script'
          ? [
              {
                name: $t(
                  'form-manager.listDesign.buttonHooks.scriptEditor.exRunDataSource',
                ),
                desc: `const data = await $runDataSource('order_detail', {\n  order_id: row.id,\n});\nElMessage.success('查询完成');`,
                isCode: true,
              },
              {
                name: $t(
                  'form-manager.listDesign.buttonHooks.scriptEditor.exRunWorkflow',
                ),
                desc: `const run = await $runWorkflow('wf_xxx', {\n  form_data_id: row.id,\n});\nElMessage.success('流程执行完成');`,
                isCode: true,
              },
              {
                name: $t(
                  'form-manager.listDesign.buttonHooks.scriptEditor.exRequest',
                ),
                desc: `const res = await $request.get('/api/online_dev/form-data/order_form/list', {\n  params: { id: row.id, page: 1, page_size: 10 },\n});\nElMessage.success('查询完成');`,
                isCode: true,
              },
            ]
          : [
              {
                name: $t(
                  'form-manager.listDesign.buttonHooks.scriptEditor.exDataSourceResult',
                ),
                desc: `if (Array.isArray($result)) {\n  ElMessage.success(\`共 \${$result.length} 条\`);\n}`,
                isCode: true,
              },
            ]),
      ],
    },
  ];
}

export function buildHelpSectionsForScenario(
  scenario: JsScriptScenario,
  options: {
    lifecycleEvent?: FormLifecycleEvent;
    scriptField?: JsScriptFieldRole;
    buttonEvent?: string;
    buttonScriptMode?: ButtonScriptMode;
  } = {},
): JsScriptDocSection[] {
  switch (scenario) {
    case 'field_custom':
      return buildFieldCustomHelpSections();
    case 'button_action':
      return buildButtonActionHelpSections(options.buttonScriptMode);
    case 'form_lifecycle':
      return buildFormLifecycleHelpSections(
        options.lifecycleEvent,
        options.scriptField,
      );
    case 'list_button_hook':
      return buildListButtonHookHelpSections(
        options.buttonEvent,
        options.scriptField,
      );
    default:
      return [];
  }
}

export function getFieldsSectionTitle(scenario: JsScriptScenario): string {
  switch (scenario) {
    case 'field_custom':
      return $t('form-design.scriptEditor.sectionFields');
    case 'button_action':
      return $t('form-design.buttonScript.sectionFields');
    case 'form_lifecycle':
      return $t('form-design.formLifecycle.scriptEditor.sectionFields');
    case 'list_button_hook':
      return $t('form-manager.listDesign.buttonHooks.scriptEditor.sectionFields');
    default:
      return '';
  }
}

export function getClickToInsertHint(scenario: JsScriptScenario): string {
  switch (scenario) {
    case 'field_custom':
      return $t('form-design.scriptEditor.clickToInsert');
    case 'button_action':
      return $t('form-design.buttonScript.clickToInsert');
    case 'form_lifecycle':
      return $t('form-design.formLifecycle.scriptEditor.clickToInsert');
    default:
      return '';
  }
}

export function getHelpNotesForScenario(
  scenario: JsScriptScenario,
): JsScriptHelpNote[] {
  switch (scenario) {
    case 'field_custom':
      return [
        { key: 'form-design.scriptEditor.noteReturn' },
        { key: 'form-design.scriptEditor.noteNull' },
        { key: 'form-design.scriptEditor.noteError' },
        { key: 'form-design.scriptEditor.notePriority' },
        { key: 'form-design.scriptEditor.noteAsync' },
        { key: 'form-design.scriptEditor.noteDataSourceWorkflow' },
        { key: 'form-design.scriptRuntime.noteElMessage' },
        { key: 'form-design.scriptRuntime.noteElMessageBox' },
      ];
    case 'button_action':
      return [
        { key: 'form-design.buttonScript.noteNoReturn' },
        { key: 'form-design.buttonScript.noteAsync' },
        { key: 'form-design.buttonScript.noteDataSourceWorkflow' },
        { key: 'form-design.buttonScript.noteError' },
        { key: 'form-design.scriptRuntime.noteElMessage' },
        { key: 'form-design.scriptRuntime.noteElMessageBox' },
      ];
    case 'form_lifecycle':
      return [
        { key: 'form-design.formLifecycle.scriptEditor.noteNoReturnRequired' },
        { key: 'form-design.formLifecycle.scriptEditor.noteAsync' },
        { key: 'form-design.formLifecycle.scriptEditor.noteDataSourceWorkflow' },
        { key: 'form-design.formLifecycle.scriptEditor.noteContextVars' },
        { key: 'form-design.formLifecycle.scriptEditor.noteError' },
        { key: 'form-design.scriptRuntime.noteElMessage' },
        { key: 'form-design.scriptRuntime.noteElMessageBox' },
      ];
    default:
      return [];
  }
}

export function getNotesSectionTitle(scenario: JsScriptScenario): string {
  switch (scenario) {
    case 'field_custom':
      return $t('form-design.scriptEditor.sectionNotes');
    case 'button_action':
      return $t('form-design.buttonScript.sectionNotes');
    case 'form_lifecycle':
      return $t('form-design.formLifecycle.scriptEditor.sectionNotes');
    default:
      return '';
  }
}

export function getFieldInsertCode(
  scenario: JsScriptScenario,
  field: JsScriptFieldInfo,
): string {
  if (field.insertCode) {
    return field.insertCode;
  }
  if (scenario === 'list_button_hook') {
    return `row.${field.field}`;
  }
  return `model.${field.field}`;
}
