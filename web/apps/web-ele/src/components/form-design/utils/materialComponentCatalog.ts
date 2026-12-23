/**
 * 表单组件库默认配置（与 MaterialPanel / 属性面板 props 默认值对齐）
 * 供物料面板、fd-field AI 参考、表单校验等共用。
 */

export interface MaterialComponentCatalogItem {
  type: string;
  props: Record<string, unknown>;
  options?: Array<{ label: string; value: unknown; children?: unknown[] }>;
  dataSource?: Record<string, unknown>;
  children?: MaterialComponentCatalogItem[];
  columns?: Array<{ span: number; children: MaterialComponentCatalogItem[] }>;
  items?: Array<Record<string, unknown>>;
  aiOcrConfig?: Record<string, unknown>;
  tableSelectorConfig?: Record<string, unknown>;
  formSelectorConfig?: Record<string, unknown>;
  transferConfig?: Record<string, unknown>;
}

/** 属性面板通用 placeholder 默认值（zh-CN） */
export const CATALOG_PLACEHOLDER = '请输入';

const DEFAULT_OPTIONS = [
  { label: '选项 1', value: 1 },
  { label: '选项 2', value: 2 },
];

const CASCADER_OPTIONS = [
  {
    label: '选项 1',
    value: 1,
    children: [
      { label: '子项 1', value: 11, children: [] },
      { label: '子项 2', value: 12, children: [] },
    ],
  },
  { label: '选项 2', value: 2, children: [] },
];

export const BASIC_MATERIAL_CATALOG: MaterialComponentCatalogItem[] = [
  {
    type: 'input',
    props: {
      placeholder: CATALOG_PLACEHOLDER,
      clearable: true,
      width: '100%',
      readonly: false,
      disabled: false,
      maxlength: null,
      showWordLimit: true,
      showPassword: false,
    },
  },
  {
    type: 'textarea',
    props: {
      type: 'textarea',
      placeholder: CATALOG_PLACEHOLDER,
      rows: 3,
      width: '100%',
      readonly: false,
      disabled: false,
      maxlength: null,
      showWordLimit: true,
    },
  },
  {
    type: 'rich-text',
    props: {
      placeholder: CATALOG_PLACEHOLDER,
      minHeight: 200,
      maxHeight: 500,
      width: '100%',
      disabled: false,
      toolbarConfig: {
        insert: {
          link: true,
          image: true,
          table: true,
          attachment: false,
          video: false,
        },
      },
    },
  },
  {
    type: 'select',
    props: {
      placeholder: CATALOG_PLACEHOLDER,
      clearable: true,
      width: '100%',
      disabled: false,
      filterable: false,
      multiple: false,
      collapseTags: false,
    },
    options: DEFAULT_OPTIONS,
  },
  {
    type: 'cascader',
    props: {
      placeholder: CATALOG_PLACEHOLDER,
      clearable: true,
      disabled: false,
      separator: '/',
      filterable: false,
      emitPath: false,
      checkStrictly: false,
      width: '100%',
    },
    options: CASCADER_OPTIONS,
  },
  {
    type: 'tree-select',
    props: {
      placeholder: CATALOG_PLACEHOLDER,
      clearable: true,
      disabled: false,
      multiple: false,
      showCheckbox: false,
      checkStrictly: false,
      filterable: false,
      checkOnClickNode: true,
      width: '100%',
    },
    options: CASCADER_OPTIONS,
  },
  {
    type: 'radio',
    props: { disabled: false, border: false },
    options: DEFAULT_OPTIONS,
  },
  {
    type: 'checkbox',
    props: { disabled: false, border: false },
    options: DEFAULT_OPTIONS,
  },
  {
    type: 'transfer',
    props: {
      filterable: true,
      filterPlaceholder: '',
      titles: ['列表 1', '列表 2'],
      buttonTexts: [],
      targetOrder: 'original',
      width: '100%',
      panelHeight: 300,
      disabled: false,
      propAliases: { key: 'value', label: 'label', disabled: 'disabled' },
    },
    transferConfig: {},
    options: [
      { label: '选项 1', value: 1 },
      { label: '选项 2', value: 2 },
      { label: '选项 3', value: 3 },
    ],
  },
  {
    type: 'date',
    props: {
      placeholder: CATALOG_PLACEHOLDER,
      type: 'date',
      format: 'YYYY-MM-DD',
      valueFormat: 'YYYY-MM-DD',
      width: '100%',
      clearable: true,
      disabled: false,
      readonly: false,
      rangeSeparator: '-',
      startPlaceholder: '开始日期',
      endPlaceholder: '结束日期',
      editable: true,
      defaultNow: false,
    },
  },
  {
    type: 'input-number',
    props: {
      min: 0,
      max: 100,
      step: 1,
      width: '100%',
      disabled: false,
      precision: 0,
      controls: true,
      controlsPosition: '',
    },
  },
  {
    type: 'time',
    props: {
      placeholder: CATALOG_PLACEHOLDER,
      format: 'HH:mm:ss',
      valueFormat: 'HH:mm:ss',
      width: '100%',
      clearable: true,
      disabled: false,
      readonly: false,
      arrowControl: false,
      defaultNow: false,
    },
  },
  {
    type: 'switch',
    props: {
      activeText: '',
      inactiveText: '',
      disabled: false,
      width: 40,
      inlinePrompt: false,
    },
  },
  {
    type: 'slider',
    props: {
      min: 0,
      max: 100,
      step: 1,
      width: '100%',
      disabled: false,
      range: false,
      showStops: false,
      showInput: false,
    },
  },
  {
    type: 'alert',
    props: {
      title: '节点标题',
      type: 'info',
      description: '',
      showIcon: true,
      closable: false,
      center: false,
    },
  },
  {
    type: 'rate',
    props: {
      max: 5,
      disabled: false,
      allowHalf: false,
      showScore: false,
    },
  },
  {
    type: 'color',
    props: { disabled: false, showAlpha: false },
  },
];

export const ADVANCED_MATERIAL_CATALOG: MaterialComponentCatalogItem[] = [
  {
    type: 'dept-selector',
    props: {
      placeholder: CATALOG_PLACEHOLDER,
      multiple: false,
      clearable: true,
      disabled: false,
      filterable: true,
      selectionScope: { type: 'all' },
    },
  },
  {
    type: 'user-selector',
    props: {
      placeholder: CATALOG_PLACEHOLDER,
      multiple: false,
      clearable: true,
      disabled: false,
      filterable: true,
      displayMode: 'select',
      selectionScope: { type: 'all' },
    },
  },
  {
    type: 'role-selector',
    props: {
      placeholder: CATALOG_PLACEHOLDER,
      multiple: false,
      clearable: true,
      disabled: false,
      filterable: true,
    },
  },
  {
    type: 'post-selector',
    props: {
      placeholder: CATALOG_PLACEHOLDER,
      multiple: false,
      clearable: true,
      disabled: false,
      filterable: true,
    },
  },
  {
    type: 'cron-selector',
    props: {
      placeholder: 'Cron 表达式',
      hideSecond: true,
      hideYear: true,
    },
  },
  {
    type: 'image-selector',
    props: {
      placeholder: CATALOG_PLACEHOLDER,
      multiple: false,
      disabled: false,
      clearable: true,
      maxSize: 10,
      gridColumns: 4,
      enableCrop: false,
      aspectRatioPreset: '',
      aspectRatioWidth: 16,
      aspectRatioHeight: 9,
      aspectRatioMode: 'validate',
      aspectRatioTolerance: 0.02,
      cropShape: 'rect',
      showRecentFiles: true,
    },
  },
  {
    type: 'image-compress-upload',
    props: {
      // 故意不设 placeholder：留空才会用组件自带的三段式投放区提示
      // 默认单选：要传多张必须在属性面板里显式打开「多选」
      multiple: false,
      limit: 9,
      disabled: false,
      compress: true,
      quality: 0.8,
      maxWidth: 1920,
      maxHeight: 1920,
      targetSize: 0,
      fileMaxSize: 10,
      outputType: 'auto',
      autoUpload: true,
      valueType: 'id',
      listenPaste: true,
      // 默认关：分辨率 / 压缩比 / 体积对比是调试压缩效果用的，常态显示会撑高卡片
      showCompressInfo: false,
      source: 'form',
    },
  },
  {
    type: 'file-selector',
    props: {
      placeholder: CATALOG_PLACEHOLDER,
      multiple: false,
      disabled: false,
      clearable: true,
      maxSize: 100,
      showIcon: true,
      showSize: true,
      displayMode: 'popover',
      limit: 9,
      accept: [],
      showRecentFiles: true,
      enableFileTemplate: false,
      templateFileId: '',
      templateFileName: '',
      templateDownloadText: '',
    },
  },
  {
    type: 'sub-table',
    children: [],
    props: {
      stripe: true,
      showIndex: true,
      summary: false,
      addable: true,
      deletable: true,
      showSortButtons: false,
      displayMode: 'table',
      tableEditMode: 'inline',
      cardCollapsible: false,
      cardDefaultCollapsed: false,
      cardsPerRow: 1,
      cardFieldsPerRow: 1,
      nestHostOnly: false,
      nestedChildTables: [],
    },
  },
  {
    type: 'current-user',
    props: {
      displayField: 'nickname',
      valueField: 'realName',
      showAvatar: false,
      disabled: true,
      placeholder: '当前用户',
      fillMode: 'onCreate',
    },
  },
  {
    type: 'code-generator',
    props: {
      ruleVersion: 2,
      segments: [
        { id: 'year-default', type: 'year', yearFormat: 'YYYY' },
        {
          id: 'serial-default',
          type: 'serial',
          seqLength: 4,
          seqResetRule: 'by_composition',
        },
      ],
      separator: '',
      generateTrigger: 'deps_ready',
      reservedEnabled: true,
      prefix: '',
      generateMode: 'date_seq',
      dateFormat: 'YYYYMMDD',
      seqLength: 4,
      seqResetRule: 'daily',
      randomLength: 6,
      businessType: 'default',
      disabled: true,
      readonly: true,
      placeholder: '编码生成器',
      generateOnMount: true,
    },
  },
  {
    type: 'formula-input',
    props: {
      width: '100%',
      formula: '',
      precision: 2,
      disabled: true,
      placeholder: '公式输入',
      showFormula: true,
    },
  },
  {
    type: 'linked-field',
    props: {
      width: '100%',
      sourceField: '',
      displayField: '',
      placeholder: '关联字段',
      disabled: true,
    },
  },
  {
    type: 'region-selector',
    props: {
      level: 3,
      placeholder: '请选择省市区',
      clearable: true,
      showAllLevels: true,
      separator: '/',
      dataSource: 'api',
      lazy: true,
      checkStrictly: false,
      expandTrigger: 'click',
    },
  },
  {
    type: 'ai-image-ocr',
    props: {
      placeholder: CATALOG_PLACEHOLDER,
      multiple: false,
      disabled: false,
      clearable: true,
      maxSize: 10,
    },
    aiOcrConfig: {
      enabled: true,
      templateType: 'custom',
      acceptFileTypes: ['image'],
      outputSchema: [],
      fieldMapping: [],
      confirmMode: 'auto',
    },
  },
  {
    type: 'table-selector',
    props: {
      placeholder: '点击选择',
      multiple: false,
      disabled: false,
      clearable: true,
    },
    options: [],
    dataSource: {
      type: 'static',
      formCode: '',
      formLabelField: '',
      formLabelFields: [],
      formLabelSeparator: '-',
      formValueField: '',
    },
    tableSelectorConfig: {
      dialogTitle: '选择数据',
      dialogWidth: '800px',
      columns: [],
    },
  },
  {
    type: 'form-selector',
    props: {
      placeholder: '点击选择',
      multiple: false,
      disabled: false,
      clearable: true,
      dialogTitle: '选择数据',
      dialogWidth: '90%',
    },
    formSelectorConfig: {
      formCode: '',
      viewId: undefined,
      valueField: 'id',
      labelField: 'name',
      labelFields: ['name'],
      labelSeparator: '-',
    },
  },
  {
    type: 'signature-pad',
    props: {
      placeholder: '请签名',
      penColor: '#000000',
      penWidth: 2,
      backgroundColor: 'transparent',
      height: 200,
      disabled: false,
    },
  },
  {
    type: 'qrcode-generator',
    props: {
      placeholder: '二维码内容',
      dataSource: 'static',
      qrcodeType: 'text',
      size: 200,
      errorCorrectionLevel: 'M',
      foregroundColor: '#000000',
      backgroundColor: '#FFFFFF',
      margin: 2,
      showContent: false,
      enableDownload: false,
      enableCopy: false,
      disabled: false,
      vcardInfo: {},
      wifiInfo: { ssid: '', encryption: 'WPA', hidden: false },
    },
  },
  {
    type: 'barcode-generator',
    props: {
      placeholder: '条码内容',
      dataSource: 'static',
      format: 'code128',
      height: 80,
      width: 2,
      margin: 10,
      displayValue: true,
      lineColor: '#000000',
      backgroundColor: '#FFFFFF',
      showContent: false,
      enableDownload: false,
      enableCopy: false,
      disabled: false,
    },
  },
  {
    type: 'scan-input',
    props: {
      placeholder: '扫码输入',
      scanMode: 'all',
      autoClose: true,
      continuousScan: false,
      trimValue: true,
      uppercase: false,
      lowercase: false,
      dedupeInterval: 0,
      showManualInput: true,
      clearable: true,
      disabled: false,
    },
  },
  {
    type: 'code-editor',
    props: {
      language: 'javascript',
      theme: 'auto',
      height: 240,
      minHeight: 120,
      tabSize: 2,
      lineNumbers: true,
      lineWrapping: false,
      foldGutter: true,
      highlightActiveLine: true,
      bracketMatching: true,
      autocompletion: true,
      placeholder: '',
      readonly: false,
      disabled: false,
    },
  },
  {
    type: 'json-visual-editor',
    props: {
      height: 240,
      minHeight: 120,
      defaultMode: 'visual',
      displayMode: 'dialog',
      rootAsObject: true,
      visualMaxHeight: '360px',
      placeholder: '{}',
      readonly: false,
      disabled: false,
    },
  },
  {
    type: 'zq-mark',
    props: {
      placeholder: CATALOG_PLACEHOLDER,
      minHeight: 360,
      width: '100%',
      disabled: false,
      readonly: false,
      documentTitle: '',
      showChromeBar: true,
      showToolbar: true,
      showExport: true,
      showSourceToggle: true,
      showOutline: true,
      outlineDefaultVisible: false,
      outlineDefaultPosition: 'right',
    },
  },
];

export const LAYOUT_MATERIAL_CATALOG: MaterialComponentCatalogItem[] = [
  {
    type: 'grid',
    columns: [
      { span: 12, children: [] },
      { span: 12, children: [] },
    ],
    props: { gutter: 12, justify: 'start', align: 'top' },
  },
  {
    type: 'divider',
    props: {
      contentPosition: 'center',
      borderStyle: 'solid',
      direction: 'horizontal',
    },
  },
  {
    type: 'collapse',
    props: { accordion: false },
    items: [
      { title: '面板 1', name: '1', children: [] },
      { title: '面板 2', name: '2', children: [] },
    ],
  },
  {
    type: 'zq-collapse',
    props: {
      title: '折叠面板',
      defaultExpanded: true,
      variant: 'border',
      arrowPosition: 'left',
    },
    children: [],
  },
  {
    type: 'tabs',
    props: { type: '', tabPosition: 'top' },
    items: [
      { label: '标签 1', name: '1', children: [] },
      { label: '标签 2', name: '2', children: [] },
    ],
  },
  {
    type: 'zq-tabs',
    props: { vertical: false, width: 'fit-content', itemWidth: undefined },
    items: [
      { label: '标签 1', name: '1', icon: '', children: [] },
      { label: '标签 2', name: '2', icon: '', children: [] },
    ],
  },
  {
    type: 'title',
    props: {
      text: '标题',
      fontSize: 15,
      showBar: true,
      theme: 'primary',
      showBorder: false,
    },
  },
  {
    type: 'spacer',
    props: { height: 24 },
  },
  {
    type: 'steps',
    props: {
      direction: 'horizontal',
      alignCenter: false,
      simple: false,
      finishStatus: 'success',
      processStatus: 'process',
    },
    items: [
      { title: '步骤 1', description: '', name: '1', children: [] },
      { title: '步骤 2', description: '', name: '2', children: [] },
      { title: '步骤 3', description: '', name: '3', children: [] },
    ],
  },
  {
    type: 'button-dropdown',
    props: {
      triggerText: '下拉按钮',
      buttonType: 'primary',
      size: 'default',
      plain: false,
      block: false,
      disabled: false,
      trigger: 'click',
      placement: 'bottom-start',
    },
    items: [
      {
        id: 'menu_1',
        label: '菜单项 1',
        divided: false,
        disabled: false,
        actionType: 'none',
        actionUrl: '',
        actionScript: '',
        actionDataSourceCode: '',
        actionDataSourceParams: [],
        actionWorkflowId: '',
        actionWorkflowInputs: [],
        actionTemplateIds: [],
        actionAutoRefresh: true,
        actionPrintTemplateIds: [],
        actionPrintParams: {},
      },
    ],
  },
  {
    type: 'button',
    props: {
      buttonText: '按钮',
      buttonType: 'primary',
      size: 'default',
      plain: false,
      round: false,
      circle: false,
      disabled: false,
      block: false,
      icon: '',
      actionType: 'none',
      actionUrl: '',
      actionScript: '',
      actionDataSourceCode: '',
      actionDataSourceParams: [],
      actionWorkflowId: '',
      actionWorkflowInputs: [],
      actionTemplateIds: [],
      actionAutoRefresh: true,
      actionPrintTemplateIds: [],
      actionPrintParams: {},
    },
  },
  {
    type: 'custom-block',
    props: {
      renderMode: 'script',
      componentKey: '',
      componentProps: {},
      templateHtml: '',
      styleCss: '',
      mountedScript: '',
      updatedScript: '',
      scriptDeps: [],
      unmountedScript: '',
      minHeight: 80,
      showBorder: true,
      blockClass: '',
    },
  },
];

export const ALL_MATERIAL_CATALOG: MaterialComponentCatalogItem[] = [
  ...BASIC_MATERIAL_CATALOG,
  ...ADVANCED_MATERIAL_CATALOG,
  ...LAYOUT_MATERIAL_CATALOG,
];

export function getMaterialCatalogItem(
  type: string,
): MaterialComponentCatalogItem | undefined {
  return ALL_MATERIAL_CATALOG.find((item) => item.type === type);
}
