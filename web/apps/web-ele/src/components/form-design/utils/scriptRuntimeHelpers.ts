import { $t } from '@vben/locales';

import { ElMessage, ElMessageBox } from 'element-plus';

/** 注入到表单脚本执行环境的 ElMessage（与 Element Plus 一致，无需 import） */
export const scriptRuntimeElMessage = ElMessage;

/** 注入到表单脚本执行环境的 ElMessageBox（确认弹窗，无需 import） */
export const scriptRuntimeElMessageBox = ElMessageBox;

/** 将用户脚本包装为 async IIFE，以支持 await ElMessageBox.confirm() */
export function wrapScriptBodyAsAsync(scriptBody: string): string {
  return `return (async () => {\n${scriptBody}\n})();`;
}

/** 解析脚本返回值（兼容 Promise） */
export async function resolveScriptResult(result: unknown): Promise<unknown> {
  if (
    result !== null &&
    result !== undefined &&
    typeof (result as Promise<unknown>).then === 'function'
  ) {
    return (result as Promise<unknown>);
  }
  return result;
}

/** 脚本编辑器左侧「ElMessage 用法」文档块 */
export function getElMessageApiDocsSection() {
  return {
    title: $t('form-design.scriptRuntime.sectionElMessage'),
    items: [
      {
        name: 'ElMessage',
        desc: $t('form-design.scriptRuntime.elMessageIntro'),
      },
      {
        name: 'ElMessage.success(message)',
        desc: "ElMessage.success('操作成功');",
        isCode: true,
      },
      {
        name: 'ElMessage.warning(message)',
        desc: "ElMessage.warning('请先填写必填项');",
        isCode: true,
      },
      {
        name: 'ElMessage.error(message)',
        desc: "ElMessage.error('校验未通过');",
        isCode: true,
      },
      {
        name: 'ElMessage.info(message)',
        desc: "ElMessage.info('已自动计算完成');",
        isCode: true,
      },
      {
        name: $t('form-design.scriptRuntime.exValidateTip'),
        desc: "if (!model.name) {\n  ElMessage.warning('请填写名称');\n  return;\n}",
        isCode: true,
      },
      {
        name: $t('form-design.scriptRuntime.exBlockSubmit'),
        desc: "if (!model.amount) {\n  ElMessage.warning('请填写金额');\n  return false;\n}",
        isCode: true,
      },
    ],
  };
}

/** 脚本编辑器左侧「ElMessageBox 确认弹窗」文档块 */
export function getElMessageBoxApiDocsSection() {
  return {
    title: $t('form-design.scriptRuntime.sectionElMessageBox'),
    items: [
      {
        name: 'ElMessageBox',
        desc: $t('form-design.scriptRuntime.elMessageBoxIntro'),
      },
      {
        name: 'ElMessageBox.confirm(message, title)',
        desc: "await ElMessageBox.confirm('确定执行此操作吗？', '提示');",
        isCode: true,
      },
      {
        name: 'ElMessageBox.confirm + options',
        desc: "await ElMessageBox.confirm('确定删除吗？', '警告', {\n  type: 'warning',\n  confirmButtonText: '确定',\n  cancelButtonText: '取消',\n});",
        isCode: true,
      },
      {
        name: $t('form-design.scriptRuntime.exConfirmThenAction'),
        desc: "try {\n  await ElMessageBox.confirm('确定审核通过吗？', '提示', { type: 'warning' });\n  $setValue('status', '已审核');\n  ElMessage.success('审核完成');\n} catch {\n  // 用户点击取消\n}",
        isCode: true,
      },
      {
        name: $t('form-design.scriptRuntime.exConfirmBlockSubmit'),
        desc: "try {\n  await ElMessageBox.confirm('确定提交表单吗？', '提交确认');\n} catch {\n  return false;\n}",
        isCode: true,
      },
      {
        name: $t('form-design.scriptRuntime.exConfirmAlert'),
        desc: "await ElMessageBox.alert('请先保存主表数据', '提示', { type: 'info' });",
        isCode: true,
      },
    ],
  };
}

/** 按钮脚本编辑器左侧「触发数据源」文档块 */
export function getDataSourceApiDocsSection() {
  return {
    title: $t('form-design.scriptRuntime.sectionDataSource'),
    items: [
      {
        name: '$runDataSource(code, params?)',
        desc: $t('form-design.scriptRuntime.runDataSourceIntro'),
      },
      {
        name: '$result',
        desc: $t('form-design.scriptRuntime.varResultDesc'),
      },
      {
        name: $t('form-design.scriptRuntime.exRunDataSource'),
        desc: `const rows = await $runDataSource('product_list', {\n  category_id: model.category_id,\n});\n$clearSubTable('items');\nrows.forEach(row => {\n  $addRow('items', { name: row.name, price: row.price });\n});`,
        isCode: true,
      },
      {
        name: $t('form-design.scriptRuntime.exDataSourceResult'),
        desc: `// 「触发数据源」模式回调脚本中的 $result\nif (Array.isArray($result)) {\n  $clearSubTable('items');\n  $result.forEach(row => {\n    $addRow('items', { name: row.name, price: row.price });\n  });\n}`,
        isCode: true,
      },
    ],
  };
}

/** 按钮脚本编辑器左侧「流程编排」文档块 */
export function getWorkflowApiDocsSection() {
  return {
    title: $t('form-design.scriptRuntime.sectionWorkflow'),
    items: [
      {
        name: '$runWorkflow(workflowIdOrCode, inputs?)',
        desc: $t('form-design.scriptRuntime.runWorkflowIntro'),
      },
      {
        name: $t('form-design.scriptRuntime.exRunWorkflow'),
        desc: `try {\n  await ElMessageBox.confirm('确定同步数据吗？', '提示', { type: 'warning' });\n  const run = await $runWorkflow('wf_xxx', {\n    customer_id: model.customer_id,\n  });\n  if (run.outputs?.status) {\n    $setValue('sync_status', run.outputs.status);\n  }\n  ElMessage.success('同步完成');\n} catch {\n  // 用户取消或执行失败\n}`,
        isCode: true,
      },
    ],
  };
}

/** 脚本编辑器左侧「HTTP 请求 ($request)」文档块 */
export function getRequestApiDocsSection() {
  return {
    title: $t('form-design.scriptRuntime.sectionRequest'),
    items: [
      {
        name: '$request',
        desc: $t('form-design.scriptRuntime.requestIntro'),
      },
      {
        name: '$request.get(url, config?)',
        desc: $t('form-design.scriptRuntime.requestGetDesc'),
      },
      {
        name: '$request.post(url, data?, config?)',
        desc: $t('form-design.scriptRuntime.requestPostDesc'),
      },
      {
        name: $t('form-design.scriptRuntime.exRequestGet'),
        desc: `const res = await $request.get('/api/online_dev/form-data/order_form/list', {\n  params: {\n    page: 1,\n    page_size: 10,\n    customer_id: model.customer_id,\n  },\n});\nif (res?.items?.length) {\n  $setValue('order_name', res.items[0].name);\n}`,
        isCode: true,
      },
      {
        name: $t('form-design.scriptRuntime.exRequestPost'),
        desc: `const res = await $request.post('/api/core/some-action', {\n  form_data_id: model.id,\n  status: model.status,\n});\nElMessage.success('操作成功');`,
        isCode: true,
      },
      {
        name: $t('form-design.scriptRuntime.noteRequest'),
        desc: $t('form-design.scriptRuntime.noteRequestDesc'),
      },
    ],
  };
}

/** 列表按钮/自定义按钮脚本编辑器「触发数据源」文档块 */
export function getListDataSourceApiDocsSection() {
  return {
    title: $t('form-design.scriptRuntime.sectionDataSource'),
    items: [
      {
        name: '$runDataSource(code, params?)',
        desc: $t('form-design.scriptRuntime.runDataSourceIntro'),
      },
      {
        name: '$result',
        desc: $t('form-manager.listDesign.buttonHooks.scriptEditor.varResultDesc'),
      },
      {
        name: $t('form-manager.listDesign.buttonHooks.scriptEditor.exRunDataSource'),
        desc: `const data = await $runDataSource('order_detail', {\n  order_id: row.id,\n});\nElMessage.success('查询完成');`,
        isCode: true,
      },
      {
        name: $t('form-manager.listDesign.buttonHooks.scriptEditor.exDataSourceResult'),
        desc: `// 「触发数据源」模式回调脚本中的 $result\nif (Array.isArray($result)) {\n  ElMessage.success(\`共 \${$result.length} 条\`);\n} else if ($result && typeof $result === 'object') {\n  console.log($result);\n}`,
        isCode: true,
      },
    ],
  };
}

/** 列表按钮/自定义按钮脚本编辑器「流程编排」文档块 */
export function getListWorkflowApiDocsSection() {
  return {
    title: $t('form-design.scriptRuntime.sectionWorkflow'),
    items: [
      {
        name: '$runWorkflow(workflowIdOrCode, inputs?)',
        desc: $t('form-design.scriptRuntime.runWorkflowIntro'),
      },
      {
        name: $t('form-manager.listDesign.buttonHooks.scriptEditor.exRunWorkflow'),
        desc: `try {\n  await ElMessageBox.confirm('确定执行流程吗？', '提示', { type: 'warning' });\n  const run = await $runWorkflow('wf_xxx', {\n    form_data_id: row.id,\n  });\n  ElMessage.success('流程执行完成');\n} catch {\n  // 用户取消或执行失败\n}`,
        isCode: true,
      },
    ],
  };
}

/** 列表按钮脚本编辑器「HTTP 请求 ($request)」文档块 */
export function getListRequestApiDocsSection() {
  return {
    title: $t('form-design.scriptRuntime.sectionRequest'),
    items: [
      {
        name: '$request',
        desc: $t('form-design.scriptRuntime.requestIntro'),
      },
      {
        name: '$request.get(url, config?)',
        desc: $t('form-design.scriptRuntime.requestGetDesc'),
      },
      {
        name: $t('form-manager.listDesign.buttonHooks.scriptEditor.exRequest'),
        desc: `const res = await $request.get('/api/online_dev/form-data/order_form/list', {\n  params: {\n    page: 1,\n    page_size: 10,\n    id: row.id,\n  },\n});\nElMessage.success('查询完成');`,
        isCode: true,
      },
      {
        name: $t('form-design.scriptRuntime.noteRequest'),
        desc: $t('form-design.scriptRuntime.noteRequestDesc'),
      },
    ],
  };
}
