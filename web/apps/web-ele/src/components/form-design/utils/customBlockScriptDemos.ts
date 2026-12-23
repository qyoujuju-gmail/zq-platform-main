import { composeCustomBlockScriptDocument } from './customBlockScriptDocument';
import { getFdFieldDeclarativeDemoDocument } from './fdFieldSnippets';

export interface CustomBlockScriptDemo {
  key: string;
  labelKey: string;
  descKey: string;
  document: string;
}

export interface CustomBlockScriptSnippet {
  key: string;
  labelKey: string;
  code: string;
}

export function getCustomBlockThemeDemoDocument(): string {
  return (
    getCustomBlockScriptDemos().find((demo) => demo.key === 'themeAware')
      ?.document ?? ''
  );
}

export function getCustomBlockScriptDemos(): CustomBlockScriptDemo[] {
  return [
    {
      key: 'total',
      labelKey: 'form-design.customBlock.unifiedEditor.demos.total.label',
      descKey: 'form-design.customBlock.unifiedEditor.demos.total.desc',
      document: composeCustomBlockScriptDocument({
        templateHtml: `<div class="custom-block">
  <p>状态：{{ model.status || '—' }}</p>
  <p class="total">合计：—</p>
</div>`,
        mountedScript: `const totalEl = $container.querySelector('.total');
if (totalEl) {
  const total =
    (Number(model.amount) || 0) * (Number(model.qty) || 1);
  totalEl.textContent = '合计：' + total.toFixed(2);
}`,
        updatedScript: `const totalEl = $container.querySelector('.total');
if (totalEl) {
  const total =
    (Number(model.amount) || 0) * (Number(model.qty) || 1);
  totalEl.textContent = '合计：' + total.toFixed(2);
}`,
      }),
    },
    {
      key: 'buttonClick',
      labelKey: 'form-design.customBlock.unifiedEditor.demos.buttonClick.label',
      descKey: 'form-design.customBlock.unifiedEditor.demos.buttonClick.desc',
      document: composeCustomBlockScriptDocument({
        templateHtml: `<div class="custom-block">
  <button type="button" data-action="approve" class="el-button el-button--primary">
    提交审核
  </button>
  <button type="button" data-action="reset" class="el-button">
    重置状态
  </button>
  <p class="tip">当前状态：{{ model.status || '草稿' }}</p>
</div>`,
        mountedScript: `// 推荐：事件委托绑在 $container 上，模板重绘后仍有效
$container.addEventListener('click', async (e) => {
  const btn = e.target.closest('[data-action]');
  if (!btn) return;

  const action = btn.dataset.action;
  if (action === 'approve') {
    $setValue('status', '已审核');
    $setValue('approve_time', new Date().toLocaleString());
    ElMessage.success('审核成功');
  }
  if (action === 'reset') {
    $setValue('status', '草稿');
    ElMessage.info('已重置');
  }
});`,
      }),
    },
    {
      key: 'confirmAction',
      labelKey: 'form-design.customBlock.unifiedEditor.demos.confirmAction.label',
      descKey: 'form-design.customBlock.unifiedEditor.demos.confirmAction.desc',
      document: composeCustomBlockScriptDocument({
        templateHtml: `<div class="custom-block">
  <button type="button" data-action="confirm-submit" class="el-button el-button--primary">
    确认提交
  </button>
</div>`,
        mountedScript: `$container.addEventListener('click', async (e) => {
  const btn = e.target.closest('[data-action="confirm-submit"]');
  if (!btn) return;

  try {
    await ElMessageBox.confirm('确认提交当前表单数据？', '提示', {
      type: 'warning',
    });
    $setValue('status', '已提交');
    $setValue('submit_time', new Date().toLocaleString());
    ElMessage.success('提交成功');
  } catch {
    // 用户取消
  }
});`,
      }),
    },
    {
      key: 'runDataSource',
      labelKey: 'form-design.customBlock.unifiedEditor.demos.runDataSource.label',
      descKey: 'form-design.customBlock.unifiedEditor.demos.runDataSource.desc',
      document: composeCustomBlockScriptDocument({
        templateHtml: `<div class="custom-block">
  <button type="button" data-action="load-products" class="el-button el-button--primary">
    加载商品列表
  </button>
  <p class="load-tip">点击按钮从数据源拉取并写入子表</p>
</div>`,
        mountedScript: `$container.addEventListener('click', async (e) => {
  const btn = e.target.closest('[data-action="load-products"]');
  if (!btn) return;

  const rows = await $runDataSource('product_list', {
    category_id: model.category_id,
  });
  $clearSubTable('items');
  (rows || []).forEach((row) => {
    $addRow('items', {
      name: row.name,
      price: row.price,
      quantity: 1,
    });
  });
  ElMessage.success('加载完成');
});`,
      }),
    },
    {
      key: 'runWorkflow',
      labelKey: 'form-design.customBlock.unifiedEditor.demos.runWorkflow.label',
      descKey: 'form-design.customBlock.unifiedEditor.demos.runWorkflow.desc',
      document: composeCustomBlockScriptDocument({
        templateHtml: `<div class="custom-block">
  <button type="button" data-action="run-workflow" class="el-button el-button--primary">
    触发流程编排
  </button>
  <p class="workflow-tip">同步状态：{{ model.sync_status || '未同步' }}</p>
</div>`,
        mountedScript: `$container.addEventListener('click', async (e) => {
  const btn = e.target.closest('[data-action="run-workflow"]');
  if (!btn) return;

  try {
    await ElMessageBox.confirm('确认触发流程编排？', '提示', {
      type: 'warning',
    });
  } catch {
    return;
  }

  const run = await $runWorkflow('order_sync', {
    customer_id: model.customer_id,
    order_id: model.id,
    amount: model.amount,
  });

  if (run.outputs?.status) {
    $setValue('sync_status', run.outputs.status);
  }
  if (run.outputs?.message) {
    $setValue('sync_message', run.outputs.message);
  }
  $setValue('sync_time', new Date().toLocaleString());
  ElMessage.success('流程执行完成');
});`,
      }),
    },
    {
      key: 'runRequest',
      labelKey: 'form-design.customBlock.unifiedEditor.demos.runRequest.label',
      descKey: 'form-design.customBlock.unifiedEditor.demos.runRequest.desc',
      document: composeCustomBlockScriptDocument({
        templateHtml: `<div class="custom-block">
  <button type="button" data-action="load-order" class="el-button el-button--primary">
    加载关联订单
  </button>
  <p class="order-tip">订单名称：{{ model.order_name || '—' }}</p>
</div>`,
        mountedScript: `$container.addEventListener('click', async (e) => {
  const btn = e.target.closest('[data-action="load-order"]');
  if (!btn) return;

  const res = await $request.get('/api/online_dev/form-data/order_form/list', {
    params: {
      page: 1,
      page_size: 1,
      customer_id: model.customer_id,
    },
  });

  const first = res?.items?.[0];
  if (first) {
    $setValue('order_name', first.name || first.order_name || '');
    ElMessage.success('加载完成');
  } else {
    ElMessage.warning('未找到订单');
  }
});`,
      }),
    },
    {
      key: 'fieldControl',
      labelKey: 'form-design.customBlock.unifiedEditor.demos.fieldControl.label',
      descKey: 'form-design.customBlock.unifiedEditor.demos.fieldControl.desc',
      document: composeCustomBlockScriptDocument({
        templateHtml: `<div class="custom-block">
  <button type="button" data-action="enter-edit" class="el-button el-button--primary">
    进入编辑
  </button>
  <button type="button" data-action="lock" class="el-button">
    锁定字段
  </button>
</div>`,
        mountedScript: `$container.addEventListener('click', (e) => {
  const btn = e.target.closest('[data-action]');
  if (!btn) return;

  if (btn.dataset.action === 'enter-edit') {
    $show('approve_section');
    $enable('amount');
    $enable('remark');
    $hide('draft_tip');
    ElMessage.success('已进入编辑模式');
  }
  if (btn.dataset.action === 'lock') {
    $disable('amount');
    $disable('remark');
    ElMessage.info('字段已锁定');
  }
});`,
      }),
    },
    {
      key: 'dynamicRequired',
      labelKey: 'form-design.customBlock.unifiedEditor.demos.dynamicRequired.label',
      descKey: 'form-design.customBlock.unifiedEditor.demos.dynamicRequired.desc',
      document: composeCustomBlockScriptDocument({
        templateHtml: `<fd-field type="select" field="type" label="类型"
  props='{"clearable":true}'
  options='[{"label":"个人","value":"person"},{"label":"公司","value":"company"}]'></fd-field>

<fd-field type="input" field="gender" label="性别"
  props='{"clearable":true,"placeholder":"请输入性别"}'></fd-field>`,
        updatedScript: `$setRequired('gender', model.type === 'person');`,
      }),
    },
    {
      key: 'dynamicCard',
      labelKey: 'form-design.customBlock.unifiedEditor.demos.dynamicCard.label',
      descKey: 'form-design.customBlock.unifiedEditor.demos.dynamicCard.desc',
      document: composeCustomBlockScriptDocument({
        templateHtml: `<div class="custom-block card">
  <h4>{{ model.customer_name || '未选择客户' }}</h4>
  <p>等级：{{ model.level || '—' }}</p>
  <p class="amount-line">金额：{{ model.amount || 0 }}</p>
</div>`,
        mountedScript: `// 挂载时可做额外 DOM 美化
const amountLine = $container.querySelector('.amount-line');
if (amountLine && Number(model.amount) > 10000) {
  amountLine.style.color = 'var(--el-color-danger)';
}`,
        updatedScript: `// 请在属性面板配置 scriptDeps: customer_name, level, amount
const amountLine = $container.querySelector('.amount-line');
if (amountLine) {
  amountLine.style.color =
    Number(model.amount) > 10000 ? 'var(--el-color-danger)' : '';
}`,
      }),
    },
    {
      key: 'themeAware',
      labelKey: 'form-design.customBlock.unifiedEditor.demos.themeAware.label',
      descKey: 'form-design.customBlock.unifiedEditor.demos.themeAware.desc',
      document: composeCustomBlockScriptDocument({
        templateHtml: `<div class="theme-card">
  <div class="theme-card__title">主题自适应卡片</div>
  <p class="theme-label">当前主题：—</p>
  <p>金额：{{ model.amount || 0 }}</p>
</div>`,
        styleCss: `.theme-card {
  padding: 12px 14px;
  border-radius: 8px;
  color: var(--el-text-color-primary);
  background: var(--el-fill-color-light);
  border: 1px solid var(--el-border-color-lighter);
}
.theme-card__title {
  margin-bottom: 8px;
  font-weight: 600;
}
.theme-label {
  color: var(--el-text-color-secondary);
}`,
        mountedScript: `const label = $container.querySelector('.theme-label');
const syncLabel = (scheme) => {
  if (label) {
    label.textContent =
      '当前主题：' + (scheme || $getColorScheme()) +
      ($isDark() ? '（暗色）' : '（亮色）');
  }
};
syncLabel();
const off = $onThemeChange((scheme) => syncLabel(scheme));
$container.__themeOff = off;`,
        updatedScript: `const label = $container.querySelector('.theme-label');
if (label) {
  label.textContent =
    '当前主题：' + $getColorScheme() + ($isDark() ? '（暗色）' : '（亮色）');
}`,
        unmountedScript: `if (typeof $container.__themeOff === 'function') {
  $container.__themeOff();
  $container.__themeOff = null;
}`,
      }),
    },
    {
      key: 'fdFieldDeclarative',
      labelKey: 'form-design.customBlock.unifiedEditor.demos.fdFieldDeclarative.label',
      descKey: 'form-design.customBlock.unifiedEditor.demos.fdFieldDeclarative.desc',
      document: getFdFieldDeclarativeDemoDocument(),
    },
  ];
}

export function getCustomBlockScriptSnippets(): CustomBlockScriptSnippet[] {
  return [
    {
      key: 'bindClick',
      labelKey: 'form-design.customBlock.unifiedEditor.snippets.bindClick',
      code: `$container.addEventListener('click', async (e) => {
  const btn = e.target.closest('[data-action="my-action"]');
  if (!btn) return;
  // 在此编写点击逻辑
  ElMessage.success('按钮已点击');
});`,
    },
    {
      key: 'setValues',
      labelKey: 'form-design.customBlock.unifiedEditor.snippets.setValues',
      code: `$setValues({
  status: '已审核',
  approve_time: new Date().toLocaleString(),
});`,
    },
    {
      key: 'queryDom',
      labelKey: 'form-design.customBlock.unifiedEditor.snippets.queryDom',
      code: `const el = $container.querySelector('.my-class');
if (el) {
  el.textContent = model.status || '';
}`,
    },
    {
      key: 'subTableSum',
      labelKey: 'form-design.customBlock.unifiedEditor.snippets.subTableSum',
      code: `const rows = $getSubTable('items');
const total = rows.reduce(
  (sum, row) => sum + (Number(row.amount) || 0),
  0,
);
$setValue('total_amount', total);`,
    },
    {
      key: 'confirmBox',
      labelKey: 'form-design.customBlock.unifiedEditor.snippets.confirmBox',
      code: `await ElMessageBox.confirm('确认执行此操作？', '提示', {
  type: 'warning',
});`,
    },
    {
      key: 'runWorkflow',
      labelKey: 'form-design.customBlock.unifiedEditor.snippets.runWorkflow',
      code: `const run = await $runWorkflow('order_sync', {
  customer_id: model.customer_id,
});
if (run.outputs?.status) {
  $setValue('sync_status', run.outputs.status);
}`,
    },
    {
      key: 'runRequest',
      labelKey: 'form-design.customBlock.unifiedEditor.snippets.runRequest',
      code: `const res = await $request.get('/api/online_dev/form-data/order_form/list', {
  params: { customer_id: model.customer_id, page: 1, page_size: 10 },
});
if (res?.items?.length) {
  $setValue('order_name', res.items[0].name);
}`,
    },
    {
      key: 'fdIcon',
      labelKey: 'form-design.customBlock.unifiedEditor.snippets.fdIcon',
      code: `<fd-icon icon="lucide:graduation-cap" class="size-8"></fd-icon>`,
    },
    {
      key: 'renderIcon',
      labelKey: 'form-design.customBlock.unifiedEditor.snippets.renderIcon',
      code: `const iconHtml = await $renderIcon('lucide:check', { size: 20, color: '#67c23a' });
const badge = $container.querySelector('.badge');
if (badge) badge.innerHTML = iconHtml;`,
    },
    {
      key: 'themeAware',
      labelKey: 'form-design.customBlock.unifiedEditor.snippets.themeAware',
      code: `// CSS 优先用 var(--el-*)；脚本可读取/订阅主题
const scheme = $getColorScheme(); // 'light' | 'dark'
const dark = $isDark();
const off = $onThemeChange((next) => {
  console.log('theme ->', next);
});
// 在 <script unmounted> 中调用 off()`,
    },
    {
      key: 'dynamicRequired',
      labelKey: 'form-design.customBlock.unifiedEditor.snippets.dynamicRequired',
      code: `$setRequired('gender', model.type === 'person');`,
    },
  ];
}

export function getDefaultCustomBlockScriptDemo(): CustomBlockScriptDemo {
  return getCustomBlockScriptDemos()[0]!;
}
