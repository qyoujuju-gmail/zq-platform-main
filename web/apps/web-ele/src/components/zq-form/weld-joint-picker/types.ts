/**
 * 专用选口页（weld-joint-picker）类型定义
 *
 * 数据来源：平台「数据源」两条（`本地修改记录.md` §100）
 *   - weld_pick_candidates 候选口池
 *   - weld_pick_coverage   焊工覆盖（P3 用，本组件暂未调用）
 */

/** 主表上下文字段名映射（默认即平台表单里的字段名） */
export interface WeldPickerSourceFields {
  /** 单元号字段名，默认 unit_no */
  unitNo?: string;
  /** 管线号字段名，默认 line_no */
  lineNo?: string;
  /** 焊接方式字段名，默认 welding_type */
  weldingType?: string;
  /** 批次号字段名，默认 batch_no */
  batchNo?: string;
  /** 检测方式字段名，默认 inspection_method */
  inspectionMethod?: string;
}

/** 组件配置：在表单设计里配到字段的 props.weldPickerConfig 上 */
export interface WeldPickerConfig {
  /** 取值字段，默认 weld_joint_id（决定回填子表的哪个列，必须与 formSelectorConfig.valueField 一致） */
  valueField?: string;
  /** 候选口池数据源 code，默认 weld_pick_candidates */
  candidateCode?: string;
  /** 主表上下文字段名映射 */
  sourceFields?: WeldPickerSourceFields;
  /** 弹窗宽度，默认 1080px */
  dialogWidth?: string;
}

/** 候选口池行（weld_pick_candidates 返回结构） */
export interface WeldJointCandidate {
  weld_joint_id: string;
  unit_no?: string;
  line_no?: string;
  weld_no?: string;
  weld_joint_no?: string;
  welding_type?: string;
  welding_method?: string;
  spec?: string;
  material?: string;
  grade?: string;
  nominal_diameter?: string;
  page_no?: string;
  weld_seq?: null | number;
  joint_process?: string;
  welder_no?: string;
  welder?: string;
  welding_date?: string;
  /** 固定口：weld_no LIKE '%G' */
  is_fixed?: boolean;
  /** 已焊接：weld_joint.process = 'WD' */
  is_welded?: boolean;
  inspection_mark?: string;
  /** 已委托：inspection_mark 非空 */
  is_commissioned?: boolean;
  /** 已在本批次（inspection_sample_item 挂在当前 batch_no 下） */
  in_current_batch?: boolean;
  pick_state?: 'commissioned' | 'unwelded' | 'welded_new';
  /** 置灰原因（未焊接 / 已委托，不可选 / 已在本批次） */
  lock_reason?: string;
  /** 可勾选：已焊接 且 未委托 */
  is_selectable?: boolean;
  [key: string]: any;
}

export interface WeldJointPickerEmits {
  (e: 'update:modelValue', value: null | string): void;
  (e: 'change', value: null | string): void;
  /** 确认时抛出选中行数组，由外层 PreviewItem 展开为子表多行 */
  (e: 'select-item', items: Record<string, any>[] | undefined): void;
}

export interface WeldJointPickerProps {
  modelValue?: null | string;
  /** 主表数据，用于取 单元号 / 管线号 / 焊接方式 / 批次号 / 检测方式 */
  rootModel?: Record<string, any>;
  /** 当前子表行数据，触发框据此显示焊口号 / 焊口编号 */
  weldRow?: Record<string, any>;
  /** 子表其它行已选的值（expandMultipleToRows 场景合并显示与勾选） */
  externalSelectedValues?: string[];
  /** 组件配置 */
  weldPickerConfig?: WeldPickerConfig;
  disabled?: boolean;
  clearable?: boolean;
  placeholder?: string;
  dialogTitle?: string;
  /** 多选展开为多行：置 true 时由外层 PreviewItem 把选中项展开成子表行 */
  expandMultipleToRows?: boolean;
}
