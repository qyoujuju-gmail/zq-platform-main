FIELD_CUSTOM_SCRIPT_GUIDE = """
## 字段自定义脚本（field_custom）

### 运行时机
当依赖字段变化时自动执行，用于计算当前字段显示值或联动控制其他字段。

### 可用变量
- model — 当前表单数据（主表或子表行）
- field — 当前字段名
- value — 当前字段原始值
- $options — 当前字段下拉选项数组
- model.xxx_selectedItem — 选择器关联记录
- $root — 主表数据（子表字段脚本中）
- $rows — 子表全部行（子表字段脚本中）

### 可用方法
- $show(field) / $hide(field) / $disable(field) / $enable(field)
- $setFieldProp(field, key, value) / $getFieldProp(field, key) — 运行时读写字段 props 覆盖（如 required、placeholder）
- $setFieldProps(field, propsObj) / $resetFieldProp(field, key?) — 批量设置或清除 props 覆盖
- $setRequired(field, required) — 动态切换字段必填（$setFieldProp 语法糖）
- $setValue(field, value) / $getValue(field)
- $runDataSource(code, params?) / $runWorkflow(workflowIdOrCode, inputs?)
- $request.get/post/put/delete/patch — 平台 REST 客户端
- ElMessage / ElMessageBox

### 输出规则（必须遵守）
- **必须 return** 计算结果作为当前字段显示值
- 支持 async/await
- **禁止** HTML、Vue 语法、<template>、fd-field
- 仅输出纯 JavaScript 代码片段，不要 Markdown 代码块包裹

### 示例
```javascript
return model.field_a + ' ' + model.field_b;

if (model.type === 'company') {
  $show('company_name');
  $hide('person_name');
}
$setRequired('gender', model.type === 'person');
return model.company_name;
```
"""
