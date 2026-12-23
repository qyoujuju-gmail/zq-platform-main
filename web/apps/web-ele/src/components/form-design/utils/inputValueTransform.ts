import {
  collectSchemasFromTemplateNodes,
  parseScriptTemplateStructure,
} from './parseScriptTemplate';

/** input 组件自动删除空格模式 */
export type InputTrimSpaceMode = 'both' | 'leading' | 'none' | 'trailing';

export function trimInputByMode(
  value: string,
  mode?: InputTrimSpaceMode | string | null,
): string {
  if (typeof value !== 'string' || !mode || mode === 'none') {
    return value;
  }

  switch (mode) {
    case 'leading': {
      return value.replace(/^\s+/, '');
    }
    case 'trailing': {
      return value.replace(/\s+$/, '');
    }
    case 'both': {
      return value.trim();
    }
    default: {
      return value;
    }
  }
}

/**
 * 转换 input 字段值（大小写 + 空格）
 * - update: 仅处理前导空格（避免输入时误删尾部空格）
 * - blur/submit: 按配置完整处理
 */
export function transformInputValue(
  value: unknown,
  props?: {
    autoLowercase?: boolean;
    autoUppercase?: boolean;
    trimSpace?: InputTrimSpaceMode | string;
  },
  phase: 'blur' | 'submit' | 'update' = 'update',
): unknown {
  if (typeof value !== 'string') {
    return value;
  }

  let result = value;

  if (props?.autoUppercase) {
    result = result.toUpperCase();
  } else if (props?.autoLowercase) {
    result = result.toLowerCase();
  }

  const mode = props?.trimSpace;
  if (!mode || mode === 'none') {
    return result;
  }

  if (phase === 'update') {
    return mode === 'leading' ? trimInputByMode(result, 'leading') : result;
  }

  return trimInputByMode(result, mode);
}

function walkFormItems(
  items: any[] | undefined,
  visitor: (item: any) => void,
) {
  if (!items?.length) {
    return;
  }

  items.forEach((item) => {
    visitor(item);

    if (item.type === 'custom-block') {
      const templateHtml = item.props?.templateHtml || '';
      if (templateHtml.trim()) {
        const { nodes } = parseScriptTemplateStructure(templateHtml);
        walkFormItems(collectSchemasFromTemplateNodes(nodes), visitor);
      }
    }

    item.columns?.forEach((col: any) => walkFormItems(col.children, visitor));
    item.items?.forEach((sub: any) => walkFormItems(sub.children, visitor));
    if (item.children && item.type !== 'sub-table') {
      walkFormItems(item.children, visitor);
    }
    if (item.type === 'sub-table') {
      walkFormItems(item.children, visitor);
    }
  });
}

/** 提交前对主表/子表中的 input 字段应用 trim 配置 */
export function applyInputTrimFromSchema(
  items: any[],
  data: Record<string, any>,
  phase: 'blur' | 'submit' = 'submit',
) {
  walkFormItems(items, (item) => {
    if (item.type !== 'input' || !item.field) {
      return;
    }

    const raw = data[item.field];
    if (typeof raw !== 'string') {
      return;
    }

    data[item.field] = transformInputValue(raw, item.props, phase);
  });
}

/** 对子表行数据应用 input trim */
export function applyInputTrimToSubTableRows(
  items: any[],
  subTables: Record<string, any[]>,
  phase: 'blur' | 'submit' = 'submit',
) {
  walkFormItems(items, (item) => {
    if (item.type !== 'sub-table' || !item.field || !item.children?.length) {
      return;
    }

    const rows = subTables[item.field];
    if (!rows?.length) {
      return;
    }

    const inputFields = item.children.filter(
      (child: any) => child.type === 'input' && child.field,
    );

    rows.forEach((row) => {
      inputFields.forEach((child: any) => {
        const raw = row[child.field];
        if (typeof raw !== 'string') {
          return;
        }
        row[child.field] = transformInputValue(raw, child.props, phase);
      });
    });
  });
}
