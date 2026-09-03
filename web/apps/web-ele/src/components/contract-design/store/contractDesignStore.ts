import { computed, nextTick, ref } from 'vue';

import { defineStore } from 'pinia';
import { v4 as uuidv4 } from 'uuid';

// 合同元素类型
export type ContractElementType =
  | 'date-zone' // 日期区
  | 'divider' // 分割线
  | 'image' // 图片
  | 'page-break' // 分页符
  | 'paragraph' // 段落
  | 'rich-text' // 富文本
  | 'seal-zone' // 盖章区
  | 'signature-zone' // 签名区
  | 'table' // 表格
  | 'title' // 标题
  | 'variable'; // 变量占位符

// 变量类型
export type VariableType =
  | 'date' // 日期
  | 'money' // 金额
  | 'number' // 数字
  | 'select' // 选择
  | 'text'; // 文本

// 签署方类型
export type PartyType = 'party_a' | 'party_b' | 'party_c' | 'witness';

// 变量配置
export interface VariableConfig {
  code: string; // 变量编码
  name: string; // 变量名称
  type: VariableType; // 变量类型
  required: boolean; // 是否必填
  defaultValue?: string; // 默认值
  options?: { label: string; value: string }[]; // 选项（select类型）
  format?: string; // 格式（日期/金额）
}

// 签名区配置
export interface SignatureConfig {
  partyType: PartyType; // 签署方
  partyLabel: string; // 签署方标签
  showDate: boolean; // 显示签署日期
  showSeal: boolean; // 显示印章位置
  required: boolean; // 是否必签
}

// 表格列配置
export interface TableColumnConfig {
  key: string;
  title: string;
  width?: number;
  align?: 'center' | 'left' | 'right';
}

// 合同元素
export interface ContractElement {
  id: string;
  type: ContractElementType;
  props: Record<string, any>;
  // 变量配置
  variable?: VariableConfig;
  // 签名配置
  signature?: SignatureConfig;
  // 表格配置
  tableColumns?: TableColumnConfig[];
  tableData?: Record<string, any>[];
}

// 合同模板配置
export interface ContractTemplateConfig {
  id: string;
  name: string;
  code: string;
  category: string;
  description: string;
  // 页面设置
  pageSize: 'A4' | 'A5' | 'Letter';
  pageMargin: { bottom: number; left: number; right: number; top: number };
  // 元素列表
  elements: ContractElement[];
  // 变量定义
  variables: VariableConfig[];
  // 签署方定义
  parties: { label: string; required: boolean; type: PartyType }[];
}

// 预定义变量
export const predefinedVariables: VariableConfig[] = [
  { code: 'party_a_name', name: '甲方名称', type: 'text', required: true },
  {
    code: 'party_a_legal_person',
    name: '甲方法定代表人',
    type: 'text',
    required: false,
  },
  { code: 'party_a_address', name: '甲方地址', type: 'text', required: false },
  { code: 'party_a_phone', name: '甲方电话', type: 'text', required: false },
  { code: 'party_b_name', name: '乙方名称', type: 'text', required: true },
  {
    code: 'party_b_legal_person',
    name: '乙方法定代表人',
    type: 'text',
    required: false,
  },
  { code: 'party_b_address', name: '乙方地址', type: 'text', required: false },
  { code: 'party_b_phone', name: '乙方电话', type: 'text', required: false },
  { code: 'contract_no', name: '合同编号', type: 'text', required: true },
  {
    code: 'contract_amount',
    name: '合同金额',
    type: 'money',
    required: false,
    format: '¥#,##0.00',
  },
  {
    code: 'sign_date',
    name: '签订日期',
    type: 'date',
    required: true,
    format: 'YYYY年MM月DD日',
  },
  {
    code: 'start_date',
    name: '开始日期',
    type: 'date',
    required: false,
    format: 'YYYY年MM月DD日',
  },
  {
    code: 'end_date',
    name: '结束日期',
    type: 'date',
    required: false,
    format: 'YYYY年MM月DD日',
  },
  { code: 'sign_location', name: '签订地点', type: 'text', required: false },
];

// 合同元素材料定义
export interface ContractMaterial {
  type: ContractElementType;
  title: string;
  icon: string;
  category: 'layout' | 'signature' | 'text' | 'variable';
  defaultProps: Record<string, any>;
}

// 预定义合同元素材料
export const contractMaterials: ContractMaterial[] = [
  // 文本元素
  {
    type: 'title',
    title: '合同标题',
    icon: 'Heading1',
    category: 'text',
    defaultProps: {
      content: '合同标题',
      level: 1,
      align: 'center',
      fontSize: 24,
      fontWeight: 'bold',
    },
  },
  {
    type: 'paragraph',
    title: '段落文本',
    icon: 'AlignLeft',
    category: 'text',
    defaultProps: {
      content: '请输入段落内容...',
      align: 'left',
      fontSize: 14,
      lineHeight: 1.8,
      indent: 2, // 首行缩进（字符数）
    },
  },
  {
    type: 'rich-text',
    title: '富文本',
    icon: 'FileText',
    category: 'text',
    defaultProps: {
      content: '<p>请输入富文本内容...</p>',
      minHeight: 100,
      padding: 8,
      showBorder: false,
      borderColor: 'var(--el-border-color)',
      backgroundColor: '',
    },
  },
  // 变量元素
  {
    type: 'variable',
    title: '变量占位符',
    icon: 'Code',
    category: 'variable',
    defaultProps: {
      variableCode: '',
      placeholder: '______',
      underline: true,
      minWidth: 100,
    },
  },
  // 表格元素
  {
    type: 'table',
    title: '表格',
    icon: 'Table',
    category: 'text',
    defaultProps: {
      bordered: true,
      headerBgColor: 'var(--el-fill-color-light)',
    },
  },
  // 签署元素
  {
    type: 'signature-zone',
    title: '签名区',
    icon: 'Pencil',
    category: 'signature',
    defaultProps: {
      width: 200,
      height: 80,
      label: '签名',
      showBorder: true,
      showLabel: true, // 签字后是否显示标签
      align: 'right', // 默认靠右对齐
    },
  },
  {
    type: 'seal-zone',
    title: '盖章区',
    icon: 'Circle',
    category: 'signature',
    defaultProps: {
      width: 120,
      height: 120,
      label: '盖章处',
      showBorder: true,
      showLabel: true, // 盖章后是否显示标签
      align: 'right', // 默认靠右对齐
    },
  },
  {
    type: 'date-zone',
    title: '日期区',
    icon: 'Calendar',
    category: 'signature',
    defaultProps: {
      format: 'YYYY年MM月DD日',
      label: '日期',
      showUnderline: true,
      align: 'right', // 默认靠右对齐
    },
  },
  // 布局元素
  {
    type: 'divider',
    title: '分割线',
    icon: 'Minus',
    category: 'layout',
    defaultProps: {
      style: 'solid',
      color: 'var(--el-border-color)',
      margin: 16,
    },
  },
  {
    type: 'page-break',
    title: '分页符',
    icon: 'FileText',
    category: 'layout',
    defaultProps: {},
  },
  {
    type: 'image',
    title: '图片',
    icon: 'Image',
    category: 'layout',
    defaultProps: {
      src: '',
      width: 200,
      height: 'auto',
      align: 'center',
    },
  },
];

export const useContractDesignStore = defineStore('contract-design', () => {
  // 当前选中的元素
  const activeId = ref<null | string>(null);

  // 合同模板配置
  const templateConfig = ref<ContractTemplateConfig>({
    id: uuidv4(),
    name: '新建合同模板',
    code: '',
    category: '',
    description: '',
    pageSize: 'A4',
    pageMargin: { top: 60, right: 60, bottom: 60, left: 60 },
    elements: [],
    variables: [...predefinedVariables],
    parties: [
      { type: 'party_a', label: '甲方', required: true },
      { type: 'party_b', label: '乙方', required: true },
    ],
  });

  // 历史记录
  const history = ref<string[]>([]);
  const historyIndex = ref(-1);
  const isTimeTravel = ref(false);

  // 剪贴板
  const clipboard = ref<ContractElement | null>(null);

  // 拖拽状态
  const isDragging = ref(false);

  // 预览模式
  const isPreview = ref(false);

  // 记录快照
  const recordSnapshot = () => {
    if (isTimeTravel.value) return;

    if (historyIndex.value < history.value.length - 1) {
      history.value.splice(historyIndex.value + 1);
    }

    history.value.push(JSON.stringify(templateConfig.value));
    historyIndex.value = history.value.length - 1;

    if (history.value.length > 30) {
      history.value.shift();
      historyIndex.value--;
    }
  };

  const canUndo = computed(() => historyIndex.value > 0);
  const canRedo = computed(() => historyIndex.value < history.value.length - 1);

  const undo = () => {
    if (!canUndo.value) return;

    isTimeTravel.value = true;
    historyIndex.value--;
    const snapshot = history.value[historyIndex.value];
    if (snapshot) {
      templateConfig.value = JSON.parse(snapshot);
    }

    nextTick(() => {
      isTimeTravel.value = false;
    });
  };

  const redo = () => {
    if (!canRedo.value) return;

    isTimeTravel.value = true;
    historyIndex.value++;
    const snapshot = history.value[historyIndex.value];
    if (snapshot) {
      templateConfig.value = JSON.parse(snapshot);
    }

    nextTick(() => {
      isTimeTravel.value = false;
    });
  };

  // 设置当前选中
  const setActive = (id: null | string) => {
    activeId.value = id;
  };

  // 获取当前选中的元素
  const activeElement = computed(() => {
    if (!activeId.value) return null;
    return (
      templateConfig.value.elements.find((e) => e.id === activeId.value) || null
    );
  });

  // 添加元素
  const addElement = (material: ContractMaterial, index?: number) => {
    const id = uuidv4();
    const element: ContractElement = {
      id,
      type: material.type,
      props: JSON.parse(JSON.stringify(material.defaultProps)),
    };

    // 如果是表格，初始化列和数据
    if (material.type === 'table') {
      element.tableColumns = [
        { key: 'col1', title: '列1', width: 100, align: 'center' },
        { key: 'col2', title: '列2', width: 100, align: 'center' },
        { key: 'col3', title: '列3', width: 100, align: 'center' },
      ];
      element.tableData = [{ col1: '', col2: '', col3: '' }];
    }

    // 如果是签名区，初始化签名配置
    if (material.type === 'signature-zone' || material.type === 'seal-zone') {
      element.signature = {
        partyType: 'party_a',
        partyLabel: '甲方',
        showDate: true,
        showSeal: material.type === 'seal-zone',
        required: true,
      };
    }

    if (typeof index === 'number') {
      templateConfig.value.elements.splice(index, 0, element);
    } else {
      templateConfig.value.elements.push(element);
    }

    activeId.value = id;
    recordSnapshot();
  };

  // 删除元素
  const deleteElement = (id: string) => {
    const index = templateConfig.value.elements.findIndex((e) => e.id === id);
    if (index !== -1) {
      templateConfig.value.elements.splice(index, 1);
      if (activeId.value === id) {
        activeId.value = null;
      }
      recordSnapshot();
    }
  };

  // 复制元素
  const copyElement = (id: string) => {
    const element = templateConfig.value.elements.find((e) => e.id === id);
    if (!element) return;

    const newId = uuidv4();
    const newElement: ContractElement = {
      ...JSON.parse(JSON.stringify(element)),
      id: newId,
    };

    const index = templateConfig.value.elements.findIndex((e) => e.id === id);
    templateConfig.value.elements.splice(index + 1, 0, newElement);
    activeId.value = newId;
    recordSnapshot();
  };

  // 复制到剪贴板
  const copyToClipboard = (id: string) => {
    const element = templateConfig.value.elements.find((e) => e.id === id);
    if (element) {
      clipboard.value = JSON.parse(JSON.stringify(element));
    }
  };

  // 从剪贴板粘贴
  const pasteFromClipboard = () => {
    if (!clipboard.value) return false;

    const newId = uuidv4();
    const newElement: ContractElement = {
      ...JSON.parse(JSON.stringify(clipboard.value)),
      id: newId,
    };

    templateConfig.value.elements.push(newElement);
    activeId.value = newId;
    recordSnapshot();
    return true;
  };

  // 检查剪贴板是否有内容
  const hasClipboard = computed(() => clipboard.value !== null);

  // 更新元素属性
  const updateElementProps = (id: string, props: Record<string, any>) => {
    const element = templateConfig.value.elements.find((e) => e.id === id);
    if (element) {
      element.props = { ...element.props, ...props };

      // 如果是变量占位符，且选择了变量，自动添加到模板变量列表
      if (element.type === 'variable' && props.variableCode) {
        const varConfig = predefinedVariables.find(
          (v) => v.code === props.variableCode,
        );
        if (varConfig) {
          const exists = templateConfig.value.variables.find(
            (v) => v.code === varConfig.code,
          );
          if (!exists) {
            templateConfig.value.variables.push({ ...varConfig });
          }
        }
      }
    }
  };

  // 更新元素
  const updateElement = (id: string, updates: Partial<ContractElement>) => {
    const element = templateConfig.value.elements.find((e) => e.id === id);
    if (element) {
      Object.assign(element, updates);
      recordSnapshot();
    }
  };

  // 移动元素
  const moveElement = (id: string, direction: 'down' | 'up') => {
    const elements = templateConfig.value.elements;
    const index = elements.findIndex((e) => e.id === id);
    if (index === -1) return;

    const newIndex = direction === 'up' ? index - 1 : index + 1;
    if (newIndex < 0 || newIndex >= elements.length) return;

    [elements[index], elements[newIndex]] = [
      elements[newIndex]!,
      elements[index]!,
    ];
    recordSnapshot();
  };

  // 设置拖拽状态
  const setDragging = (val: boolean) => {
    isDragging.value = val;
  };

  // 设置预览模式
  const setPreview = (val: boolean) => {
    isPreview.value = val;
  };

  // 清空画布
  const clearCanvas = () => {
    templateConfig.value.elements = [];
    activeId.value = null;
    recordSnapshot();
  };

  // 添加变量
  const addVariable = (variable: VariableConfig) => {
    const exists = templateConfig.value.variables.find(
      (v) => v.code === variable.code,
    );
    if (!exists) {
      templateConfig.value.variables.push(variable);
      recordSnapshot();
    }
  };

  // 删除变量
  const removeVariable = (code: string) => {
    const index = templateConfig.value.variables.findIndex(
      (v) => v.code === code,
    );
    if (index !== -1) {
      templateConfig.value.variables.splice(index, 1);
      recordSnapshot();
    }
  };

  // 更新模板基础配置
  const updateTemplateConfig = (config: Partial<ContractTemplateConfig>) => {
    Object.assign(templateConfig.value, config);
  };

  // 导出配置
  const exportConfig = () => {
    return JSON.stringify(templateConfig.value, null, 2);
  };

  // 导入配置
  const importConfig = (json: string) => {
    try {
      const config = JSON.parse(json);
      templateConfig.value = config;
      activeId.value = null;
      recordSnapshot();
      return true;
    } catch {
      return false;
    }
  };

  // 克隆元素（用于拖拽）
  const cloneElement = (material: ContractMaterial): ContractElement => {
    const id = uuidv4();
    const element: ContractElement = {
      id,
      type: material.type,
      props: JSON.parse(JSON.stringify(material.defaultProps)),
    };

    if (material.type === 'table') {
      element.tableColumns = [
        { key: 'col1', title: '列1', width: 100, align: 'center' },
        { key: 'col2', title: '列2', width: 100, align: 'center' },
        { key: 'col3', title: '列3', width: 100, align: 'center' },
      ];
      element.tableData = [{ col1: '', col2: '', col3: '' }];
    }

    if (material.type === 'signature-zone' || material.type === 'seal-zone') {
      element.signature = {
        partyType: 'party_a',
        partyLabel: '甲方',
        showDate: true,
        showSeal: material.type === 'seal-zone',
        required: true,
      };
    }

    return element;
  };

  return {
    activeId,
    activeElement,
    templateConfig,
    isDragging,
    isPreview,
    canUndo,
    canRedo,
    hasClipboard,
    setActive,
    addElement,
    deleteElement,
    copyElement,
    copyToClipboard,
    pasteFromClipboard,
    updateElementProps,
    updateElement,
    moveElement,
    setDragging,
    setPreview,
    clearCanvas,
    addVariable,
    removeVariable,
    updateTemplateConfig,
    exportConfig,
    importConfig,
    cloneElement,
    undo,
    redo,
    recordSnapshot,
  };
});
