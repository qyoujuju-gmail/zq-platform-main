export interface CodeNodeBuiltinExample {
  key: string;
  labelKey: string;
  descKey: string;
  code: string;
}

export function getCodeNodeBuiltinExamples(): CodeNodeBuiltinExample[] {
  return [
    {
      key: 'upstream',
      labelKey: 'ai-platform.workflow.panels.code.builtins.upstream.label',
      descKey: 'ai-platform.workflow.panels.code.builtins.upstream.desc',
      code: 'upstream("node-id", "output_key")',
    },
    {
      key: 'print',
      labelKey: 'ai-platform.workflow.panels.code.builtins.print.label',
      descKey: 'ai-platform.workflow.panels.code.builtins.print.desc',
      code: 'print("debug:", inputs.get("user_input"))',
    },
    {
      key: 'len',
      labelKey: 'ai-platform.workflow.panels.code.builtins.len.label',
      descKey: 'ai-platform.workflow.panels.code.builtins.len.desc',
      code: 'len(inputs.get("user_input") or "")',
    },
    {
      key: 'isinstance',
      labelKey: 'ai-platform.workflow.panels.code.builtins.isinstance.label',
      descKey: 'ai-platform.workflow.panels.code.builtins.isinstance.desc',
      code: 'isinstance(inputs.get("payload"), str)',
    },
    {
      key: 'intFloat',
      labelKey: 'ai-platform.workflow.panels.code.builtins.intFloat.label',
      descKey: 'ai-platform.workflow.panels.code.builtins.intFloat.desc',
      code: 'float(inputs.get("amount") or 0)',
    },
    {
      key: 'minMax',
      labelKey: 'ai-platform.workflow.panels.code.builtins.minMax.label',
      descKey: 'ai-platform.workflow.panels.code.builtins.minMax.desc',
      code: 'max(0, min(int(inputs.get("count") or 0), 100))',
    },
    {
      key: 'sorted',
      labelKey: 'ai-platform.workflow.panels.code.builtins.sorted.label',
      descKey: 'ai-platform.workflow.panels.code.builtins.sorted.desc',
      code: 'sorted(inputs.get("items") or [])',
    },
    {
      key: 'jsonLoads',
      labelKey: 'ai-platform.workflow.panels.code.builtins.jsonLoads.label',
      descKey: 'ai-platform.workflow.panels.code.builtins.jsonLoads.desc',
      code: 'json.loads(inputs.get("payload") or "{}")',
    },
    {
      key: 'reFindall',
      labelKey: 'ai-platform.workflow.panels.code.builtins.reFindall.label',
      descKey: 'ai-platform.workflow.panels.code.builtins.reFindall.desc',
      code: 're.findall(r"\\d+", str(inputs.get("user_input") or ""))',
    },
    {
      key: 'mathSqrt',
      labelKey: 'ai-platform.workflow.panels.code.builtins.mathSqrt.label',
      descKey: 'ai-platform.workflow.panels.code.builtins.mathSqrt.desc',
      code: 'math.sqrt(float(inputs.get("value") or 0))',
    },
  ];
}
