import {
  FD_FIELD_SUPPORTED_TYPES,
  FD_FIELD_TYPES_WITHOUT_FIELD,
  isFdFieldContainerType,
} from './fdFieldTypes';
import {
  ALL_MATERIAL_CATALOG,
  type MaterialComponentCatalogItem,
} from './materialComponentCatalog';

/** FormItemSchema 顶层字段 → fd-field HTML 属性（kebab-case） */
export const FD_FIELD_SCHEMA_ATTR_DOCS: Array<{
  attr: string;
  schemaKey: string;
  description: string;
}> = [
  { attr: 'type', schemaKey: 'type', description: '组件类型（必填）' },
  { attr: 'field', schemaKey: 'field', description: '绑定字段名（布局/展示类可无）' },
  { attr: 'label', schemaKey: 'label', description: '标签文本' },
  { attr: 'id', schemaKey: 'id', description: '组件唯一 ID（可选，缺省自动生成）' },
  {
    attr: 'props',
    schemaKey: 'props',
    description: '组件属性 JSON 对象，键与属性面板 props 完全一致',
  },
  {
    attr: 'rules',
    schemaKey: 'rules',
    description: 'Element Plus 校验规则 JSON 数组（required/type/email 等）',
  },
  {
    attr: 'reg-list',
    schemaKey: 'regList',
    description: '自定义正则校验 JSON 数组：[{"pattern":"^...$","message":"..."}]',
  },
  {
    attr: 'options',
    schemaKey: 'options',
    description: '静态选项 JSON 数组（select/radio/checkbox/cascader/tree-select/transfer）',
  },
  {
    attr: 'data-source',
    schemaKey: 'dataSource',
    description: '动态数据源 JSON（dict/api/formData/dataSource）；静态选项时不要设置',
  },
  {
    attr: 'show-condition',
    schemaKey: 'showCondition',
    description: '显示条件表达式，如 model.status === "1"',
  },
  {
    attr: 'hide-condition',
    schemaKey: 'hideCondition',
    description: '隐藏条件表达式',
  },
  {
    attr: 'required-condition',
    schemaKey: 'requiredCondition',
    description: '必填条件表达式：开启必填后仅在条件为真时必填',
  },
  { attr: 'is-hidden', schemaKey: 'isHidden', description: '布尔，直接隐藏组件' },
  { attr: 'hide-label', schemaKey: 'hideLabel', description: '布尔，隐藏标签' },
  {
    attr: 'label-position',
    schemaKey: 'labelPosition',
    description: '标签对齐：left | right | top',
  },
  { attr: 'default-value', schemaKey: 'defaultValue', description: '默认值' },
  {
    attr: 'default-value-mode',
    schemaKey: 'defaultValueMode',
    description: '默认值方式：value | index',
  },
  {
    attr: 'ai-ocr-config',
    schemaKey: 'aiOcrConfig',
    description: 'AI 识图 OCR 配置（ai-image-ocr 专用）',
  },
  {
    attr: 'table-selector-config',
    schemaKey: 'tableSelectorConfig',
    description: '表格选择器配置（table-selector 专用）',
  },
  {
    attr: 'form-selector-config',
    schemaKey: 'formSelectorConfig',
    description: '表单选择器配置（form-selector 专用）',
  },
  {
    attr: 'transfer-config',
    schemaKey: 'transferConfig',
    description: '穿梭框 minSelected/maxSelected 配置',
  },
];

const VALIDATION_GUIDE = `
## 校验与正则（与表单设计器属性面板一致）
- 自定义正则校验必须使用 reg-list，不要写在 rules.pattern 或 props 里
- reg-list 格式：[{"pattern": "^正则$", "message": "错误提示"}]，反斜杠需 JSON 转义
- 内置类型校验用 rules：[{"type":"email","message":"邮箱格式不正确","trigger":"blur"}]
- 必填：props 中设置 "required": true，或 rules:[{"required":true,"message":"不能为空","trigger":"blur"}]
- 条件必填：开启必填后设置 required-condition 表达式（如 model.type === "company"），仅在条件为真时必填

## 运行时 field props（$setFieldProp / $getFieldProp）
- 运行态通过脚本覆盖 fd-field props，不修改设计 JSON；写入 formData.__fieldStates__[field].props
- API：$setFieldProp(field, key, value) / $getFieldProp(field, key) / $setFieldProps(field, obj) / $resetFieldProp(field, key?) / $setRequired(field, bool)
- 典型场景：字段 A 决定字段 B 是否必填 → updated 脚本中 $setRequired('gender', model.type === 'person')，并配置 scriptDeps: type
- $getFieldProp 返回有效值（override ?? schema.props[key]）；value 为 undefined 时删除覆盖
- v1 仅主表 field 名；不可覆盖 type/field/id/label；显隐用 $show/$hide，禁用用 $disable/$enable
- 适合 required、placeholder、clearable、readonly；设计预览不执行脚本，请在运行态验证

## 选择类组件静态选项
- 静态选项使用 options 数组，格式 [{"label":"显示","value":"值"}]
- 静态选项不要设置 data-source
- cascader/tree-select 的 options 项可含 children 嵌套
- 仅用户要求字典/接口/表单数据源时才设置 data-source（type: dict|api|formData|dataSource）

## data-source 结构示例
{"type":"dict","dictCode":"gender"}
{"type":"formData","formCode":"order","formLabelFields":["code","name"],"formLabelSeparator":"-","formLabelField":"code","formValueField":"id"}
`.trim();

const CONTAINER_GUIDE = `
## 容器嵌套语法（fd-field 内）
- grid: <fd-field type="grid" props='{"gutter":16}'><fd-col span="12">...</fd-col></fd-field>
- sub-table: 子列直接用嵌套 fd-field，field 为子表绑定字段
- tabs: <fd-tab-pane label="标题" name="唯一名">内嵌 fd-field</fd-tab-pane>
- collapse: <fd-collapse-item title="标题" name="唯一名">...</fd-collapse-item>
- zq-collapse: 单面板容器，props: title/defaultExpanded/variant/arrowPosition，直接嵌套 fd-field（无需 fd-collapse-item）
- steps: <fd-step-pane title="步骤" name="唯一名" description="">...</fd-step-pane>
- button-dropdown: <fd-menu-item label="菜单" action-type="script" action-script="..." props='{}' />

## zq-tabs 与 tabs 区别（重要）
- zq-tabs：胶囊式标签页，items 用 fd-tab-pane，可设 icon="lucide:user"，props: vertical/width/itemWidth
- tabs：Element Plus 标签页，props: type(card/border-card)/tabPosition，不要用 zq-tabs 的 vertical 等 props

## zq-collapse 与 collapse 区别（重要）
- zq-collapse：ZQ 单面板折叠，children 直接嵌套字段，props: title/defaultExpanded/variant(border|background|plain)/arrowPosition(left|right)
- collapse：Element Plus 多面板折叠，items 用 fd-collapse-item，props: accordion
`.trim();

function serializeForGuide(value: unknown): string {
  return JSON.stringify(value, null, 2);
}

function describeCatalogItem(item: MaterialComponentCatalogItem): string {
  const lines: string[] = [];
  const needsField = !FD_FIELD_TYPES_WITHOUT_FIELD.has(item.type);
  lines.push(`### type="${item.type}"`);
  lines.push(`- 需要 field：${needsField ? '是' : '否（布局/展示类）'}`);
  lines.push(`- 是否容器：${isFdFieldContainerType(item.type) ? '是' : '否'}`);
  lines.push('- props 默认值（属性面板对齐）：');
  lines.push('```json');
  lines.push(serializeForGuide(item.props));
  lines.push('```');

  if (item.options !== undefined) {
    lines.push('- options 默认结构：');
    lines.push('```json');
    lines.push(serializeForGuide(item.options));
    lines.push('```');
  }
  if (item.dataSource !== undefined) {
    lines.push('- data-source 默认结构：');
    lines.push('```json');
    lines.push(serializeForGuide(item.dataSource));
    lines.push('```');
  }
  if (item.transferConfig !== undefined) {
    lines.push('- transfer-config：');
    lines.push('```json');
    lines.push(serializeForGuide(item.transferConfig));
    lines.push('```');
  }
  if (item.aiOcrConfig !== undefined) {
    lines.push('- ai-ocr-config 默认结构：');
    lines.push('```json');
    lines.push(serializeForGuide(item.aiOcrConfig));
    lines.push('```');
  }
  if (item.tableSelectorConfig !== undefined) {
    lines.push('- table-selector-config 默认结构：');
    lines.push('```json');
    lines.push(serializeForGuide(item.tableSelectorConfig));
    lines.push('```');
  }
  if (item.formSelectorConfig !== undefined) {
    lines.push('- form-selector-config 默认结构：');
    lines.push('```json');
    lines.push(serializeForGuide(item.formSelectorConfig));
    lines.push('```');
  }
  if (item.columns !== undefined) {
    lines.push('- 容器结构：columns[{span, children[]}]，模板中用 fd-col span="12"');
  }
  if (item.items !== undefined) {
    lines.push('- 容器结构：items[]，模板中用 fd-tab-pane / fd-collapse-item / fd-step-pane / fd-menu-item');
    lines.push('```json');
    lines.push(serializeForGuide(item.items.slice(0, 1)));
    lines.push('```');
  }
  if (item.children !== undefined) {
    lines.push('- 容器结构：直接嵌套 fd-field 作为 children（sub-table）');
  }

  lines.push('- fd-field 示例：');
  const fieldAttr = needsField ? ` field="example_field"` : '';
  const labelAttr = item.type === 'alert' || item.type === 'title' ? '' : ` label="示例"`;
  lines.push(
    `<fd-field type="${item.type}"${fieldAttr}${labelAttr} props='${JSON.stringify(item.props)}' />`,
  );
  lines.push('');
  return lines.join('\n');
}

/** 生成供 AI 使用的 fd-field 全量组件属性参考（Markdown 文本） */
export function buildFdFieldAIComponentGuide(): string {
  const lines: string[] = [];

  lines.push('## fd-field 组件属性参考（与在线设计属性面板完全对齐）');
  lines.push('');
  lines.push(`支持的 type 共 ${FD_FIELD_SUPPORTED_TYPES.length} 种：`);
  lines.push(FD_FIELD_SUPPORTED_TYPES.join('、'));
  lines.push('');
  lines.push('### fd-field 通用 HTML 属性（对应 FormItemSchema 顶层字段）');
  for (const doc of FD_FIELD_SCHEMA_ATTR_DOCS) {
    lines.push(`- **${doc.attr}** → ${doc.schemaKey}：${doc.description}`);
  }
  lines.push('');
  lines.push(VALIDATION_GUIDE);
  lines.push('');
  lines.push(CONTAINER_GUIDE);
  lines.push('');
  lines.push('## 各组件 type 详细属性（props 与属性面板默认值一致）');
  lines.push('');

  for (const item of ALL_MATERIAL_CATALOG) {
    lines.push(describeCatalogItem(item));
  }

  return lines.join('\n');
}

/** 生成 JSON 载荷（供后端 Python 节点加载） */
export function buildFdFieldAIComponentGuidePayload() {
  return {
    version: 1,
    generatedFrom: 'materialComponentCatalog.ts',
    typesCount: FD_FIELD_SUPPORTED_TYPES.length,
    supportedTypes: [...FD_FIELD_SUPPORTED_TYPES],
    guideText: buildFdFieldAIComponentGuide(),
  };
}
