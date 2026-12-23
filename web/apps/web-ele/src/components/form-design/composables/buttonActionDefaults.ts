import { v4 as uuidv4 } from 'uuid';

/** 按钮 / 下拉菜单项共用的 action 默认配置 */
export function createDefaultButtonActionProps() {
  return {
    actionType: 'none',
    actionUrl: '',
    actionScript: '',
    actionDataSourceCode: '',
    actionDataSourceParams: [] as any[],
    actionWorkflowId: '',
    actionWorkflowInputs: [] as any[],
    actionTemplateIds: [] as string[],
    actionAutoRefresh: true,
    actionPrintTemplateIds: [] as string[],
    actionPrintParams: {} as Record<string, unknown>,
  };
}

/** 下拉按钮菜单项默认配置 */
export function createDefaultDropdownMenuItem(label: string) {
  return {
    id: uuidv4().replaceAll('-', ''),
    label,
    divided: false,
    disabled: false,
    ...createDefaultButtonActionProps(),
  };
}

/** 将菜单项包装为 executeButtonAction 可识别的 item 结构 */
export function wrapMenuItemAsButton(menuItem: Record<string, any>) {
  return {
    field: menuItem.id,
    props: menuItem,
  };
}
