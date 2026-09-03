/** 垂直步骤容器样式（最小高度，留空则自适应） */
export function getStepsContainerStyle(
  props?: Record<string, any>,
): Record<string, string> | undefined {
  if (props?.direction !== 'vertical') return undefined;
  const minHeight = Number(props?.minHeight);
  if (!minHeight || minHeight <= 0) return undefined;
  return { minHeight: `${minHeight}px` };
}

/** ElSteps space 属性，留空则使用组件默认自适应间距 */
export function getStepsSpace(
  props?: Record<string, any>,
): number | undefined {
  const space = props?.space;
  if (space === undefined || space === null || space === '') return undefined;
  const n = Number(space);
  if (Number.isNaN(n) || n <= 0) return undefined;
  return n;
}

export type StepsProgressMode = 'readonly' | 'readwrite';

/** 进度字段值与步骤下标的换算基准（默认字段值 1 = 第一步） */
export function getStepsProgressBase(props?: Record<string, any>): number {
  const base = props?.progressBase;
  if (base === undefined || base === null || base === '') return 1;
  const n = Number(base);
  return Number.isNaN(n) ? 1 : n;
}

export function getStepsProgressMode(
  props?: Record<string, any>,
): StepsProgressMode {
  return props?.progressMode === 'readwrite' ? 'readwrite' : 'readonly';
}

/** 将进度字段值转为步骤下标（0-based） */
export function fieldValueToStepIndex(
  value: unknown,
  stepCount: number,
  progressBase: number,
): number {
  if (value === undefined || value === null || value === '') return 0;
  const num = Number(value);
  if (Number.isNaN(num)) return 0;
  const index = Math.round(num) - progressBase;
  return Math.max(0, Math.min(index, Math.max(0, stepCount - 1)));
}

/** 将步骤下标转为进度字段值 */
export function stepIndexToFieldValue(
  index: number,
  progressBase: number,
): number {
  return index + progressBase;
}

/** 根据表单数据解析当前允许到达的最大步骤下标 */
export function resolveStepsMaxAllowedIndex(
  props: Record<string, any> | undefined,
  formData: Record<string, any>,
  stepCount: number,
): number {
  const progressField = props?.progressField;
  if (!progressField || stepCount <= 0) {
    return Math.max(0, stepCount - 1);
  }
  return fieldValueToStepIndex(
    formData[progressField],
    stepCount,
    getStepsProgressBase(props),
  );
}

/** 是否允许切换到目标步骤 */
export function canActivateStepsIndex(
  targetIndex: number,
  props: Record<string, any> | undefined,
  formData: Record<string, any>,
  stepCount: number,
): boolean {
  if (targetIndex < 0 || targetIndex >= stepCount) return false;
  const progressField = props?.progressField;
  if (!progressField) return true;
  if (getStepsProgressMode(props) === 'readwrite') return true;
  return targetIndex <= resolveStepsMaxAllowedIndex(props, formData, stepCount);
}

/** 是否显示「下一步」按钮 */
export function canGoStepsNext(
  activeIndex: number,
  props: Record<string, any> | undefined,
  formData: Record<string, any>,
  stepCount: number,
): boolean {
  if (stepCount <= 1 || activeIndex >= stepCount - 1) return false;
  const progressField = props?.progressField;
  if (!progressField) return true;
  if (getStepsProgressMode(props) === 'readwrite') return true;
  return activeIndex < resolveStepsMaxAllowedIndex(props, formData, stepCount);
}

/** 切换步骤后同步进度字段（readwrite 模式） */
export function syncStepsProgressField(
  targetIndex: number,
  props: Record<string, any> | undefined,
  formData: Record<string, any>,
): void {
  const progressField = props?.progressField;
  if (!progressField || getStepsProgressMode(props) !== 'readwrite') return;

  const newVal = stepIndexToFieldValue(targetIndex, getStepsProgressBase(props));
  const currentRaw = formData[progressField];
  const currentNum = Number(currentRaw);
  if (
    currentRaw === undefined ||
    currentRaw === null ||
    currentRaw === '' ||
    Number.isNaN(currentNum) ||
    newVal > currentNum
  ) {
    formData[progressField] = newVal;
  }
}
