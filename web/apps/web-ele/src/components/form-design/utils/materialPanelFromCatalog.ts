import type { MaterialComponentCatalogItem } from './materialComponentCatalog';
import {
  ADVANCED_MATERIAL_CATALOG,
  BASIC_MATERIAL_CATALOG,
  CATALOG_PLACEHOLDER,
  LAYOUT_MATERIAL_CATALOG,
} from './materialComponentCatalog';

type LocalizeFn = (key: string) => string;

/** 物料面板 label i18n key */
export const MATERIAL_LABEL_KEYS: Record<string, string> = {
  input: 'form-design.material.components.input',
  textarea: 'form-design.material.components.textarea',
  'rich-text': 'form-design.material.components.richText',
  select: 'form-design.material.components.select',
  cascader: 'form-design.material.components.cascader',
  'tree-select': 'form-design.material.components.treeSelect',
  radio: 'form-design.material.components.radio',
  checkbox: 'form-design.material.components.checkbox',
  transfer: 'form-design.material.components.transfer',
  date: 'form-design.material.components.date',
  'input-number': 'form-design.material.components.number',
  time: 'form-design.material.components.time',
  switch: 'form-design.material.components.switch',
  slider: 'form-design.material.components.slider',
  alert: 'form-design.material.components.alert',
  rate: 'form-design.material.components.rate',
  color: 'form-design.material.components.color',
  'dept-selector': 'form-design.material.components.dept',
  'user-selector': 'form-design.material.components.user',
  'role-selector': 'form-design.material.components.role',
  'post-selector': 'form-design.material.components.post',
  'cron-selector': 'form-design.material.components.cron',
  'image-selector': 'form-design.material.components.image',
  'image-compress-upload': 'form-design.material.components.imageCompress',
  'file-selector': 'form-design.material.components.file',
  'sub-table': 'form-design.material.components.subTable',
  'current-user': 'form-design.material.components.currentUser',
  'code-generator': 'form-design.material.components.codeGenerator',
  'formula-input': 'form-design.material.components.formulaInput',
  'linked-field': 'form-design.material.components.linkedField',
  'region-selector': 'form-design.material.components.regionSelector',
  'ai-image-ocr': 'form-design.material.components.aiImageOcr',
  'table-selector': 'form-design.material.components.tableSelector',
  'form-selector': 'form-design.material.components.formSelector',
  'signature-pad': 'form-design.material.components.signaturePad',
  'qrcode-generator': 'form-design.material.components.qrcodeGenerator',
  'barcode-generator': 'form-design.material.components.barcodeGenerator',
  'scan-input': 'form-design.material.components.scanInput',
  'code-editor': 'form-design.material.components.codeEditor',
  'json-visual-editor': 'form-design.material.components.jsonVisualEditor',
  'zq-mark': 'form-design.material.components.zqMark',
  grid: 'form-design.material.components.grid',
  divider: 'form-design.material.components.divider',
  collapse: 'form-design.material.components.collapse',
  'zq-collapse': 'form-design.material.components.zqCollapse',
  tabs: 'form-design.material.components.tabs',
  'zq-tabs': 'form-design.material.components.zqTabs',
  title: 'form-design.material.components.title',
  spacer: 'form-design.material.components.spacer',
  steps: 'form-design.material.components.steps',
  'button-dropdown': 'form-design.material.components.buttonDropdown',
  button: 'form-design.material.components.button',
  'custom-block': 'form-design.material.components.customBlock',
};

function cloneCatalogValue<T>(value: T): T {
  return JSON.parse(JSON.stringify(value)) as T;
}

function localizeCatalogProps(props: Record<string, unknown>, $t: LocalizeFn) {
  const next = cloneCatalogValue(props);
  if (next.placeholder === CATALOG_PLACEHOLDER) {
    next.placeholder = $t('form-design.attribute.placeholder');
  }
  if (next.title === '节点标题') {
    next.title = $t('form-design.attribute.nodeLabel');
  }
  if (next.text === '标题') {
    next.text = $t('form-design.material.components.title');
  }
  if (next.title === '折叠面板') {
    next.title = $t('form-design.material.components.zqCollapse');
  }
  if (next.triggerText === '下拉按钮') {
    next.triggerText = $t('form-design.attribute.buttonDropdown.defaultTriggerText');
  }
  if (next.buttonText === '按钮') {
    next.buttonText = $t('form-design.material.components.button');
  }
  if (next.placeholder === '当前用户') {
    next.placeholder = $t('form-design.material.components.currentUser');
  }
  if (next.placeholder === '编码生成器') {
    next.placeholder = $t('form-design.material.components.codeGenerator');
  }
  if (next.placeholder === '公式输入') {
    next.placeholder = $t('form-design.material.components.formulaInput');
  }
  if (next.placeholder === '关联字段') {
    next.placeholder = $t('form-design.attribute.linkedFieldPlaceholder');
  }
  if (next.placeholder === '请选择省市区') {
    next.placeholder = $t('form-design.regionSelector.selectDistrict');
  }
  if (next.placeholder === '点击选择') {
    next.placeholder = $t('form-design.attribute.clickToSelect');
  }
  if (next.placeholder === '请签名') {
    next.placeholder = $t('form-design.signaturePad.placeholder');
  }
  if (next.placeholder === '二维码内容') {
    next.placeholder = $t('form-design.qrcode.placeholder');
  }
  if (next.placeholder === '条码内容') {
    next.placeholder = $t('form-design.barcode.placeholder');
  }
  if (next.placeholder === '扫码输入') {
    next.placeholder = $t('form-design.scanInput.placeholder');
  }
  if (next.placeholder === 'Cron 表达式') {
    next.placeholder = $t('form-design.material.components.cron');
  }
  if (Array.isArray(next.titles) && next.titles.length === 2) {
    next.titles = [
      $t('form-design.attribute.transferTitlesLeftDefault'),
      $t('form-design.attribute.transferTitlesRightDefault'),
    ];
  }
  if (next.dialogTitle === '选择数据') {
    next.dialogTitle = $t('form-design.attribute.selectData');
  }
  return next;
}

function localizeCatalogOptions(
  options: MaterialComponentCatalogItem['options'],
  $t: LocalizeFn,
) {
  if (!options?.length) return options;
  return options.map((opt, index) => ({
    ...opt,
    label: `${$t('form-design.attribute.addOption')} ${index + 1}`,
    children: opt.children
      ? (opt.children as any[]).map((child, childIndex) => ({
          ...child,
          label: `${$t('form-design.attribute.addChild')} ${childIndex + 1}`,
        }))
      : opt.children,
  }));
}

export function buildMaterialComponentsFromCatalog(
  catalog: MaterialComponentCatalogItem[],
  options: {
    $t: LocalizeFn;
    iconMap: Record<string, unknown>;
    createDropdownMenuItem?: (label: string) => Record<string, unknown>;
  },
) {
  const { $t, iconMap, createDropdownMenuItem } = options;
  return catalog.map((item) => {
    const built: Record<string, unknown> = {
      type: item.type,
      label: $t(MATERIAL_LABEL_KEYS[item.type] || item.type),
      icon: iconMap[item.type],
      props: localizeCatalogProps(item.props, $t),
    };

    if (item.options !== undefined) {
      built.options = localizeCatalogOptions(item.options, $t);
    }
    if (item.dataSource !== undefined) {
      built.dataSource = cloneCatalogValue(item.dataSource);
      if (built.dataSource && typeof built.dataSource === 'object') {
        const ds = built.dataSource as Record<string, unknown>;
        if (ds.type === 'static') {
          // table-selector dialog title lives in tableSelectorConfig
        }
      }
    }
    if (item.transferConfig !== undefined) {
      built.transferConfig = cloneCatalogValue(item.transferConfig);
    }
    if (item.aiOcrConfig !== undefined) {
      built.aiOcrConfig = cloneCatalogValue(item.aiOcrConfig);
    }
    if (item.tableSelectorConfig !== undefined) {
      built.tableSelectorConfig = cloneCatalogValue(item.tableSelectorConfig);
      const cfg = built.tableSelectorConfig as Record<string, unknown>;
      if (cfg.dialogTitle === '选择数据') {
        cfg.dialogTitle = $t('form-design.attribute.selectData');
      }
    }
    if (item.formSelectorConfig !== undefined) {
      built.formSelectorConfig = cloneCatalogValue(item.formSelectorConfig);
    }
    if (item.children !== undefined) {
      built.children = cloneCatalogValue(item.children);
    }
    if (item.columns !== undefined) {
      built.columns = cloneCatalogValue(item.columns);
    }
    if (item.items !== undefined) {
      if (item.type === 'button-dropdown' && createDropdownMenuItem) {
        built.items = [
          createDropdownMenuItem(
            `${$t('form-design.attribute.buttonDropdown.menuItem')} 1`,
          ),
          createDropdownMenuItem(
            `${$t('form-design.attribute.buttonDropdown.menuItem')} 2`,
          ),
        ];
      } else if (item.type === 'collapse') {
        built.items = item.items.map((panel, index) => ({
          ...cloneCatalogValue(panel),
          title: `${$t('form-design.attribute.layout.addPanel')} ${index + 1}`,
        }));
      } else if (item.type === 'tabs' || item.type === 'zq-tabs') {
        built.items = item.items.map((tab, index) => ({
          ...cloneCatalogValue(tab),
          label: `${$t('form-design.attribute.layout.addTab')} ${index + 1}`,
        }));
      } else if (item.type === 'steps') {
        built.items = item.items.map((step, index) => ({
          ...cloneCatalogValue(step),
          title: `${$t('form-design.attribute.layout.addStep')} ${index + 1}`,
        }));
      } else {
        built.items = cloneCatalogValue(item.items);
      }
    }

    return built;
  });
}

export function buildAllMaterialPanelComponents(options: {
  $t: LocalizeFn;
  iconMap: Record<string, unknown>;
  createDropdownMenuItem?: (label: string) => Record<string, unknown>;
}) {
  return {
    basic: buildMaterialComponentsFromCatalog(BASIC_MATERIAL_CATALOG, options),
    advanced: buildMaterialComponentsFromCatalog(
      ADVANCED_MATERIAL_CATALOG,
      options,
    ),
    layout: buildMaterialComponentsFromCatalog(LAYOUT_MATERIAL_CATALOG, options),
  };
}
