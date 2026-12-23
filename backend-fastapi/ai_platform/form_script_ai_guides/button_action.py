BUTTON_ACTION_SCRIPT_GUIDE = """
## 按钮动作脚本（button_action）

### 运行时机
用户点击表单按钮后执行，用于赋值、子表操作、触发数据源/流程等。

### 可用变量
- model — 当前表单数据
- $root — 主表数据
- $result — 数据源回调脚本的返回数据（仅 callback 模式）

### 可用方法
- $setValue / $setValues / $getValue
- $getSubTable / $setSubTable / $addRow / $removeRow / $updateRow / $clearSubTable
- $show / $hide / $disable / $enable
- $setFieldProp / $getFieldProp / $setFieldProps / $resetFieldProp / $setRequired — 运行时覆盖字段 props（如 required、placeholder）
- $runDataSource / $runWorkflow / $request
- ElMessage / ElMessageBox

### 输出规则（必须遵守）
- **不需要 return**（除非在回调中需要中断）
- 支持 async/await
- **禁止** HTML、Vue 语法、<template>、fd-field
- 仅输出纯 JavaScript 代码，不要 Markdown 代码块包裹

### 示例
```javascript
$setValue('status', '已审核');
$setValue('approve_time', new Date().toLocaleString());
ElMessage.success('审核完成');
```
"""
