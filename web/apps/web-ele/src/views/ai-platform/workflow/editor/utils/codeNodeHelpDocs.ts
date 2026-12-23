export interface CodeNodeHelpDocItem {
  name: string;
  descKey: string;
}

export interface CodeNodeHelpDocSection {
  titleKey: string;
  items: CodeNodeHelpDocItem[];
}

export function getCodeNodeApiDocSections(): CodeNodeHelpDocSection[] {
  return [
    {
      titleKey: 'ai-platform.workflow.panels.code.help.runtimeVarsTitle',
      items: [
        {
          name: 'inputs',
          descKey: 'ai-platform.workflow.panels.code.help.runtimeInputs',
        },
        {
          name: 'user_input',
          descKey: 'ai-platform.workflow.panels.code.help.runtimeUserInput',
        },
        {
          name: 'variables',
          descKey: 'ai-platform.workflow.panels.code.help.runtimeVariables',
        },
        {
          name: 'upstream(node_id, key)',
          descKey: 'ai-platform.workflow.panels.code.help.runtimeUpstream',
        },
        {
          name: 'print / log',
          descKey: 'ai-platform.workflow.panels.code.help.runtimePrint',
        },
      ],
    },
    {
      titleKey: 'ai-platform.workflow.panels.code.help.modulesTitle',
      items: [
        {
          name: 'json',
          descKey: 'ai-platform.workflow.panels.code.help.moduleJson',
        },
        {
          name: 're',
          descKey: 'ai-platform.workflow.panels.code.help.moduleRe',
        },
        {
          name: 'math',
          descKey: 'ai-platform.workflow.panels.code.help.moduleMath',
        },
      ],
    },
  ];
}

export function getCodeNodeHelpNoteKeys(): string[] {
  return [
    'ai-platform.workflow.panels.code.help.noteSandbox',
    'ai-platform.workflow.panels.code.help.noteMainReturn',
    'ai-platform.workflow.panels.code.help.notePrintDebug',
    'ai-platform.workflow.panels.code.help.noteTemplateUpstream',
    'ai-platform.workflow.panels.code.help.noteTemplateTest',
  ];
}
