/** 兼容历史配置：移除 api / event / agent，统一迁移 */
export function normalizeCustomButtons(buttons: unknown): any[] {
  if (!Array.isArray(buttons)) return [];

  return buttons.map((btn) => {
    if (btn?.actionType === 'agent') {
      return {
        ...btn,
        actionType: 'message',
        actionConfig: {
          ...(btn.actionConfig || {}),
          message: '',
          messageType: 'warning',
        },
      };
    }
    if (btn?.actionType === 'api') {
      return {
        ...btn,
        actionType: 'link',
        actionConfig: {
          ...(btn.actionConfig || {}),
          url: btn.actionConfig?.apiUrl || '',
          openInNewTab: btn.actionConfig?.openInNewTab ?? false,
        },
      };
    }
    if (btn?.actionType === 'event') {
      return {
        ...btn,
        actionType: 'link',
        actionConfig: {
          ...(btn.actionConfig || {}),
          url: '',
          openInNewTab: false,
        },
      };
    }
    if (btn?.actionType === 'generate_document') {
      const templateIds = Array.isArray(btn.actionConfig?.templateIds)
        ? btn.actionConfig.templateIds
        : [];
      return {
        ...btn,
        actionConfig: {
          ...(btn.actionConfig || {}),
          templateIds,
          autoRefresh: btn.actionConfig?.autoRefresh !== false,
        },
      };
    }
    if (btn?.actionType === 'print_template') {
      // 优先 printTemplateIds；兼容早期误写入 templateIds 的配置
      const printTemplateIds = Array.isArray(btn.actionConfig?.printTemplateIds)
        ? btn.actionConfig.printTemplateIds
        : Array.isArray(btn.actionConfig?.templateIds)
          ? btn.actionConfig.templateIds
          : [];
      const printParams =
        btn.actionConfig?.printParams &&
        typeof btn.actionConfig.printParams === 'object' &&
        !Array.isArray(btn.actionConfig.printParams)
          ? btn.actionConfig.printParams
          : {};
      const { templateIds: _shared, ...restConfig } = btn.actionConfig || {};
      return {
        ...btn,
        actionType: 'print_template',
        actionConfig: {
          ...restConfig,
          printTemplateIds,
          printParams,
        },
      };
    }
    return {
      ...btn,
      actionConfig: btn?.actionConfig || {},
    };
  });
}
