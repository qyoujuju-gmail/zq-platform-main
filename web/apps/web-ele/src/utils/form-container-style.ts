export interface FormContainerConfig {
  formWidth?: string | number;
  formMaxWidth?: string | number | null;
  formPadding?: number;
  formPaddingTop?: number;
  formPaddingRight?: number;
  formPaddingBottom?: number;
  formPaddingLeft?: number;
  formMargin?: number | string;
  formMarginTop?: number | string;
  formMarginRight?: number | string;
  formMarginBottom?: number | string;
  formMarginLeft?: number | string;
  formBackground?: string;
  formBorder?: boolean;
  formBorderRadius?: number;
  formShadow?: boolean;
}

export interface ResolveFormContainerStyleOptions {
  defaultPadding?: number;
  /** 未设置 formMaxWidth 时的默认值；传 false 表示 'none' */
  defaultMaxWidth?: string | number | false;
  defaultBackground?: string;
  /** 开启 formBorder 时的圆角默认值 */
  borderRadius?: number;
  /** 未开启 formBorder 时的圆角 */
  noBorderRadius?: number | string;
  minHeight?: string;
  /** 宽度非 100% 或设置了 maxWidth 时是否水平居中，默认 true */
  centerWhenNotFullWidth?: boolean;
}

function formatCssSize(value: number | string | undefined | null): string {
  if (value === undefined || value === null || value === '') {
    return '0';
  }
  return typeof value === 'number' ? `${value}px` : String(value);
}

function normalizeFormWidth(formWidth?: string | number): string {
  if (formWidth === undefined || formWidth === null || formWidth === '') {
    return '100%';
  }
  if (typeof formWidth === 'number') {
    return `${formWidth}px`;
  }
  const text = String(formWidth).trim();
  if (/^\d+$/.test(text)) {
    return `${text}px`;
  }
  return text;
}

export function isFormFullWidth(formWidth?: string | number): boolean {
  const text = normalizeFormWidth(formWidth);
  return text === '100%' || text === '100';
}

export function hasFormMaxWidthLimit(
  rawMaxWidth?: string | number | null,
): boolean {
  if (rawMaxWidth === '' || rawMaxWidth === undefined || rawMaxWidth === null) {
    return false;
  }
  if (rawMaxWidth === 0 || rawMaxWidth === '0') {
    return false;
  }
  return true;
}

export function resolveFormMaxWidth(
  rawMaxWidth?: string | number | null,
  fallback: string | number | false = '100%',
): string {
  if (!hasFormMaxWidthLimit(rawMaxWidth)) {
    if (fallback === false) {
      return 'none';
    }
    return typeof fallback === 'number' ? `${fallback}px` : String(fallback);
  }
  return typeof rawMaxWidth === 'number'
    ? `${rawMaxWidth}px`
    : String(rawMaxWidth);
}

function hasExplicitHorizontalMargin(
  value: number | string | undefined | null,
): boolean {
  if (value === undefined || value === null || value === '') {
    return false;
  }
  if (value === 0 || value === '0' || value === '0px') {
    return false;
  }
  return true;
}

export function shouldCenterFormContainer(
  conf: FormContainerConfig,
  options?: Pick<ResolveFormContainerStyleOptions, 'centerWhenNotFullWidth'>,
): boolean {
  if (options?.centerWhenNotFullWidth === false) {
    return false;
  }
  if (
    hasExplicitHorizontalMargin(conf.formMarginLeft)
    || hasExplicitHorizontalMargin(conf.formMarginRight)
  ) {
    return false;
  }
  if (!isFormFullWidth(conf.formWidth)) {
    return true;
  }
  return hasFormMaxWidthLimit(conf.formMaxWidth);
}

export function resolveFormContainerStyle(
  conf: FormContainerConfig,
  options: ResolveFormContainerStyleOptions = {},
): Record<string, string> {
  const {
    defaultPadding = 20,
    defaultMaxWidth,
    defaultBackground = 'var(--el-bg-color)',
    borderRadius = 4,
    noBorderRadius = '0',
    minHeight,
    centerWhenNotFullWidth = true,
  } = options;

  const shouldCenter = shouldCenterFormContainer(conf, { centerWhenNotFullWidth });
  const formWidth = normalizeFormWidth(conf.formWidth);
  const formMaxWidth = resolveFormMaxWidth(conf.formMaxWidth, defaultMaxWidth);

  const marginTop = conf.formMarginTop ?? conf.formMargin ?? 0;
  const marginBottom = conf.formMarginBottom ?? conf.formMargin ?? 0;
  const marginLeft = shouldCenter
    ? 'auto'
    : (conf.formMarginLeft ?? conf.formMargin ?? 0);
  const marginRight = shouldCenter
    ? 'auto'
    : (conf.formMarginRight ?? conf.formMargin ?? 0);

  const style: Record<string, string> = {
    width: formWidth,
    maxWidth: formMaxWidth,
    padding: `${conf.formPaddingTop ?? conf.formPadding ?? defaultPadding}px ${conf.formPaddingRight ?? conf.formPadding ?? defaultPadding}px ${conf.formPaddingBottom ?? conf.formPadding ?? defaultPadding}px ${conf.formPaddingLeft ?? conf.formPadding ?? defaultPadding}px`,
    marginTop: formatCssSize(marginTop),
    marginRight: formatCssSize(marginRight),
    marginBottom: formatCssSize(marginBottom),
    marginLeft: formatCssSize(marginLeft),
    backgroundColor: conf.formBackground || defaultBackground,
    border: conf.formBorder ? '1px solid var(--el-border-color)' : 'none',
    borderRadius: conf.formBorder
      ? `${conf.formBorderRadius ?? borderRadius}px`
      : typeof noBorderRadius === 'number'
        ? `${noBorderRadius}px`
        : String(noBorderRadius),
    boxShadow: conf.formShadow ? '0 2px 12px 0 rgba(0, 0, 0, 0.1)' : 'none',
  };

  if (minHeight) {
    style.minHeight = minHeight;
  }

  return style;
}
