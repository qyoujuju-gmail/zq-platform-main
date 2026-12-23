# UniApp 表单 JS 能力矩阵

移动端表单脚本能力与 Web 端对齐策略如下。

## 平台支持

| 能力 | H5 / App | 微信小程序 |
|------|----------|------------|
| 公式 DSL `{field}` / `SUM{}` / `DATEDIFF{}` | 完整 | 完整 |
| `showCondition` / `hideCondition` / `isHidden` | 完整 | 完整（`safeEvalCondition`，无 `new Function`） |
| 字段 `customScript` | 完整执行 | 跳过 |
| 生命周期 `lifecycleHooks` | 脚本/数据源/跳转/消息/流程 | 非脚本类动作可用；`script`/`callbackScript` 跳过 |
| 表单内 `button` / `button-dropdown` | 渲染 + 动作执行 | 不渲染 |
| 列表自定义按钮 script/dataSource/workflow | H5 完整 | 提示使用 H5/电脑端 |
| `$show`/`$hide`/`$disable`/`$enable` | 写入 `__fieldStates__` | H5/App only |

## 核心模块

- `utils/script-i18n.js` — 非组件模块的三语文案（`ts()` / `tForm()`）
- `utils/platform-script.js` — 平台探测、`__fieldStates__` 工具
- `utils/form-script-runtime.js` — H5/App 用户脚本运行时
- `utils/form-lifecycle-hooks.js` — 生命周期流水线
- `composables/useFormFormula.js` — 公式自动计算
- `composables/useFieldCustomScript.js` — 字段自定义 JS
- `composables/useButtonAction.js` — 按钮/列表脚本动作

## 接入页面

- `pages-form/detail.vue`
- `pages-form/render/index.vue`
- `pages-workflow/task-detail.vue`
- `pages-workflow/instance-detail.vue`

表单渲染统一通过 `components/form-render/form-render.vue`，需传入 `form-code`、`edit-id`、`mode` 以支持按钮脚本与生命周期上下文。
