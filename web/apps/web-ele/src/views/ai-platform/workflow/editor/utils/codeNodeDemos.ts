export interface CodeNodeDemo {
  key: string;
  labelKey: string;
  descKey: string;
  code: string;
}

export function getCodeNodeDemos(): CodeNodeDemo[] {
  return [
    {
      key: 'basicMain',
      labelKey: 'ai-platform.workflow.panels.code.demos.basicMain.label',
      descKey: 'ai-platform.workflow.panels.code.demos.basicMain.desc',
      code: `def main(inputs):
    # Available: inputs, user_input, variables
    return {"result": inputs.get("user_input")}`,
    },
    {
      key: 'userInput',
      labelKey: 'ai-platform.workflow.panels.code.demos.userInput.label',
      descKey: 'ai-platform.workflow.panels.code.demos.userInput.desc',
      code: `def main(inputs):
    text = str(inputs.get("user_input") or "").strip()
    return {"result": text.upper()}`,
    },
    {
      key: 'jsonParse',
      labelKey: 'ai-platform.workflow.panels.code.demos.jsonParse.label',
      descKey: 'ai-platform.workflow.panels.code.demos.jsonParse.desc',
      code: `def main(inputs):
    raw = inputs.get("payload") or "{}"
    data = json.loads(raw) if isinstance(raw, str) else raw
    return {"result": data.get("name", "")}`,
    },
    {
      key: 'regex',
      labelKey: 'ai-platform.workflow.panels.code.demos.regex.label',
      descKey: 'ai-platform.workflow.panels.code.demos.regex.desc',
      code: `def main(inputs):
    text = str(inputs.get("user_input") or "")
    matches = re.findall(r"\\d+", text)
    return {"result": matches}`,
    },
    {
      key: 'mathCalc',
      labelKey: 'ai-platform.workflow.panels.code.demos.mathCalc.label',
      descKey: 'ai-platform.workflow.panels.code.demos.mathCalc.desc',
      code: `def main(inputs):
    a = float(inputs.get("amount") or 0)
    b = float(inputs.get("rate") or 0)
    return {"result": round(a * (1 + b), 2)}`,
    },
    {
      key: 'mergeInputs',
      labelKey: 'ai-platform.workflow.panels.code.demos.mergeInputs.label',
      descKey: 'ai-platform.workflow.panels.code.demos.mergeInputs.desc',
      code: `def main(inputs):
    return {"result": {
        k: v
        for k, v in inputs.items()
        if not k.startswith("_")
    }}`,
    },
  ];
}
