export interface TableSelectorColumn {
  field: string;
  label: string;
  width?: number;
}

export interface TableSelectorProps {
  modelValue?: string | string[];
  multiple?: boolean;
  placeholder?: string;
  disabled?: boolean;
  clearable?: boolean;
  dialogTitle?: string;
  dialogWidth?: string;
  columns?: TableSelectorColumn[];
  labelField?: string;
  /** 显示字段多选（优先于 labelField，用 labelSeparator 拼接） */
  labelFields?: string[];
  /** 多显示字段拼接符 */
  labelSeparator?: string;
  valueField?: string;
  /** 表单数据列表 API 过滤参数（与 formFilters 对应） */
  filterParams?: Record<string, any>;
  /** 过滤依赖字段未就绪时为 true，弹窗列表不加载 */
  filtersBlocked?: boolean;
  /** 数据源执行参数（fixed / field，不含 search） */
  dataSourceExecuteParams?: Record<string, any>;
  /** 数据源参数定义（用于弹窗内 search 类型参数） */
  dataSourceParamConfigs?: Array<{
    name: string;
    valueSource?: string;
    sourceField?: string;
    fixedValue?: any;
    default?: any;
    required?: boolean;
  }>;
  apiUrl?: string;
  apiMethod?: 'GET' | 'POST';
  apiParams?: Record<string, any>;
  /** 运行态表单模型，用于 field 类型数据源参数 */
  formModel?: Record<string, any>;
  /** 数据源 field 参数依赖未就绪时为 true */
  dataSourceBlocked?: boolean;
}

export interface TableSelectorEmits {
  (e: 'update:modelValue', value: string | string[] | undefined): void;
  (e: 'change', value: string | string[] | undefined): void;
  (e: 'blur'): void;
  (
    e: 'select-item',
    item: Record<string, any> | Record<string, any>[] | undefined,
  ): void;
}
