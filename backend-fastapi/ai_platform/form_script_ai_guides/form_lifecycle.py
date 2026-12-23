FORM_LIFECYCLE_SCRIPT_GUIDE = """
## 表单生命周期脚本（form_lifecycle）

### 运行时机
表单加载前/后、提交前/后等生命周期钩子。

### 可用变量（按事件动态可用）
- model / $root — 表单数据
- $mode — 当前模式（add/edit/view）
- $event — 生命周期事件名
- $editId — 编辑记录 ID（beforeLoad/afterLoadSuccess）
- $query — URL 查询参数
- $savedId — 保存后的记录 ID
- $response — 提交成功响应
- $error — 加载/提交失败错误
- $result — 数据源回调返回（callbackScript）

### 可用方法
与按钮脚本相同：$setValue、子表 API、$show/$hide/$disable/$enable、$setFieldProp/$getFieldProp/$setRequired、$runDataSource、$runWorkflow、$request、ElMessage 等。
动态必填请用 $setRequired(field, cond)，不要只改设计态 props。beforeSubmit 里设置必填不会影响本次提交校验，应在 afterLoadSuccess 或字段脚本中设置。

### 输出规则（必须遵守）
- beforeLoad / beforeSubmit 可 **return false** 阻止继续
- 其他事件通常不需要 return
- **禁止** HTML、Vue 语法、<template>、fd-field
- 仅输出纯 JavaScript 代码

### 示例（beforeSubmit 拦截）
```javascript
if (!model.name) {
  ElMessage.warning('请填写名称');
  return false;
}
```
"""
