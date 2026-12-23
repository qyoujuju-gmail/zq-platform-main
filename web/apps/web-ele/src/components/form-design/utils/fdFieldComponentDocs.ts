import {
  FD_FIELD_TYPES_WITHOUT_FIELD,
  isFdFieldContainerType,
} from './fdFieldTypes';
import {
  ALL_MATERIAL_CATALOG,
  type MaterialComponentCatalogItem,
} from './materialComponentCatalog';
import { MATERIAL_LABEL_KEYS } from './materialPanelFromCatalog';
import { FD_FIELD_SCHEMA_ATTR_DOCS } from './fdFieldAIComponentGuide';
import { FD_FIELD_TYPE_GROUPS } from './fdFieldSnippets';

/** props 键 → form-design.attribute.* i18n 路径 */
export const FD_FIELD_PROP_I18N_MAP: Record<string, string> = {
  placeholder: 'form-design.attribute.placeholder',
  clearable: 'form-design.attribute.clearable',
  width: 'form-design.attribute.width',
  readonly: 'form-design.attribute.readonly',
  disabled: 'form-design.attribute.disabled',
  maxlength: 'form-design.attribute.maxlength',
  showWordLimit: 'form-design.attribute.showWordLimit',
  showPassword: 'form-design.attribute.password',
  rows: 'form-design.attribute.rows',
  minHeight: 'form-design.attribute.minHeight',
  maxHeight: 'form-design.attribute.maxHeight',
  filterable: 'form-design.attribute.filterable',
  multiple: 'form-design.attribute.multiple',
  collapseTags: 'form-design.attribute.collapseTags',
  filterPlaceholder: 'form-design.attribute.filterPlaceholder',
  panelHeight: 'form-design.attribute.panelHeight',
  targetOrder: 'form-design.attribute.targetOrder',
  titles: 'form-design.attribute.transferProps',
  format: 'form-design.attribute.datetime',
  valueFormat: 'form-design.attribute.datetime',
  rangeSeparator: 'form-design.attribute.dateRange',
  startPlaceholder: 'form-design.attribute.layout.startPlaceholder',
  endPlaceholder: 'form-design.attribute.layout.endPlaceholder',
  editable: 'form-design.attribute.editable',
  defaultNow: 'form-design.attribute.defaultNow',
  min: 'form-design.attribute.minRows',
  max: 'form-design.attribute.maxRows',
  step: 'form-design.attribute.showStops',
  precision: 'form-design.attribute.formulaProps',
  controls: 'form-design.attribute.controls',
  controlsPosition: 'form-design.attribute.controlsPosition',
  activeText: 'form-design.attribute.activeText',
  inactiveText: 'form-design.attribute.inactiveText',
  inlinePrompt: 'form-design.attribute.inlinePrompt',
  range: 'form-design.attribute.range',
  showStops: 'form-design.attribute.showStops',
  showInput: 'form-design.attribute.showInput',
  title: 'form-design.attribute.alertProps',
  description: 'form-design.attribute.helpContent',
  showIcon: 'form-design.attribute.showIcon',
  closable: 'form-design.attribute.closable',
  center: 'form-design.attribute.center',
  allowHalf: 'form-design.attribute.allowHalf',
  showScore: 'form-design.attribute.showScore',
  showAlpha: 'form-design.attribute.showAlpha',
  displayMode: 'form-design.attribute.displayMode',
  maxSize: 'form-design.attribute.maxSize',
  gridColumns: 'form-design.attribute.gridColumns',
  enableCrop: 'form-design.attribute.enableCrop',
  aspectRatioPreset: 'form-design.attribute.aspectRatioPreset',
  showRecentFiles: 'form-design.attribute.showRecentFiles',
  limit: 'form-design.attribute.maxCount',
  accept: 'form-design.attribute.accept',
  stripe: 'form-design.attribute.rowControl',
  showIndex: 'form-design.attribute.showIndex',
  summary: 'form-design.attribute.summary',
  addable: 'form-design.attribute.addable',
  deletable: 'form-design.attribute.deletable',
  showSortButtons: 'form-design.attribute.showSortButtons',
  displayField: 'form-design.attribute.linkedDisplayField',
  valueField: 'form-design.attribute.valueField',
  showAvatar: 'form-design.attribute.showAvatar',
  formula: 'form-design.attribute.formula',
  showFormula: 'form-design.attribute.showFormula',
  sourceField: 'form-design.attribute.linkedSourceField',
  level: 'form-design.attribute.level',
  showAllLevels: 'form-design.attribute.showAllLevels',
  lazy: 'form-design.attribute.formLazyLoad',
  dialogTitle: 'form-design.attribute.dialogTitle',
  dialogWidth: 'form-design.attribute.dialogWidth',
  penColor: 'form-design.signaturePad.penColor',
  penWidth: 'form-design.signaturePad.penWidth',
  backgroundColor: 'form-design.signaturePad.backgroundColor',
  height: 'form-design.attribute.height',
  dataSource: 'form-design.attribute.dataSourceType',
  qrcodeType: 'form-design.qrcode.type',
  size: 'form-design.attribute.size',
  showContent: 'form-design.qrcode.showContent',
  enableDownload: 'form-design.qrcode.enableDownload',
  enableCopy: 'form-design.qrcode.enableCopy',
  displayValue: 'form-design.barcode.displayValue',
  lineColor: 'form-design.barcode.lineColor',
  scanMode: 'form-design.scanInput.scanMode',
  autoClose: 'form-design.scanInput.autoClose',
  continuousScan: 'form-design.scanInput.continuousScan',
  trimValue: 'form-design.scanInput.trimValue',
  uppercase: 'form-design.scanInput.uppercase',
  lowercase: 'form-design.scanInput.lowercase',
  dedupeInterval: 'form-design.scanInput.dedupeInterval',
  showManualInput: 'form-design.scanInput.showManualInput',
  language: 'form-design.codeEditor.language',
  tabSize: 'form-design.codeEditor.tabSize',
  lineNumbers: 'form-design.codeEditor.lineNumbers',
  lineWrapping: 'form-design.codeEditor.lineWrapping',
  foldGutter: 'form-design.codeEditor.foldGutter',
  highlightActiveLine: 'form-design.codeEditor.highlightActiveLine',
  bracketMatching: 'form-design.codeEditor.bracketMatching',
  autocompletion: 'form-design.codeEditor.autocompletion',
  defaultMode: 'form-design.jsonVisualEditor.defaultMode',
  rootAsObject: 'form-design.jsonVisualEditor.rootAsObject',
  visualMaxHeight: 'form-design.jsonVisualEditor.visualMaxHeight',
  gutter: 'form-design.attribute.layout.gutter',
  justify: 'form-design.attribute.layout.justify',
  align: 'form-design.attribute.layout.align',
  contentPosition: 'form-design.attribute.contentPosition',
  borderStyle: 'form-design.attribute.borderStyle',
  direction: 'form-design.attribute.direction',
  accordion: 'form-design.attribute.layout.accordion',
  tabPosition: 'form-design.attribute.layout.tabPosition',
  vertical: 'form-design.attribute.layout.vertical',
  itemWidth: 'form-design.attribute.layout.itemWidth',
  text: 'form-design.attribute.titleText',
  fontSize: 'form-design.attribute.titleFontSize',
  showBar: 'form-design.attribute.titleShowBar',
  theme: 'form-design.attribute.titleTheme',
  showBorder: 'form-design.attribute.titleShowBorder',
  triggerText: 'form-design.attribute.buttonDropdown.triggerText',
  buttonType: 'form-design.attribute.buttonType',
  plain: 'form-design.attribute.buttonPlain',
  block: 'form-design.attribute.buttonBlock',
  trigger: 'form-design.attribute.buttonDropdown.trigger',
  placement: 'form-design.attribute.buttonDropdown.placement',
  buttonText: 'form-design.attribute.buttonText',
  round: 'form-design.attribute.buttonRound',
  actionType: 'form-design.attribute.buttonAction',
  actionScript: 'form-design.attribute.buttonScriptPlaceholder',
  renderMode: 'form-design.customBlock.renderMode',
  componentKey: 'form-design.customBlock.componentKey',
  templateHtml: 'form-design.customBlock.templateHtml',
  mountedScript: 'form-design.customBlock.mountedScript',
  updatedScript: 'form-design.customBlock.updatedScript',
  unmountedScript: 'form-design.customBlock.unmountedScript',
  scriptDeps: 'form-design.attribute.scriptDeps',
  blockClass: 'form-design.customBlock.blockClass',
};

export type FdFieldDocGroup = 'basic' | 'advanced' | 'layout';

export interface FdFieldPropDocRow {
  name: string;
  type: string;
  defaultValue: string;
  descriptionKey?: string;
}

export interface FdFieldTopLevelAttrDoc {
  attr: string;
  schemaKey: string;
  descriptionKey: string;
}

export interface FdFieldComponentDoc {
  type: string;
  group: FdFieldDocGroup;
  labelKey: string;
  needsField: boolean;
  isContainer: boolean;
  props: FdFieldPropDocRow[];
  topLevelAttrs: FdFieldTopLevelAttrDoc[];
  example: string;
  containerSyntaxKey?: string;
  hasOptions: boolean;
  hasDataSource: boolean;
  hasAiOcrConfig: boolean;
  hasTableSelectorConfig: boolean;
  hasFormSelectorConfig: boolean;
  hasTransferConfig: boolean;
}

function inferValueType(value: unknown): string {
  if (value === null) return 'null';
  if (Array.isArray(value)) return 'array';
  if (typeof value === 'object') return 'object';
  if (typeof value === 'boolean') return 'boolean';
  if (typeof value === 'number') return 'number';
  return 'string';
}

function formatDefaultValue(value: unknown): string {
  if (value === undefined) return '—';
  if (typeof value === 'string') {
    return value === '' ? '""' : JSON.stringify(value);
  }
  try {
    const text = JSON.stringify(value);
    return text.length > 80 ? `${text.slice(0, 77)}...` : text;
  } catch {
    return String(value);
  }
}

function flattenProps(props: Record<string, unknown>): FdFieldPropDocRow[] {
  return Object.entries(props).map(([key, value]) => ({
    name: key,
    type: inferValueType(value),
    defaultValue: formatDefaultValue(value),
    descriptionKey: FD_FIELD_PROP_I18N_MAP[key],
  }));
}

function getGroupForType(type: string): FdFieldDocGroup {
  for (const group of FD_FIELD_TYPE_GROUPS) {
    if ((group.types as readonly string[]).includes(type)) {
      return group.key;
    }
  }
  return 'basic';
}

const CONTAINER_SYNTAX_KEYS: Record<string, string> = {
  grid: 'form-design.customBlock.unifiedEditor.fdFieldDocs.containers.grid',
  'sub-table': 'form-design.customBlock.unifiedEditor.fdFieldDocs.containers.subTable',
  tabs: 'form-design.customBlock.unifiedEditor.fdFieldDocs.containers.tabs',
  'zq-tabs': 'form-design.customBlock.unifiedEditor.fdFieldDocs.containers.zqTabs',
  collapse: 'form-design.customBlock.unifiedEditor.fdFieldDocs.containers.collapse',
  'zq-collapse':
    'form-design.customBlock.unifiedEditor.fdFieldDocs.containers.zqCollapse',
  steps: 'form-design.customBlock.unifiedEditor.fdFieldDocs.containers.steps',
  'button-dropdown':
    'form-design.customBlock.unifiedEditor.fdFieldDocs.containers.buttonDropdown',
};

const COMMON_TOP_LEVEL_ATTRS = [
  'rules',
  'reg-list',
  'show-condition',
  'hide-condition',
  'is-hidden',
  'hide-label',
  'label-position',
  'default-value',
  'default-value-mode',
];

function buildTopLevelAttrs(
  item: MaterialComponentCatalogItem,
): FdFieldTopLevelAttrDoc[] {
  const keys = new Set<string>([
    'type',
    'field',
    'label',
    'props',
    ...COMMON_TOP_LEVEL_ATTRS,
  ]);
  if (item.options !== undefined) keys.add('options');
  if (item.dataSource !== undefined) keys.add('data-source');
  if (item.aiOcrConfig !== undefined) keys.add('ai-ocr-config');
  if (item.tableSelectorConfig !== undefined) keys.add('table-selector-config');
  if (item.formSelectorConfig !== undefined) keys.add('form-selector-config');
  if (item.transferConfig !== undefined) keys.add('transfer-config');

  return FD_FIELD_SCHEMA_ATTR_DOCS.filter((doc) => keys.has(doc.attr)).map(
    (doc) => ({
      attr: doc.attr,
      schemaKey: doc.schemaKey,
      descriptionKey: `form-design.customBlock.unifiedEditor.fdFieldDocs.schemaAttr.${doc.schemaKey}`,
    }),
  );
}

function buildExample(item: MaterialComponentCatalogItem): string {
  const needsField = !FD_FIELD_TYPES_WITHOUT_FIELD.has(item.type);
  const parts = [`<fd-field type="${item.type}"`];
  if (needsField && item.type !== 'button-dropdown') {
    parts.push(' field="example_field"');
  }
  if (!['alert', 'title', 'divider', 'spacer', 'button'].includes(item.type)) {
    parts.push(' label="示例"');
  }
  parts.push(` props='${JSON.stringify(item.props)}'`);
  if (item.options?.length) {
    parts.push(` options='${JSON.stringify(item.options.slice(0, 2))}'`);
  }
  if (item.type === 'grid') {
    return `${parts.join('')}>\n  <fd-col span="12">\n    <fd-field type="input" field="name" label="姓名" props='{"clearable":true}'></fd-field>\n  </fd-col>\n</fd-field>`;
  }
  if (item.type === 'sub-table') {
    return `${parts.join('')}>\n  <fd-field type="input" field="col_a" label="列A" props='{}'></fd-field>\n  <fd-field type="input-number" field="col_b" label="列B" props='{"min":0}'></fd-field>\n</fd-field>`;
  }
  if (item.type === 'tabs' || item.type === 'zq-tabs') {
    return `${parts.join('')}>\n  <fd-tab-pane label="页签1" name="tab1">\n    <fd-field type="input" field="name" label="姓名" props='{}'></fd-field>\n  </fd-tab-pane>\n</fd-field>`;
  }
  if (item.type === 'collapse') {
    return `${parts.join('')}>\n  <fd-collapse-item title="面板1" name="p1">\n    <fd-field type="input" field="name" label="姓名" props='{}'></fd-field>\n  </fd-collapse-item>\n</fd-field>`;
  }
  if (item.type === 'zq-collapse') {
    return `${parts.join('')}>\n  <fd-field type="input" field="name" label="姓名" props='{}'></fd-field>\n</fd-field>`;
  }
  if (item.type === 'steps') {
    return `${parts.join('')}>\n  <fd-step-pane title="步骤1" name="s1" description="">\n    <fd-field type="input" field="name" label="姓名" props='{}'></fd-field>\n  </fd-step-pane>\n</fd-field>`;
  }
  if (item.type === 'button-dropdown') {
    return `${parts.join('')}>\n  <fd-menu-item label="菜单项" action-type="script" action-script="// 点击逻辑"></fd-menu-item>\n</fd-field>`;
  }
  return `${parts.join('')}></fd-field>`;
}

export function buildFdFieldComponentDoc(
  item: MaterialComponentCatalogItem,
): FdFieldComponentDoc {
  return {
    type: item.type,
    group: getGroupForType(item.type),
    labelKey: MATERIAL_LABEL_KEYS[item.type] || item.type,
    needsField: !FD_FIELD_TYPES_WITHOUT_FIELD.has(item.type),
    isContainer: isFdFieldContainerType(item.type),
    props: flattenProps(item.props),
    topLevelAttrs: buildTopLevelAttrs(item),
    example: buildExample(item),
    containerSyntaxKey: CONTAINER_SYNTAX_KEYS[item.type],
    hasOptions: item.options !== undefined,
    hasDataSource: item.dataSource !== undefined,
    hasAiOcrConfig: item.aiOcrConfig !== undefined,
    hasTableSelectorConfig: item.tableSelectorConfig !== undefined,
    hasFormSelectorConfig: item.formSelectorConfig !== undefined,
    hasTransferConfig: item.transferConfig !== undefined,
  };
}

export function buildAllFdFieldComponentDocs(): FdFieldComponentDoc[] {
  return ALL_MATERIAL_CATALOG.map(buildFdFieldComponentDoc);
}

/** 组件文档抽屉中「明暗主题」独立菜单项 ID */
export const FD_FIELD_THEME_DOC_ID = '__theme__';

/** 组件文档抽屉中「运行时 props」独立菜单项 ID */
export const FD_FIELD_RUNTIME_PROP_DOC_ID = '__runtimeFieldProp__';

export const RUNTIME_FIELD_PROP_API_ROWS: Array<{
  name: string;
  descKey: string;
}> = [
  {
    name: '$setFieldProp(field, key, value)',
    descKey:
      'form-design.customBlock.unifiedEditor.fdFieldDocs.runtimeFieldProp.apiSetFieldProp',
  },
  {
    name: '$getFieldProp(field, key)',
    descKey:
      'form-design.customBlock.unifiedEditor.fdFieldDocs.runtimeFieldProp.apiGetFieldProp',
  },
  {
    name: '$setFieldProps(field, propsObj)',
    descKey:
      'form-design.customBlock.unifiedEditor.fdFieldDocs.runtimeFieldProp.apiSetFieldProps',
  },
  {
    name: '$resetFieldProp(field, key?)',
    descKey:
      'form-design.customBlock.unifiedEditor.fdFieldDocs.runtimeFieldProp.apiResetFieldProp',
  },
  {
    name: '$setRequired(field, required)',
    descKey:
      'form-design.customBlock.unifiedEditor.fdFieldDocs.runtimeFieldProp.apiSetRequired',
  },
  {
    name: '$show / $hide / $disable / $enable',
    descKey:
      'form-design.customBlock.unifiedEditor.fdFieldDocs.runtimeFieldProp.apiVisibility',
  },
];

export function getRuntimeFieldPropDocUpdatedExample(): string {
  return `$setRequired('gender', model.type === 'person');`;
}

export function getRuntimeFieldPropDocFullExample(): string {
  return `<template>
  <fd-field type="select" field="type" label="类型"
    props='{"clearable":true}'
    options='[{"label":"个人","value":"person"},{"label":"公司","value":"company"}]'></fd-field>

  <fd-field type="input" field="gender" label="性别"
    props='{"clearable":true,"placeholder":"请输入性别"}'></fd-field>
</template>

<script updated>
$setRequired('gender', model.type === 'person');
</script>`;
}

export const FD_FIELD_DOC_GROUPS: Array<{
  key: FdFieldDocGroup;
  labelKey: string;
}> = [
  { key: 'basic', labelKey: 'form-design.customBlock.unifiedEditor.fdField.typeBasic' },
  {
    key: 'advanced',
    labelKey: 'form-design.customBlock.unifiedEditor.fdField.typeAdvanced',
  },
  { key: 'layout', labelKey: 'form-design.customBlock.unifiedEditor.fdField.typeLayout' },
];
