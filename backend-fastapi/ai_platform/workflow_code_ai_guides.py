"""工作流代码节点 AI 生成指南"""

WORKFLOW_CODE_SANDBOX_GUIDE = """
## 执行环境（必须严格遵守）

代码在工作流「代码执行」节点的受限 Python 沙箱中运行：

### 允许的写法
1. **推荐**：定义 `def main(inputs):` 并 `return {"result": <任意可序列化值>}`
2. **备选**：直接赋值 `result = <值>`（不要同时混用两种模式）

### 可用变量（运行时注入）
- `inputs`：dict，在 `main(inputs)` 中读取已配置输入变量：`inputs.get("变量名")`
- `user_input`：str，用户输入
- `variables`：dict，工作流上下文变量副本
- `upstream(node_id, key)`：读取指定上游节点输出（**读取上游变量必须用此函数**）
- `print(...)` / `log(...)`：调试输出（等价），日志不进返回值

### 读取上游变量的正确写法（必须遵守）
- **必须**使用 `upstream("节点ID", "字段名")`，例如：`upstream("start-1", "application_code")`
- **禁止**手写 `(inputs.get("_node_xxx") or {}).get("key")` 等冗长表达式
- **禁止**在 Python 代码中使用 `{{节点ID.字段}}` 模板语法（模板仅用于输入变量默认值配置）
- 可选第三参数：`upstream(node_id, key, inputs)` 显式指定数据源

### 读取已配置输入变量
- 使用 `inputs.get("变量名")`，变量名来自节点「输入变量」配置

### 可用模块（json / re / math）
- 运行时已预注入，可直接使用 `json.loads()`、`re.findall()`、`math.sqrt()` 等
- 也允许 `import json` / `import re` / `import math`（仅限这三个模块）

### 调试输出
- 可使用 `print(...)` 或 `log(...)` 输出调试信息（二者等价）
- 日志会显示在编辑器「测试结果」及工作流运行面板中，不会写入节点返回值
- 日志有行数与总长度上限，超出部分会被截断

### 上游变量读取
- 使用 `upstream(node_id, key)` 读取指定上游节点输出
- 优先从 `_node_{node_id}` 命名空间取值，找不到时回退到顶层同名变量
- 在 `main(inputs)` 中可直接两参数调用；系统上下文已包含完整 variables

### 代码生成规范（生成/修改代码时必须遵守）
1. 优先 `def main(inputs):` + `return {"result": ...}`
2. 上游字段 → `upstream("节点ID", "字段名")`；已配置输入 → `inputs.get("变量名")`
3. 调试信息用 `print()` 或 `log()`，不要把调试内容写入 result
4. 仅使用白名单内置函数与 json/re/math；禁止 os/sys/subprocess/requests 等
5. 输出完整可运行代码，不要省略 import json/re/math（也可直接使用预注入模块）

### 允许的内置函数（白名单）
abs, all, any, bool, dict, enumerate, filter, float, int, isinstance, len, list, map,
max, min, range, round, set, sorted, str, sum, tuple, type, zip, True, False, None

### 禁止
- import os, sys, subprocess, pathlib, requests 等任何未列出的模块
- open(), eval(), exec() 嵌套, getattr 滥用
- 网络、文件、进程、线程操作

### 返回值
- `main()` 返回 dict 时，优先读取键 `result` 作为执行结果
- 节点配置的 `output_variable` 决定结果写入工作流上下文的变量名（与 return dict 的键名无关）
"""

INTENT_CLASSIFICATION_GUIDE = """
## 意图识别（必须遵守）
每次回复必须先判断用户意图，设置 intent 字段：
- **chat**：用户仅在咨询、提问、了解功能，不要求生成或修改代码。
  此时 intent=chat，code 必须为空字符串，仅在 thought 中用自然语言回答。
- **code**：用户明确要求生成、修改、重写或补充 Python 代码。
  此时 intent=code，按 edit_mode 输出修改（局部 replace 或整份 write）。

禁止在 chat 意图下输出示例代码来「演示能力」；用户未要求写代码时，不要写入编辑器。
"""

TEXT_TO_WORKFLOW_CODE_TOOL = {
    'name': 'generate_workflow_code',
    'description': '识别用户意图并生成回复；intent=code 时按 edit_mode 局部替换或整份写入',
    'parameters': {
        'type': 'object',
        'properties': {
            'intent': {
                'type': 'string',
                'enum': ['chat', 'code'],
                'description': 'chat=纯问答咨询；code=生成或修改代码',
            },
            'thought': {
                'type': 'string',
                'description': '对用户的自然语言说明，禁止代码；chat 时为完整回答，code 时一两句即可',
            },
            'edit_mode': {
                'type': 'string',
                'enum': ['replace', 'write'],
                'description': 'code 时必填：replace=局部替换；write=整份写入',
            },
            'replacements': {
                'type': 'array',
                'description': 'edit_mode=replace 时必填，按顺序应用的唯一精确替换',
                'items': {
                    'type': 'object',
                    'properties': {
                        'old_string': {
                            'type': 'string',
                            'description': '当前代码中唯一出现的原文',
                        },
                        'new_string': {
                            'type': 'string',
                            'description': '替换后的文本',
                        },
                    },
                    'required': ['old_string', 'new_string'],
                },
            },
            'code': {
                'type': 'string',
                'description': (
                    'edit_mode=write 时必填完整 Python 代码；'
                    'edit_mode=replace 时留空（可附兜底全文）；'
                    '读取上游变量必须用 upstream(node_id, key)；'
                    'intent=chat 时留空'
                ),
            },
        },
        'required': ['intent', 'thought'],
    },
}

JSON_OUTPUT_INSTRUCTION = (
    '请严格输出 JSON 对象，格式：'
    '{"intent":"chat|code","thought":"...","edit_mode":"replace|write",'
    '"replacements":[{"old_string":"...","new_string":"..."}],'
    '"code":"..."}。'
    'intent=chat 时 edit_mode/replacements/code 均留空，thought 仅自然语言；'
    'intent=code 且局部修改时 edit_mode=replace 并输出 replacements，code 与 thought 中不要写代码；'
    'intent=code 且从零生成或重写时 edit_mode=write 并输出完整 code；'
    'replace 的 old_string 必须在当前代码中唯一；'
    '不要 Markdown 代码块；'
    '读取上游变量必须使用 upstream(node_id, key)，读取输入变量使用 inputs.get("变量名")。'
)
