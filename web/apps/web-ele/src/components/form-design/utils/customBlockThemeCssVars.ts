/** 自定义区块明暗主题文档 — Element Plus CSS 变量清单（与平台 useElementPlusDesignTokens 对齐） */

export interface CustomBlockThemeCssVarItem {
  name: string;
  descKey: string;
}

export interface CustomBlockThemeCssVarGroup {
  titleKey: string;
  vars: CustomBlockThemeCssVarItem[];
}

const PREFIX = 'form-design.customBlock.unifiedEditor.theme.docsPage';

export const CUSTOM_BLOCK_THEME_CSS_VAR_GROUPS: CustomBlockThemeCssVarGroup[] = [
  {
    titleKey: `${PREFIX}.varGroupText`,
    vars: [
      { name: '--el-text-color-primary', descKey: `${PREFIX}.varTextPrimary` },
      { name: '--el-text-color-regular', descKey: `${PREFIX}.varTextRegular` },
      { name: '--el-text-color-secondary', descKey: `${PREFIX}.varTextSecondary` },
      { name: '--el-text-color-placeholder', descKey: `${PREFIX}.varTextPlaceholder` },
    ],
  },
  {
    titleKey: `${PREFIX}.varGroupBackground`,
    vars: [
      { name: '--el-bg-color', descKey: `${PREFIX}.varBg` },
      { name: '--el-bg-color-page', descKey: `${PREFIX}.varBgPage` },
      { name: '--el-bg-color-overlay', descKey: `${PREFIX}.varBgOverlay` },
      { name: '--el-fill-color-blank', descKey: `${PREFIX}.varFillBlank` },
      { name: '--el-fill-color-light', descKey: `${PREFIX}.varFillLight` },
      { name: '--el-fill-color-lighter', descKey: `${PREFIX}.varFillLighter` },
      { name: '--el-fill-color', descKey: `${PREFIX}.varFill` },
      { name: '--el-fill-color-dark', descKey: `${PREFIX}.varFillDark` },
      { name: '--el-fill-color-darker', descKey: `${PREFIX}.varFillDarker` },
    ],
  },
  {
    titleKey: `${PREFIX}.varGroupBorder`,
    vars: [
      { name: '--el-border-color', descKey: `${PREFIX}.varBorder` },
      { name: '--el-border-color-light', descKey: `${PREFIX}.varBorderLight` },
      { name: '--el-border-color-lighter', descKey: `${PREFIX}.varBorderLighter` },
      { name: '--el-border-color-extra-light', descKey: `${PREFIX}.varBorderExtraLight` },
      { name: '--el-border-color-hover', descKey: `${PREFIX}.varBorderHover` },
      { name: '--el-border-color-dark', descKey: `${PREFIX}.varBorderDark` },
    ],
  },
  {
    titleKey: `${PREFIX}.varGroupSemantic`,
    vars: [
      { name: '--el-color-primary', descKey: `${PREFIX}.varPrimary` },
      { name: '--el-color-success', descKey: `${PREFIX}.varSuccess` },
      { name: '--el-color-warning', descKey: `${PREFIX}.varWarning` },
      { name: '--el-color-danger', descKey: `${PREFIX}.varDanger` },
      { name: '--el-color-error', descKey: `${PREFIX}.varError` },
      { name: '--el-color-info', descKey: `${PREFIX}.varInfo` },
    ],
  },
  {
    titleKey: `${PREFIX}.varGroupSemanticLight`,
    vars: [
      { name: '--el-color-primary-light-9', descKey: `${PREFIX}.varPrimaryLight9` },
      { name: '--el-color-primary-light-8', descKey: `${PREFIX}.varPrimaryLight8` },
      { name: '--el-color-primary-light-5', descKey: `${PREFIX}.varPrimaryLight5` },
      { name: '--el-color-primary-dark-2', descKey: `${PREFIX}.varPrimaryDark2` },
      { name: '--el-color-success-light-9', descKey: `${PREFIX}.varSuccessLight9` },
      { name: '--el-color-warning-light-9', descKey: `${PREFIX}.varWarningLight9` },
      { name: '--el-color-danger-light-9', descKey: `${PREFIX}.varDangerLight9` },
      { name: '--el-color-danger-light-8', descKey: `${PREFIX}.varDangerLight8` },
    ],
  },
  {
    titleKey: `${PREFIX}.varGroupMisc`,
    vars: [
      { name: '--el-border-radius-base', descKey: `${PREFIX}.varBorderRadius` },
      { name: '--el-mask-color', descKey: `${PREFIX}.varMaskColor` },
    ],
  },
];

export function flattenCustomBlockThemeCssVars(): CustomBlockThemeCssVarItem[] {
  return CUSTOM_BLOCK_THEME_CSS_VAR_GROUPS.flatMap((group) => group.vars);
}
