export interface FormSelectorProps {
  modelValue?: null | string | string[];
  formCode?: string;
  /** 选择弹窗使用的 list 视图 ID */
  viewId?: string;
  /** 值字段，默认 id */
  valueField?: string;
  /** 显示字段，默认 name（单字段遗留） */
  labelField?: string;
  /** 显示字段（多选，按顺序用 labelSeparator 拼接） */
  labelFields?: string[];
  /** 多显示字段拼接符，默认 '-' */
  labelSeparator?: string;
  /** 是否多选 */
  multiple?: boolean;
  /** 多选时是否折叠标签 */
  collapseTags?: boolean;
  /** 多选时折叠标签的最大显示数量 */
  maxCollapseTags?: number;
  /** 占位符 */
  placeholder?: string;
  /** 是否禁用 */
  disabled?: boolean;
  /** 是否可清空 */
  clearable?: boolean;
  /** 弹窗标题 */
  dialogTitle?: string;
  /** 弹窗宽度 */
  dialogWidth?: string;
  /** 多选展开为多行模式：输入框不实时显示弹窗内的选中项 */
  expandMultipleToRows?: boolean;
  /** 外部预设的已选中值（用于 expandMultipleToRows 模式下同步子表已有行） */
  externalSelectedValues?: string[];
  /** 弹窗列表初始过滤条件（FormDataList.initialFilters 格式） */
  initialFilters?: Record<string, { type: string; value: any }>;
  /** 条件/SQL 模式过滤参数（合并到列表 API 查询） */
  sourceFilterParams?: Record<string, any>;
  /** 过滤依赖未就绪时不加载弹窗列表 */
  sourceFiltersBlocked?: boolean;
  /** 显示模式：table=原表格列表（默认），grid=栅格卡片 */
  displayMode?: 'table' | 'grid';
  /** 弹窗/栅格列表默认排序字段（多个用逗号分隔，透传列表接口 sortFields，本地补丁 §080） */
  sortFields?: string;
  /** 排序方向（多个用逗号分隔 asc/desc，与 sortFields 一一对应；不填后端默认 desc） */
  sortOrders?: string;
  /** 栅格列数（grid 模式，2–6） */
  gridColumns?: number;
  /** 栅格外观方案 */
  appearanceScheme?: 'card' | 'bordered' | 'compact';
  /** 卡片标题字段（栅格模式下突出显示的字段，默认同 valueField） */
  cardTitleField?: string;
  /** 卡片展示字段（栅格模式下副信息行，按顺序显示） */
  cardFields?: string[];
  /** 可勾选判定字段（白名单规则依据此字段） */
  selectableField?: string;
  /** 白名单：该字段命中这些值的行可勾选 */
  selectableValues?: string[];
  /** 该字段为空/Null 时是否视为可勾选（白名单） */
  emptySelectable?: boolean;
  /**
   * 弹窗过滤条件（item.formSelectorConfig.formFilters）是否「依赖就绪」：
   * 由外层（PreviewItem）判定后传入。为 false 时弹窗不加载数据，
   * 避免主表联动字段未填写导致全表拉取（性能坑）。
   */
  filtersReady?: boolean;
  /** 依赖未就绪时展示的提示文案 */
  filtersHint?: string;
}

export interface FormSelectorEmits {
  (e: 'update:modelValue', value: null | string | string[]): void;
  (e: 'change', value: null | string | string[]): void;
  (e: 'select-item', item: any): void;
}
