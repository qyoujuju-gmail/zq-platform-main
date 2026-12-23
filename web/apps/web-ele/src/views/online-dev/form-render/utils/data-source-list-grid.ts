/**
 * 数据源视图表格：ZqTable 查询表单与列配置（对齐列表视图 Grid）
 */
import type { FormViewDataSourceQueryField } from '#/views/online-dev/form-manager/views/types';

import { h } from 'vue';

import { Copy } from '@vben/icons';
import { $t } from '@vben/locales';

import { ElButton, ElTag, ElTooltip } from 'element-plus';

import { isListColumnGroup } from '#/views/online-dev/form-manager/types/list-column';
import { isQuerySelectFilterable } from '#/views/online-dev/form-render/utils/list-filter-fields';
import ListCellDataSourcePopover from '../components/ListCellDataSourcePopover.vue';

const QUERY_WIDTH_CLASS_MAP: Record<number, string> = {
  3: 'col-span-1',
  4: 'col-span-2',
  6: 'col-span-3',
  8: 'col-span-4',
  12: 'col-span-6',
  24: 'col-span-12',
};

function getQueryFieldClass(width?: number) {
  if (!width) return QUERY_WIDTH_CLASS_MAP[6]!;
  return QUERY_WIDTH_CLASS_MAP[width] || QUERY_WIDTH_CLASS_MAP[6]!;
}

function mapQueryComponentType(type: string): string {
  const map: Record<string, string> = {
    input: 'Input',
    select: 'Select',
    radio: 'Select',
    checkbox: 'Select',
    transfer: 'Select',
    cascader: 'Cascader',
    'tree-select': 'TreeSelect',
    switch: 'Select',
    date: 'DatePicker',
    'date-picker': 'DatePicker',
    time: 'TimePicker',
    'time-picker': 'TimePicker',
    'user-select': 'UserSelector',
    'user-selector': 'UserSelector',
    'dept-select': 'DeptSelector',
    'dept-selector': 'DeptSelector',
    'department-selector': 'DeptSelector',
    'post-select': 'PostSelector',
    'post-selector': 'PostSelector',
    'position-selector': 'PostSelector',
    'role-selector': 'RoleSelector',
    'form-selector': 'FormSelector',
    'table-selector': 'TableSelector',
  };
  return map[type] || 'Input';
}

function buildQueryComponentProps(
  field: FormViewDataSourceQueryField,
  componentType: string,
): Record<string, any> {
  const componentProps: Record<string, any> = { clearable: true };
  const sourceComp = field.originalComponent || field.component || 'input';

  componentProps.placeholder = [
    'Cascader',
    'DeptSelector',
    'FormSelector',
    'PostSelector',
    'RoleSelector',
    'Select',
    'TableSelector',
    'TreeSelect',
    'UserSelector',
  ].includes(componentType)
    ? `请选择${field.label}`
    : `请输入${field.label}`;

  if (componentType === 'Select') {
    if (sourceComp === 'switch') {
      componentProps.options = field.options?.length
        ? field.options.map((opt) => ({ label: opt.label, value: opt.value }))
        : [
            { label: $t('common.yes'), value: true },
            { label: $t('common.no'), value: false },
          ];
    } else if (field.options?.length) {
      componentProps.options = field.options.map((opt) => ({
        label: opt.label,
        value: opt.value,
      }));
    } else {
      componentProps.options = [];
    }
    componentProps.filterable = isQuerySelectFilterable(field);
    if (field.multiple || field.type === 'in') {
      componentProps.multiple = true;
      componentProps.collapseTags = true;
      componentProps.collapseTagsTooltip = true;
    }
  }

  if (componentType === 'DatePicker') {
    const showTime = field.showTime === true;
    const queryType = field.type;
    if (queryType === 'range' && showTime) {
      componentProps.type = 'datetimerange';
      componentProps.valueFormat = 'YYYY-MM-DD HH:mm:ss';
    } else if (queryType === 'range') {
      componentProps.type = 'daterange';
      componentProps.valueFormat = 'YYYY-MM-DD';
    } else if (queryType === 'eq' && showTime) {
      componentProps.type = 'datetime';
      componentProps.valueFormat = 'YYYY-MM-DD HH:mm:ss';
    } else if (queryType === 'eq') {
      componentProps.type = 'date';
      componentProps.valueFormat = 'YYYY-MM-DD';
    } else {
      componentProps.type = 'daterange';
      componentProps.valueFormat = 'YYYY-MM-DD';
    }
    if (
      componentProps.type === 'daterange' ||
      componentProps.type === 'datetimerange'
    ) {
      componentProps.startPlaceholder = $t('common.startDate');
      componentProps.endPlaceholder = $t('common.endDate');
    }
  }

  if (componentType === 'TimePicker') {
    componentProps.valueFormat = 'HH:mm:ss';
  }

  if (componentType === 'FormSelector' && field.formCode) {
    componentProps.formCode = field.formCode;
  }
  if (componentType === 'UserSelector' || componentType === 'DeptSelector') {
    if (field.multiple) componentProps.multiple = true;
  }

  return componentProps;
}

export function buildDataSourceSearchFormSchema(
  queryFields: FormViewDataSourceQueryField[],
) {
  return (queryFields || [])
    .filter((field) => field.field && !field.hidden)
    .map((field) => {
      const sourceComponent = field.originalComponent || field.component || 'input';
      const componentType = mapQueryComponentType(sourceComponent);
      return {
        fieldName: field.field,
        label: field.label,
        component: componentType,
        componentProps: buildQueryComponentProps(field, componentType),
        defaultValue: field.defaultValue,
        formItemClass: getQueryFieldClass(field.width),
      };
    });
}

export function formatDataSourceCellValue(
  value: any,
  formatter?: string,
  prefix?: string,
  suffix?: string,
): string {
  if (value == null || value === '') return '';
  let text = String(value);
  if (formatter && formatter !== 'none') {
    switch (formatter) {
      case 'date': {
        const date = new Date(value);
        text = Number.isNaN(date.getTime())
          ? String(value)
          : date.toLocaleDateString();
        break;
      }
      case 'datetime': {
        const date = new Date(value);
        text = Number.isNaN(date.getTime())
          ? String(value)
          : date.toLocaleString();
        break;
      }
      case 'money': {
        const num = Number(value);
        text = Number.isNaN(num)
          ? String(value)
          : num.toLocaleString(undefined, {
              minimumFractionDigits: 2,
              maximumFractionDigits: 2,
            });
        break;
      }
      case 'number': {
        const num = Number(value);
        text = Number.isNaN(num) ? String(value) : num.toLocaleString();
        break;
      }
      case 'percent': {
        const num = Number(value);
        text = Number.isNaN(num) ? String(value) : `${(num * 100).toFixed(2)}%`;
        break;
      }
      default:
        text = String(value);
    }
  }
  return `${prefix || ''}${text}${suffix || ''}`;
}

function parseWidth(width: any) {
  if (!width || width === 'auto') return undefined;
  const num = Number(width);
  return Number.isNaN(num) ? undefined : num;
}

function wrapCopyableCell(content: any, copyText: string, onCopy: (text: string) => void) {
  return h(
    'div',
    { class: 'group/copy-cell flex min-w-0 items-center gap-1' },
    [
      h('div', { class: 'min-w-0 flex-1' }, [content]),
      h(
        ElTooltip,
        { content: $t('common.copy'), placement: 'top' },
        {
          default: () =>
            h(
              ElButton,
              {
                link: true,
                size: 'small',
                class:
                  'copy-cell-action shrink-0 opacity-70 transition-opacity hover:opacity-100 md:opacity-0 md:group-hover/copy-cell:opacity-100',
                onClick: (event: MouseEvent) => {
                  event.stopPropagation();
                  onCopy(copyText);
                },
              },
              {
                default: () => h(Copy, { class: 'size-3.5' }),
              },
            ),
        },
      ),
    ],
  );
}

function buildLeafColumn(
  col: any,
  onCopy?: (text: string) => void,
) {
  const width = parseWidth(col.width);
  const minWidth = parseWidth(col.minWidth);
  const sortableValue = col.sortable
    ? col.sortType === 'backend'
      ? 'custom'
      : true
    : false;

  return {
    key: col.field,
    dataKey: col.field,
    title: col.label,
    prop: col.field,
    width,
    minWidth: minWidth || (width ? undefined : 120),
    sortable: sortableValue,
    fixed: col.fixed || false,
    align: col.align || 'left',
    headerAlign: col.align || 'left',
    resizable: col.resizable !== false,
    showAsTag: col.showAsTag,
    tagEffect: col.tagEffect,
    tagRound: col.tagRound,
    copyable: !!col.copyable,
    cellPopover: col.cellPopover,
    cellRenderer: ({ cellData, rowData }: any) => {
      const text = formatDataSourceCellValue(
        cellData,
        col.formatter,
        col.prefix,
        col.suffix,
      );
      let content: any;
      if (col.showAsTag && cellData != null && cellData !== '') {
        content = h(
          ElTag,
          {
            size: 'small',
            effect: col.tagEffect || 'light',
            round: !!col.tagRound,
          },
          () => text,
        );
      } else {
        content =
          col.showOverflowTooltip !== false || col.ellipsis
            ? h(
                'div',
                {
                  class: `truncate ${col.ellipsis ? 'w-full' : ''}`,
                  title: col.showOverflowTooltip ? text : undefined,
                },
                text,
              )
            : text;
      }

      if (col.cellPopover?.enabled && col.cellPopover?.dataSourceCode) {
        const innerContent = content;
        content = h(
          ListCellDataSourcePopover,
          {
            rowData: rowData || {},
            config: col.cellPopover,
          },
          {
            default: () => innerContent,
          },
        );
      }

      if (col.copyable && onCopy && text) {
        return wrapCopyableCell(content, text, onCopy);
      }
      return content;
    },
  };
}

export function buildDataSourceGridColumns(
  nodes: any[],
  onCopy?: (text: string) => void,
): any[] {
  return (nodes || [])
    .map((node) => {
      if (isListColumnGroup(node)) {
        const children = buildDataSourceGridColumns(node.children || [], onCopy);
        if (!children.length) return null;
        return {
          key: node.id || node.label,
          label: node.label,
          headerAlign: node.headerAlign || node.align || 'center',
          align: node.align || 'center',
          children,
        };
      }
      if (!node?.field) return null;
      return buildLeafColumn(node, onCopy);
    })
    .filter(Boolean) as any[];
}

export function getDataSourceSearchFormOptions(schema: any[]) {
  return {
    schema,
    submitOnChange: true,
    wrapperClass: 'grid-cols-12',
    collapsed: false,
    showCollapseButton: schema.length > 2,
    actionLayout: 'rowEnd' as const,
  };
}
