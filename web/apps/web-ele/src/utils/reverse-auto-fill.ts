import type {
  FormItemSchema,
  ReverseAutoFillConfig,
} from '#/components/form-design/store/formDesignStore';

export interface ReverseAutoFillContext {
  cfg: ReverseAutoFillConfig;
  formCode?: string;
  kind: 'form-selector' | 'select';
  valueField: string;
}

/** 是否可在设计器配置关联自动填充 */
export function canConfigureReverseAutoFill(
  item: { dataSource?: { type?: string }; type?: string } | null | undefined,
): boolean {
  if (!item) return false;
  if (item.type === 'form-selector') return true;
  return item.type === 'select' && item.dataSource?.type === 'formData';
}

/** 是否已启用关联自动填充（含未完整配置） */
export function hasReverseAutoFillEnabled(
  item: FormItemSchema | null | undefined,
): boolean {
  if (!item) return false;
  if (item.type === 'form-selector') {
    return !!item.formSelectorConfig?.reverseAutoFill?.enabled;
  }
  if (item.type === 'select' && item.dataSource?.type === 'formData') {
    return !!item.dataSource.reverseAutoFill?.enabled;
  }
  return false;
}

/** 读取关联自动填充配置（设计器用） */
export function getReverseAutoFillConfig(
  item: FormItemSchema | null | undefined,
): ReverseAutoFillConfig | undefined {
  if (!item) return undefined;
  if (item.type === 'form-selector') {
    return item.formSelectorConfig?.reverseAutoFill;
  }
  if (item.type === 'select' && item.dataSource?.type === 'formData') {
    return item.dataSource.reverseAutoFill;
  }
  return undefined;
}

/** 运行时：获取已启用的关联自动填充上下文 */
export function getReverseAutoFillContext(
  item: FormItemSchema | null | undefined,
): ReverseAutoFillContext | null {
  if (!item) return null;

  if (item.type === 'form-selector') {
    const cfg = item.formSelectorConfig?.reverseAutoFill;
    if (!cfg?.enabled || !cfg.sourceField) return null;
    return {
      cfg,
      formCode: item.formSelectorConfig?.formCode,
      valueField: item.formSelectorConfig?.valueField || 'id',
      kind: 'form-selector',
    };
  }

  if (item.type === 'select' && item.dataSource?.type === 'formData') {
    const cfg = item.dataSource.reverseAutoFill;
    if (!cfg?.enabled || !cfg.sourceField) return null;
    return {
      cfg,
      formCode: item.dataSource.formCode,
      valueField: item.dataSource.formValueField || 'id',
      kind: 'select',
    };
  }

  return null;
}

export function createDefaultReverseAutoFillConfig(): ReverseAutoFillConfig {
  return {
    enabled: false,
    sourceField: '',
    targetField: 'b_id',
    filterType: 'eq',
    pageSize: 500,
    clearWhenEmpty: true,
  };
}
