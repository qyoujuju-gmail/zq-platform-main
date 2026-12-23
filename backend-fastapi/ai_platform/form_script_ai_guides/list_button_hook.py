LIST_BUTTON_HOOK_SCRIPT_GUIDE = """
## 列表按钮钩子脚本（list_button_hook）

### 运行时机
列表页按钮点击前后、数据源回调等。

### 可用变量
- row — 当前行数据
- selectedRows — 批量选中行
- selectedIds — 批量选中 ID
- $button — 按钮配置
- $event — 按钮事件名
- $getRowField(name) — 获取行字段值
- $result — 数据源回调返回（callbackScript）
- $error — 点击失败错误（afterClickFail）
- $response — 点击成功响应（afterClickSuccess）

### 可用方法（主脚本）
- $runDataSource / $runWorkflow / $request
- ElMessage / ElMessageBox

### 输出规则（必须遵守）
- beforeClick 等可 **return false** 阻止操作
- **禁止** HTML、Vue 语法、<template>、fd-field
- 仅输出纯 JavaScript 代码

### 示例
```javascript
if (row.status === 'locked') {
  ElMessage.warning('记录已锁定');
  return false;
}
```
"""
