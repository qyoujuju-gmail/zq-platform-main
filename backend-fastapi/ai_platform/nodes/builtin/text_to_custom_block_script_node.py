"""
Text-to-CustomBlockScript 节点

根据自然语言对话生成/修改自定义区块在线脚本文档
"""
import json
import logging
import re
import time
from typing import Any, AsyncGenerator, Dict, List, Optional

from ai_platform.fd_field_component_guide_loader import get_fd_field_component_guide_text
from ai_platform.utils.script_ai_stream_utils import (
    CHANNEL_SEPARATION_GUIDE,
    build_current_file_user_message,
    build_patch_edit_guide,
    build_script_stream_display_content,
    extract_partial_stream_display_for_script_edit,
    extract_script_document_from_stream_buffer,
    sanitize_script_ai_conversation_history,
    sanitize_speech_channel,
    strip_markdown_code_fences,
)
from ai_platform.utils.script_patch_utils import normalize_edit_mode, resolve_script_edit

from ..base import BaseNode, NodeContext, NodeResult
from ..registry import NodeRegistry

logger = logging.getLogger(__name__)

# 用户消息意图：code=要求生成/修改脚本，chat=咨询/问答
_CODE_INTENT_PATTERNS = [
    re.compile(
        r'(生成|创建|编写|写一个|写个|帮我写|帮我生成|帮我做|实现|修改|更新|替换|追加|添加|删除)',
        re.IGNORECASE,
    ),
    re.compile(r'(计算|汇总|统计|展示|显示|渲染).{0,24}(区块|区域|面板|脚本|按钮)?', re.IGNORECASE),
    re.compile(r'^(请|帮我)?(生成|创建|编写|实现)', re.IGNORECASE),
    re.compile(r'\b(generate|create|write|implement|modify|add|update)\b', re.IGNORECASE),
]

_CHAT_INTENT_PATTERNS = [
    re.compile(r'^(你|您)?(能|会|可以)(做|干|帮)?什么', re.IGNORECASE),
    re.compile(r'^(你|您)是谁', re.IGNORECASE),
    re.compile(r'^(如何|怎么|怎样)(使用|用|操作)', re.IGNORECASE),
    re.compile(r'^(介绍|说明|解释)(一下)?', re.IGNORECASE),
    re.compile(r'^什么(是|叫)', re.IGNORECASE),
    re.compile(r'(有什么|有哪些)(功能|能力)', re.IGNORECASE),
    re.compile(r'^(help|what can you|who are you|how do i use|how to use)\b', re.IGNORECASE),
    re.compile(r'(明暗主题|暗色模式|深色模式|亮色模式|dark mode|light mode|跟随系统主题)', re.IGNORECASE),
    re.compile(r'(如何|怎么|怎样).{0,12}(主题|暗色|深色|配色|渐变)', re.IGNORECASE),
    re.compile(
        r'(如何|怎么|怎样).{0,16}(\$setFieldProp|\$getFieldProp|\$setRequired|动态必填|运行时\s*props)',
        re.IGNORECASE,
    ),
    re.compile(r'(\$setFieldProp|\$getFieldProp|\$setRequired).{0,8}(怎么用|如何用|是什么)', re.IGNORECASE),
]

INTENT_CLASSIFICATION_GUIDE = """
## 意图识别（必须遵守）
每次回复必须先判断用户意图，设置 intent 字段：
- **chat**：用户仅在咨询、提问、了解功能，不要求生成或修改脚本。
  例如：「你能干什么」「如何使用」「什么是自定义区块」「脚本 API 有哪些」「在线脚本支持 Vue 吗」「明暗主题怎么用」「$setFieldProp 怎么用」「如何动态必填」。
  此时 intent=chat，script_document 必须为空字符串，仅在 thought 中用自然语言回答。
- **code**：用户明确要求生成、修改、重写或补充在线脚本。
  例如：「生成订单汇总区块」「添加审核按钮」「把合计改成用 amount 字段计算」。
  此时 intent=code，按 edit_mode 输出修改（局部 replace 或整份 write）。

禁止在 chat 意图下输出示例脚本来「演示能力」；用户未要求写代码时，不要写入编辑器。
"""

PATCH_EDIT_GUIDE = build_patch_edit_guide(
    code_field='script_document',
    file_label='current_script',
)

VUE_NOT_SUPPORTED_GUIDE = """
## 不支持 Vue 语法（必须遵守）
在线脚本**不会**经过 Vue 编译器。禁止 Vue 指令与 Composition API，但**必须正常使用**平台声明式组件（见下一节）。

**禁止**（Vue 特有语法）：
- 指令：v-if、v-for、v-model、v-bind、v-on、v-show、@click、:prop 等
- `<script setup>`、export default、defineComponent、import 组件
- ref、reactive、computed、watch、onMounted 等
- JSX/TSX、TypeScript

**不是 Vue、允许且必须使用的平台标签**（禁止因「不能用 Vue」而省略）：
- `<fd-field>`、`<fd-col>`、`<fd-tab-pane>`、`<fd-collapse-item>`、`<fd-step-pane>`、`<fd-menu-item>`
- 这些是表单设计器内置的 HTML 声明式标签，由运行时解析渲染，**与 Vue 无关**
- 需要输入框/下拉/日期/子表/按钮等表单控件时，**必须用 fd-field**，禁止用 `<input>`/`<select>`/`<textarea>` 替代

**其他允许写法**：
- Mustache 插值：`{{ model.field }}`、`{{ $root.field }}`
- 独立 `<style>` 块写 CSS；`<script mounted|updated|unmounted>` 写原生 JS
- 纯装饰 UI（步骤条外壳、卡片布局）可用原生 HTML + CSS + classList
- 步骤/Tab 面板切换用 `.active` + CSS，禁止 v-if/v-show

若用户问是否支持 Vue：intent=chat 时回答「不支持 Vue，但**必须/可以**使用 fd-field 声明式组件嵌入表单控件」。
"""

RENDER_VISIBILITY_GUIDE = """
## 可见内容规则（防止空白，必须遵守）
自定义区块在**设计器画布 / 设计预览**下**不会执行** mounted / updated / unmounted 脚本，只渲染 `<template>` 内的 HTML 与 fd-field。

因此 intent=code 时必须：
1. **`<template>` 必须包含全部用户可见 UI**（HTML、fd-field、Mustache 插值），禁止为空、仅空白或仅 HTML 注释
2. **禁止**仅靠 `<script mounted>` 用 innerHTML / createElement / appendChild 创建整块界面（画布会空白；运行时脚本报错也会无内容）
3. `<script mounted>` 仅用于：事件委托、classList 切换显隐、调用 API；**初始 DOM 结构必须在 template 中写好**
4. 分步 / Tab 面板：所有 step-panel / tab 内容 HTML 写在 template，用 CSS `.panel { display:none }` + `.panel.active { display:block }` 控制显隐
5. 生命周期块必须带属性：`<script mounted>` / `<script updated>` / `<script unmounted>`，禁止无属性的 `<script>...</script>`
6. CSS **必须**写在顶层独立 `<style>` 块（与 template 并列）；**禁止**只写在 `<template>` 内的 `<style>`（运行时不会注入）
7. **禁止**用 CSS 把整块 UI 初始设为不可见，再靠 mounted 脚本才显示：
   - 禁止 `.root { opacity: 0 }` + mounted 里 `.loaded { opacity: 1 }`
   - 禁止 `.card { opacity: 0; transform: translateY(30px) }` + mounted 里加 `.slide-up` 才显示
   - 设计预览不执行脚本 → 上述写法在画布上**完全空白**
   - 动画应用 JS 改 inline style 或 CSS transition，**默认状态必须可见**
8. DOM 操作必须用 **`$container.querySelector` / `$container.getElementById`**，禁止 `document.querySelector`（易误匹配页面其他元素）
"""

FD_FIELD_PRIORITY_GUIDE = """
## fd-field 声明式组件（intent=code 时优先使用，禁止省略）

**核心规则**：只要脚本涉及表单字段的录入、选择、展示或提交，`<template>` 内**必须**使用 `<fd-field>`，
不要写原生 `<input>`/`<select>`/`<button>`，也不要因担心 Vue 语法而改用纯 HTML 占位。

### 何时必须用 fd-field
- 用户要求表单、字段、输入、选择、子表、分步填写字段 → **必须 fd-field**
- 提示词中「数据源主从表」列出的字段 → **必须按 field 名生成 fd-field**（即使画布未拖入）
- 「画布已配置字段」列表中有对应 field → 与数据源保持一致
- 需要栅格/标签页/子表布局 → 用 fd-field 容器（grid/tabs/sub-table）嵌套

### 何时可用原生 HTML
- 仅步骤指示器圆点、进度条、纯展示文字/卡片装饰
- 自定义操作区用 `data-action` + mounted 脚本（也可用 fd-field type=button）

### 语法（必须显式闭合，禁止自闭合 />）
<fd-field type="input" field="name" label="姓名" props='{"clearable":true,"placeholder":"请输入"}'></fd-field>
<fd-field type="select" field="gender" label="性别" options='[{"label":"男","value":"男"}]'></fd-field>
<fd-field type="button" label="提交" props='{"buttonText":"提交","buttonType":"primary"}'></fd-field>

### 容器嵌套
<fd-field type="grid">
  <fd-col span="12"><fd-field type="input" field="name" label="姓名"></fd-field></fd-col>
  <fd-col span="12"><fd-field type="input" field="phone" label="电话"></fd-field></fd-col>
</fd-field>

props/options/rules/data-source 用 JSON 字符串属性；props 键名必须与下方组件属性参考一致。

### type 命名（必须使用组件库正式名称，禁止臆造）
- 日期：**date**（禁止 date-picker、datetime-picker）
- 时间：**time**（禁止 time-picker）
- 数字：**input-number**（禁止 number）
- 多行文本：**textarea**
- 下拉：**select**（禁止 dropdown）
- 日期示例：`<fd-field type="date" field="birth_date" label="出生日期" props='{"placeholder":"选择日期","clearable":true}'></fd-field>`
"""

FD_ICON_GUIDE = """
## 平台图标 fd-icon（intent=code 时装饰性 UI **优先**使用，禁止 Emoji / 手写 SVG）

在线脚本使用与系统 @vben/icons 相同的 **Iconify 字符串**（与菜单、列表按钮、ZqIconPicker 一致）。

### template 内（推荐，设计预览可见）
<fd-icon icon="lucide:graduation-cap" class="size-8"></fd-icon>
<fd-icon icon="lucide:bar-chart-2" size="24" color="#409eff"></fd-icon>
<h1 class="dashboard-title"><fd-icon icon="lucide:graduation-cap" class="size-8 mr-2"></fd-icon>学生数据大屏</h1>

**属性**：
- **icon**（必填）：如 lucide:user、lucide:check、lucide:bar-chart-2、ep:edit
- **class**：Tailwind 类，如 size-5、mr-2、text-primary
- **size**：数字像素（如 24）或 Tailwind size 类名
- **color**：CSS 颜色值
- 必须显式闭合：`></fd-icon>`，禁止自闭合 `/>`

### mounted 脚本动态插入
var svg = await $renderIcon('lucide:check', { size: 20, color: '#67c23a' });
$container.querySelector('.badge').innerHTML = svg;

### 命名规则
- **默认 lucide:** 前缀（user → lucide:user）
- 也支持 ep:、ant-design:、i-carbon: 等 Iconify 集
- **禁止** import @vben/icons；**禁止**用 🎓 等 Emoji 代替已有 lucide 图标
- zq-tabs 页签：fd-tab-pane 的 icon="lucide:user" 属性

### 放置限制
- fd-icon **只能**写在 template 的普通 HTML 结构中（div、h1、span 等）
- **禁止**放在 fd-col、fd-tab-pane、fd-collapse-item 等 fd-field 容器内部
- 页签图标用 fd-tab-pane 的 icon 属性，不要用嵌套 fd-icon

### 图标选用建议
- 标题/大屏：lucide:graduation-cap、lucide:layout-dashboard、lucide:bar-chart-2
- 用户/人员：lucide:user、lucide:users
- 操作/状态：lucide:check、lucide:x、lucide:alert-circle
"""

THEME_GUIDE = """
## 明暗主题（跟随系统，intent=code 时必须遵守）

自定义区块**自动跟随**平台 light/dark 主题：用户偏好（亮色/暗色/跟随系统）会同步到 `html.dark` 与 Element Plus CSS 变量。
CustomBlockHost 宿主会设置 `data-color-scheme="light|dark"` 与 `color-scheme`，与平台保持一致。

### CSS 样式（`<style>` 块）
1. **纯色**背景/文字/边框：**禁止**用同一套 `#fff`、`#000`、`#ffffff`、`background: white`、`color: #333` 等固定色值适配两种主题
2. **必须**优先使用 Element Plus CSS 变量（随主题自动切换），完整参考如下：

**文字**
- `--el-text-color-primary` — 主要文字
- `--el-text-color-regular` — 常规文字
- `--el-text-color-secondary` — 次要/说明文字
- `--el-text-color-placeholder` — 占位符、禁用态

**背景 / 填充**
- `--el-bg-color` — 组件/卡片背景
- `--el-bg-color-page` — 页面底层背景
- `--el-bg-color-overlay` — 浮层/弹窗背景
- `--el-fill-color-blank` — 空白填充底
- `--el-fill-color-light` — 浅色填充（卡片、区块常用）
- `--el-fill-color-lighter` — 更浅填充/悬停底
- `--el-fill-color` / `--el-fill-color-dark` / `--el-fill-color-darker` — 通用/较深/更深填充

**边框**
- `--el-border-color` — 默认边框
- `--el-border-color-light` / `--el-border-color-lighter` / `--el-border-color-extra-light` — 浅/更浅/极浅边框
- `--el-border-color-hover` — 悬停/聚焦边框
- `--el-border-color-dark` — 深色边框

**语义色**
- `--el-color-primary` / `--el-color-success` / `--el-color-warning` / `--el-color-danger` / `--el-color-error` / `--el-color-info`

**语义色浅底**（标签、选中行、提示背景）
- `--el-color-primary-light-9` / `-light-8` / `-light-5` / `--el-color-primary-dark-2`
- `--el-color-success-light-9` / `--el-color-warning-light-9` / `--el-color-danger-light-9` / `--el-color-danger-light-8`

**其他**
- `--el-border-radius-base` — 默认圆角
- `--el-mask-color` — 遮罩层

### 渐变色（linear-gradient / radial-gradient）
1. 每个色停必须是**可计算的具体颜色**（hex、rgb 等）；`var(--el-*)` 解析后也是具体颜色
2. **简单两色**（主题相关）：色停可直接用 `var(--el-color-primary)`、`var(--el-color-primary-light-5)` 等
3. **品牌/多色停/细腻过渡**：在元素上定义 `--g-from`、`--g-to` 等局部变量存具体 hex，并在 light / dark 下分别赋值：
   - 默认（亮色）：`--g-from: #409eff; --g-to: #79bbff;`
   - 暗色覆盖：`[data-color-scheme="dark"] .hero` 或 `html.dark .hero` 下改为 `--g-from: #337ecc; --g-to: #1a3a5c;`
   - `background: linear-gradient(135deg, var(--g-from), var(--g-to));`
4. 正文、边框仍用 `var(--el-text-color-*)`、`var(--el-border-color-*)`；**禁止**渐变背景 + 固定 `#fff` 文字
5. 可选：`color-mix(in srgb, var(--el-color-primary) 40%, var(--el-bg-color))` 从主题色推导中间色
6. **禁止**一套 hex 渐变（如 `#409eff → #79bbff`）不区分明暗用于两种主题

**其他 CSS 规则**
- 仅暗色需要**额外**覆盖时再写 `html.dark .my-card` 或 `[data-color-scheme="dark"] .my-card`
- **fd-field** 嵌入的表单组件已内置主题适配，**无需**为 fd-field 再写明暗样式
- 按钮/步骤条等原生 HTML 装饰：纯色背景、文字、边框用 `var(--el-*)`；渐变见上方渐变色规则

### 脚本 API（mounted / updated / unmounted）
- `$isDark()` — 返回当前是否暗色主题（与 `html.dark` 一致）
- `$getColorScheme()` — 返回 `'light'` 或 `'dark'`
- `$onThemeChange(callback)` — 订阅主题变化，`callback(scheme)`；返回取消函数，**必须在 unmounted 中调用**
- 用户切换主题时，若配置了 `updated` 脚本会自动重跑；也可用 `$onThemeChange` 同步更新 DOM 文案/样式

### fd-icon / $renderIcon
- 装饰图标颜色优先 `var(--el-color-primary)`、`var(--el-color-success)` 等 CSS 变量
- 示例：`<fd-icon icon="lucide:check" color="var(--el-color-success)"></fd-icon>`
- 示例：`await $renderIcon('lucide:check', { size: 20, color: 'var(--el-color-success)' })`

### intent=chat 时回答主题咨询
用户问「明暗主题怎么用」「如何适配暗色模式」「渐变色怎么做」等：intent=chat，在 thought 中说明：
- 纯色/边框/文字用 `var(--el-*)`，禁止一套 hex 用于两种主题
- 渐变色每个色停要具体颜色；简单可用 `var(--el-*)`，复杂用 `--g-from`/`--g-to` 并在 dark 下覆盖
- 脚本可读 `$isDark()` / `$getColorScheme()` / `$onThemeChange`
- fd-field 无需额外处理
**不要**输出 script_document 示例。

### CSS 正例
.summary-card {
  color: var(--el-text-color-primary);
  background: var(--el-fill-color-light);
  border: 1px solid var(--el-border-color-lighter);
  border-radius: 8px;
}
.btn-primary {
  background: var(--el-color-primary);
  color: var(--el-bg-color);
  border: 1px solid var(--el-color-primary);
}
.hero-branded {
  --g-from: #409eff;
  --g-to: #79bbff;
  background: linear-gradient(135deg, var(--g-from), var(--g-to));
  color: var(--el-text-color-primary);
}
[data-color-scheme="dark"] .hero-branded,
html.dark .hero-branded {
  --g-from: #337ecc;
  --g-to: #1a3a5c;
}

### CSS 反例（禁止）
.summary-card { background: #fff; color: #333; border: 1px solid #ddd; }
.btn-primary { background: #409eff; color: #fff; }
.hero-bad { background: linear-gradient(135deg, #409eff, #79bbff); color: #fff; }
"""

CUSTOM_PAGE_GUIDE = """
## 自定义页面（custom_page，intent=code 时必须遵守）

这是**整页**在线脚本，不是表单内嵌区块：
- 页面状态使用 `$page` / `$getPageState(key?)` / `$setPageState(key, value)`，**没有**表单主表 `$root`
- 仍可使用 fd-field（绑定 `$page` 字段）、明暗主题 CSS 变量、$runDataSource、$request、$renderIcon
- 嵌入仪表盘 chart 等组件：在 template 中写 `<pg-widget widget-id="your_widget_id"></pg-widget>`
  - widget-id 必须对应页面 widgets 配置里已有的组件 id
  - 示例：`<div class="page-grid"><pg-widget widget-id="chart_sales"></pg-widget></div>`
- 组件数据源 paramBindings.globalKey 与 $page 字段名一致时，$setPageState 更新会自动刷新 chart；也可在 updated 脚本中 `$refreshWidget(widget_id)`
- template 应做**全页布局**（header/content/sections），默认态必须可见
- 其余 CSS/脚本/主题/渐变色规则与自定义区块一致
"""

CUSTOM_PAGE_SCRIPT_DOCUMENT_TEMPLATE = """
## 标准文档结构与写法（custom_page，intent=code 时必须遵循）

块顺序：
1. `<template>` — 全页 HTML + fd-field + `<pg-widget widget-id="...">`（禁止 Vue 指令）
2. `<script mounted>` — 初始化、事件绑定
3. `<script updated>` — 可选；$page 字段变化时会自动执行，可调用 `$refreshWidget(id)`
4. `<script unmounted>` — 可选
5. `<style>` — 页面 CSS（双列 chart 可用 `.page-chart-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }`）

**状态与插值**：
- fd-field 绑定 `$page` 字段（运行时 model 即 pageState）
- 插值用 `{{ model.field }}`（model 指向 $page）
- 脚本中用 `$getPageState()` / `$setPageState(key, value)`，**禁止** `$root` / `$setValue`

### 示例：筛选 + 双列 chart

<template>
<div class="page-toolbar">
  <fd-field type="date" field="dateRange" label="日期"></fd-field>
</div>
<div class="page-chart-grid">
  <pg-widget widget-id="widget_id_1"></pg-widget>
  <pg-widget widget-id="widget_id_2"></pg-widget>
</div>
</template>

<script updated>
['widget_id_1', 'widget_id_2'].forEach((id) => $refreshWidget(id));
</script>

<style>
.page-toolbar { margin-bottom: 16px; }
.page-chart-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 16px; }
.custom-page-widget-host { min-height: 280px; }
</style>
"""

CUSTOM_BLOCK_SCRIPT_DOCUMENT_TEMPLATE = """
## 标准文档结构与写法（intent=code 时必须遵循）

推荐块顺序（保存后自动拆分到各字段）：
1. `<template>` — **全部可见 UI**（纯 HTML + fd-field；禁止 Vue 指令；禁止留空）
2. `<script mounted>` — 事件绑定、class 切换、API 调用（禁止在此创建整块 DOM）
3. `<script updated>` — 可选，依赖字段变化时执行（需配置 scriptDeps）
4. `<script unmounted>` — 可选，清理定时器/监听器
5. `<style>` — 原生 CSS（**有样式时必须输出此块**）

**可见性规则（重要）**：
- 设计预览不执行脚本 → template 必须自带完整可见结构
- 禁止 mounted-only 或 empty template + mounted 的组合
- 禁止 opacity:0 / visibility:hidden 作为初始态，等 mounted 加 class 才显示
- DOM 查询使用 $container，不用 document

**样式规则（重要）**：
- 需要 CSS 时**必须**输出独立 `<style>...</style>` 块，与 template/script 并列
- 不要只写 HTML 结构却省略 style；步骤条、卡片、按钮等 UI 组件必须配套 CSS
- 面板显隐用 CSS：`.panel { display: none; }` + `.panel.active { display: block; }`
- 步骤/Tab 高亮用 class：`.step-item.active .step-circle { ... }`

**交互规则**：
- 按钮点击用事件委托：`$container.addEventListener('click', (e) => { const btn = e.target.closest('[data-action="xxx"]'); ... })`
- 按钮加 `data-action="next"` 等属性，不要用 @click
- 状态切换用原生 JS：`element.classList.toggle('active', condition)`

### 完整示例：三步向导 + fd-field 表单（推荐写法）

<template>
<div class="step-wrapper">
  <div class="step-indicator">
    <div class="step-item active" data-step="1"><span class="step-circle"><fd-icon icon="lucide:circle" class="size-4"></fd-icon></span><span class="step-label">基本信息</span></div>
    <div class="step-item" data-step="2"><span class="step-circle">2</span><span class="step-label">联系方式</span></div>
    <div class="step-item" data-step="3"><span class="step-circle">3</span><span class="step-label">确认</span></div>
  </div>
  <div class="step-content">
    <div class="step-panel active" data-step="1">
      <fd-field type="input" field="name" label="姓名" props='{"placeholder":"请输入姓名"}'></fd-field>
      <fd-field type="input" field="student_no" label="学号" props='{"placeholder":"请输入学号"}'></fd-field>
    </div>
    <div class="step-panel" data-step="2">
      <fd-field type="input" field="phone" label="电话" props='{"placeholder":"请输入电话"}'></fd-field>
      <fd-field type="input" field="email" label="邮箱" props='{"placeholder":"请输入邮箱"}'></fd-field>
    </div>
    <div class="step-panel" data-step="3">
      <p>姓名：{{ model.name || '—' }}</p>
      <p>学号：{{ model.student_no || '—' }}</p>
      <p>电话：{{ model.phone || '—' }}</p>
    </div>
  </div>
  <div class="step-actions">
    <button class="btn btn-prev" data-action="prev" disabled>上一步</button>
    <button class="btn btn-next" data-action="next">下一步</button>
  </div>
</div>
</template>

<script mounted>
const container = $container;
let currentStep = 1;
const totalSteps = 3;
const stepItems = container.querySelectorAll('.step-item');
const stepPanels = container.querySelectorAll('.step-panel');
const prevBtn = container.querySelector('[data-action="prev"]');
const nextBtn = container.querySelector('[data-action="next"]');
function updateUI() {
  stepItems.forEach(item => {
    const step = parseInt(item.dataset.step, 10);
    item.classList.toggle('active', step === currentStep);
    item.classList.toggle('completed', step < currentStep);
  });
  stepPanels.forEach(panel => {
    panel.classList.toggle('active', parseInt(panel.dataset.step, 10) === currentStep);
  });
  prevBtn.disabled = currentStep === 1;
  nextBtn.textContent = currentStep === totalSteps ? '完成' : '下一步';
}
container.addEventListener('click', function(e) {
  const btn = e.target.closest('button[data-action]');
  if (!btn) return;
  if (btn.dataset.action === 'next') {
    if (currentStep < totalSteps) { currentStep++; updateUI(); }
    else { ElMessage.success('已完成'); }
  } else if (btn.dataset.action === 'prev' && currentStep > 1) {
    currentStep--; updateUI();
  }
});
updateUI();
</script>

<style>
.step-wrapper { max-width: 640px; margin: 0 auto; }
.step-indicator { display: flex; justify-content: space-between; margin-bottom: 24px; }
.step-item { display: flex; flex-direction: column; align-items: center; }
.step-circle { width: 28px; height: 28px; border-radius: 50%; border: 2px solid var(--el-border-color); display: flex; align-items: center; justify-content: center; color: var(--el-text-color-secondary); }
.step-item.active .step-circle { background: var(--el-color-primary); border-color: var(--el-color-primary); color: var(--el-bg-color); }
.step-panel { display: none; }
.step-panel.active { display: block; }
.step-actions { display: flex; justify-content: space-between; margin-top: 16px; }
.btn { padding: 8px 20px; border: none; border-radius: 4px; cursor: pointer; }
.btn-next { background: var(--el-color-primary); color: var(--el-bg-color); }
</style>
"""

CUSTOM_BLOCK_SCRIPT_GUIDE = """
## 文档格式（必须遵守）
外观类似 Vue SFC，但**不是 Vue 组件**，仅允许以下块：
1. `<template>` — HTML 模板，支持 `{{ model.field }}`、`{{ $root.field }}`、`{{ model.field || '默认值' }}`
2. `<script mounted>` — 挂载后执行一次
3. `<script updated>` — 依赖字段变化时执行
4. `<script unmounted>` — 卸载前清理
5. `<style>` — 原生 CSS 样式（保存后注入区块容器；**必须**为顶层独立块，禁止只写在 template 内）

## 可见 UI 必须在 template（详见上方「可见内容规则」）
- intent=code 时 `<template>` 非空且含可见内容，禁止 script-only
- mounted 脚本不得承担首次渲染职责

## fd-field 声明式组件（详见上方 FD_FIELD 优先规则）
在 `<template>` 内使用 `<fd-field>` 嵌入组件库真实表单组件（由 PreviewItem 渲染），**不要**用原生 HTML 模拟 input/select。

语法：
<fd-field type="input" field="name" label="姓名" props='{"clearable":true}'></fd-field>
<fd-field type="select" field="gender" label="性别" props='{}' options='[{"label":"男","value":"男"}]'></fd-field>

**重要**：fd-field 必须使用显式闭合标签 `></fd-field>`，不要使用自闭合 `/>`（HTML 解析会出错）。

容器嵌套：
- grid: `<fd-field type="grid"><fd-col span="12"><fd-field ...></fd-field></fd-col></fd-field>`
- sub-table: `<fd-field type="sub-table" field="items"><fd-field type="input" field="name"></fd-field></fd-field>`
- tabs: `<fd-field type="tabs"><fd-tab-pane label="Tab1" name="t1"><fd-field ...></fd-field></fd-tab-pane></fd-field>`

props、rules、options、data-source 等使用 JSON 字符串属性（kebab-case），与 FormItemSchema 一致。
生成 fd-field 时 props 键必须与下方「各组件 type 详细属性」中的默认值键完全一致，不要臆造属性名。

示例：
<template>
<div><p>姓名：{{ model.name || '—' }}</p></div>
<fd-field type="input" field="name" label="姓名" props='{"placeholder":"请输入"}'></fd-field>
<fd-field type="button" label="提交" props='{"buttonText":"提交","buttonType":"primary"}'></fd-field>
</template>

<script mounted>
$container.addEventListener('click', async (e) => {
  const btn = e.target.closest('[data-action="approve"]');
  if (!btn) return;
  $setValue('status', '已提交');
  ElMessage.success('提交成功');
});
</script>

## 可用运行时 API
- model — 当前表单数据
- $root — 主表数据
- $container — 区块 DOM 容器（querySelector、addEventListener）
- $setValue(field, value) / $setValues(obj) / $getValue(field)
- $getSubTable(name) / $setSubTable / $addRow / $removeRow / $updateRow / $clearSubTable
- $show(field) / $hide(field) / $disable(field) / $enable(field)
- $setFieldProp(field, key, value) / $getFieldProp(field, key) — 运行时读写 fd-field props 覆盖（required、placeholder、clearable 等）
- $setFieldProps(field, propsObj) / $resetFieldProp(field, key?) — 批量设置或清除 props 覆盖
- $setRequired(field, required) — 动态切换字段必填（$setFieldProp 语法糖）
- $runDataSource(code, params?) / $runWorkflow(workflowIdOrCode, inputs?)
- $request — 平台 REST 客户端（基于 requestClient，自动鉴权）。无需 import。
  - $request.get(url, { params }) / $request.post(url, data) / put / delete / patch
  - url 必须以 /api/ 开头，禁止外链；优先用 $runDataSource，仅在需要固定 REST 路径时用 $request
- $renderIcon(icon, options?) — 返回 Iconify SVG HTML 字符串（需 await）。options: { size, className, color }
  - 示例：await $renderIcon('lucide:check', { size: 20, color: 'var(--el-color-success)' })
- $isDark() — 当前是否暗色主题
- $getColorScheme() — 返回 'light' | 'dark'
- $onThemeChange(callback) — 订阅主题变化，返回取消函数（unmounted 中清理）
- ElMessage / ElMessageBox（支持 await）

动态必填示例（updated 脚本，需配置 scriptDeps: type）：
$setRequired('gender', model.type === 'person');

## 编写建议
- **纯色/边框/文字优先 var(--el-*)**；渐变色每个色停要具体颜色，复杂渐变用 `--g-from`/`--g-to` 并在 dark 下覆盖（详见上方明暗主题规则）
- **装饰性图标优先 `<fd-icon icon="lucide:...">`**，禁止 Emoji / 手写 SVG
- **所有可见内容写在 `<template>`，且 CSS 默认态必须可见**；设计预览不跑 mounted 脚本
- **禁止** opacity:0 + mounted 里 addClass('loaded') 的入场写法
- DOM 操作用 `$container.querySelector`，不要用 `document.querySelector`
- 表单字段**必须**用 fd-field；步骤条/卡片等装饰可用原生 HTML
- 按钮点击推荐事件委托：`$container.addEventListener('click', ...)`
- 有 UI 样式时**必须**输出独立 `<style>` 块
- updated 脚本配合属性面板的 scriptDeps 使用
- 字段 A 决定字段 B 是否必填：用 $setRequired('b', model.a === 'x')，并在属性面板配置 scriptDeps: a；不要只改设计态 props.required
- $setFieldProp 仅支持主表字段名；不可覆盖 type/field/id/label；显隐仍用 $show/$hide
- 需要请求数据时：优先 $runDataSource；固定 REST 用 $request.get('/api/...', { params })
- intent=code 时按 edit_mode 输出 replace 或 write，不要 Markdown 包裹
"""

TEXT_TO_CUSTOM_BLOCK_SCRIPT_TOOL = {
    'name': 'generate_custom_block_script',
    'description': '识别用户意图并生成回复；intent=code 时按 edit_mode 局部替换或整份写入',
    'parameters': {
        'type': 'object',
        'properties': {
            'intent': {
                'type': 'string',
                'enum': ['chat', 'code'],
                'description': 'chat=纯问答咨询；code=生成或修改脚本文档',
            },
            'thought': {
                'type': 'string',
                'description': '对用户的自然语言说明，禁止 HTML/代码；chat 时为完整回答，code 时一两句即可',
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
                            'description': '当前文档中唯一出现的原文',
                        },
                        'new_string': {
                            'type': 'string',
                            'description': '替换后的文本',
                        },
                    },
                    'required': ['old_string', 'new_string'],
                },
            },
            'script_document': {
                'type': 'string',
                'description': (
                    'edit_mode=write 时必填完整脚本文档；'
                    'edit_mode=replace 时留空（可附兜底全文）；intent=chat 时留空'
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
    '"script_document":"..."}。'
    'intent=chat 时 edit_mode/replacements/script_document 均留空，thought 仅自然语言；'
    'intent=code 且局部修改时 edit_mode=replace 并输出 replacements，script_document 与 thought 中不要写代码；'
    'intent=code 且从零生成或重写时 edit_mode=write 并输出完整 script_document；'
    'replace 的 old_string 必须在当前文档中唯一；'
    'script_document 的 <template> 须含非空可见 HTML/fd-field/fd-icon；'
    '不要 Markdown 代码块。'
)


def detect_custom_block_user_intent(user_description: str) -> str:
    """规则识别用户消息意图，返回 chat / code / unknown。"""
    text = (user_description or '').strip()
    if not text:
        return 'unknown'

    for pattern in _CODE_INTENT_PATTERNS:
        if pattern.search(text):
            return 'code'

    for pattern in _CHAT_INTENT_PATTERNS:
        if pattern.search(text):
            return 'chat'

    return 'unknown'


def normalize_custom_block_intent(raw: Any) -> Optional[str]:
    if raw is None:
        return None
    value = str(raw).strip().lower()
    if value in ('chat', 'code'):
        return value
    return None


def resolve_custom_block_response_intent(
    user_description: str,
    llm_result: Dict[str, Any],
    *,
    is_valid_script_document,
) -> str:
    """综合规则与 LLM 输出，确定最终 intent。"""
    rule_intent = detect_custom_block_user_intent(user_description)
    if rule_intent == 'chat':
        return 'chat'
    if rule_intent == 'code':
        return 'code'

    llm_intent = normalize_custom_block_intent(llm_result.get('intent'))
    script_document = str(llm_result.get('script_document', '') or '').strip()
    replacements = llm_result.get('replacements') or []
    edit_mode = normalize_edit_mode(llm_result.get('edit_mode'))

    if edit_mode == 'replace' and replacements:
        return 'code'

    if llm_intent == 'chat':
        return 'chat'
    if llm_intent == 'code':
        if script_document and is_valid_script_document(script_document):
            return 'code'
        return 'chat'

    if script_document and is_valid_script_document(script_document):
        return 'code'
    return 'chat'


def build_custom_block_intent_hint(user_description: str) -> str:
    rule_intent = detect_custom_block_user_intent(user_description)
    if rule_intent == 'chat':
        return (
            '【本轮意图判定：chat】用户似乎在咨询或提问，请 intent=chat，'
            'script_document 留空，仅用 thought 自然语言回答，不要输出脚本文档。'
        )
    if rule_intent == 'code':
        return (
            '【本轮意图判定：code】用户要求生成或修改脚本，请 intent=code；'
            '局部改动用 edit_mode=replace + replacements，从零/重写用 edit_mode=write + script_document。'
        )
    return (
        '【本轮意图判定：unknown】请先判断用户是要咨询（chat）还是要写/改脚本（code），'
        '再设置 intent；咨询时不要输出 script_document。'
    )


@NodeRegistry.register
class TextToCustomBlockScriptNode(BaseNode):
    """自然语言对话生成/修改自定义区块脚本"""

    node_type = 'text_to_custom_block_script'
    node_name = 'Text-to-CustomBlockScript'
    node_category = 'form'
    node_icon = 'code'
    node_description = '根据对话生成或修改自定义区块在线脚本'

    def execute(self, context: NodeContext) -> NodeResult:
        import asyncio

        loop = asyncio.get_event_loop()
        if loop.is_running():
            import concurrent.futures
            with concurrent.futures.ThreadPoolExecutor() as executor:
                future = executor.submit(asyncio.run, self.execute_async(context))
                return future.result()
        return loop.run_until_complete(self.execute_async(context))

    async def execute_async(self, context: NodeContext) -> NodeResult:
        start_time = time.time()
        try:
            async for event in self.stream_events_async(context):
                if event.get('type') == 'complete':
                    payload = {
                        key: value
                        for key, value in event.items()
                        if key != 'type'
                    }
                    if 'replacements' not in payload:
                        payload['replacements'] = []
                    if 'edit_mode' not in payload:
                        payload['edit_mode'] = None
                    return NodeResult(
                        success=True,
                        output=payload,
                        elapsed_time=int((time.time() - start_time) * 1000),
                    )
                if event.get('type') == 'error':
                    return NodeResult(
                        success=False,
                        error=event.get('message', '生成失败'),
                        elapsed_time=int((time.time() - start_time) * 1000),
                    )
            return NodeResult(success=False, error='未收到生成结果')
        except Exception as exc:
            logger.exception('TextToCustomBlockScriptNode 执行失败: %s', exc)
            return NodeResult(success=False, error=f'节点执行失败: {str(exc)}')

    async def stream_events_async(
        self,
        context: NodeContext,
    ) -> AsyncGenerator[Dict[str, Any], None]:
        try:
            parsed = self._parse_runtime_config(context)
            if parsed.get('error'):
                yield {'type': 'error', 'message': parsed['error']}
                return

            user_description = parsed['user_description']
            model_id = parsed['model_id']
            conversation_history = parsed['conversation_history']
            current_script = parsed['current_script']
            form_fields = parsed['form_fields']
            table_configs = parsed['table_configs']
            form_name = parsed['form_name']
            form_code = parsed['form_code']
            block_label = parsed['block_label']
            is_custom_page = bool(parsed.get('is_custom_page', False))
            page_widgets = parsed.get('page_widgets') or []
            enable_thinking = bool(parsed.get('enable_thinking', True))

            from ai_platform.services.llm_service import LLMService
            from ai_platform.utils.llm_attachment_utils import (
                build_thinking_request_kwargs,
                resolve_model_capabilities,
                should_use_function_calling,
            )

            llm_service = LLMService(context.db_session)
            model_caps = await resolve_model_capabilities(context.db_session, model_id)
            use_function_calling = should_use_function_calling(model_caps)
            thinking_kwargs = build_thinking_request_kwargs(
                model_caps.get('provider_type', ''),
                enable_thinking=enable_thinking,
            )

            table_configs_context = self._build_table_configs_context(table_configs)
            fields_context = self._build_fields_context(form_fields)
            page_widgets_context = self._build_page_widgets_context(page_widgets)
            messages = self._build_chat_messages(
                user_description=user_description,
                conversation_history=conversation_history,
                current_script=current_script,
                table_configs_context=table_configs_context,
                fields_context=fields_context,
                page_widgets_context=page_widgets_context,
                form_name=form_name,
                form_code=form_code,
                block_label=block_label,
                is_custom_page=is_custom_page,
                use_function_calling=use_function_calling,
            )

            reasoning_content = ''
            content_buffer = ''
            llm_result = None
            raw_response = ''

            if use_function_calling:
                try:
                    response = await llm_service.chat_async(
                        model_id=model_id,
                        messages=messages,
                        temperature=0.2,
                        max_tokens=8192,
                        tools=[TEXT_TO_CUSTOM_BLOCK_SCRIPT_TOOL],
                        tool_choice='required',
                        **thinking_kwargs,
                    )
                    if response.tool_calls:
                        tool_call = response.tool_calls[0]
                        if tool_call.name == 'generate_custom_block_script':
                            arguments = tool_call.arguments
                            if isinstance(arguments, str):
                                try:
                                    llm_result = json.loads(arguments)
                                except json.JSONDecodeError:
                                    llm_result = None
                            else:
                                llm_result = arguments
                except Exception as fc_error:
                    logger.warning(
                        'TextToCustomBlockScriptNode - Function Calling 失败: %s',
                        fc_error,
                    )

            if not llm_result:
                fallback_messages = self._build_chat_messages(
                    user_description=user_description,
                    conversation_history=conversation_history,
                    current_script=current_script,
                    table_configs_context=table_configs_context,
                    fields_context=fields_context,
                    page_widgets_context=page_widgets_context,
                    form_name=form_name,
                    form_code=form_code,
                    block_label=block_label,
                    is_custom_page=is_custom_page,
                    use_function_calling=False,
                )
                content_buffer = ''
                async for chunk in llm_service.chat_stream(
                    model_id=model_id,
                    messages=fallback_messages,
                    temperature=0.2,
                    max_tokens=8192,
                    **thinking_kwargs,
                ):
                    if enable_thinking and chunk.reasoning_content:
                        reasoning_content += chunk.reasoning_content
                        yield {'type': 'thought', 'content': reasoning_content}
                    if chunk.content:
                        content_buffer += chunk.content
                        display = extract_partial_stream_display_for_script_edit(
                            content_buffer,
                            code_key='script_document',
                            thought_key='thought',
                            language='html',
                        )
                        if display:
                            yield {'type': 'content', 'content': display}

                raw_response = content_buffer
                llm_result = self._parse_llm_response(content_buffer)
            elif not raw_response:
                raw_response = json.dumps(llm_result or {}, ensure_ascii=False)

            if not llm_result:
                yield {
                    'type': 'error',
                    'message': 'LLM 响应解析失败，请重试',
                    'raw_response': raw_response,
                }
                return

            thought = sanitize_speech_channel(
                str(llm_result.get('thought', '') or '').strip(),
            )

            llm_result_for_intent = dict(llm_result)
            fallback_document = strip_markdown_code_fences(
                str(llm_result.get('script_document', '') or '').strip(),
            )
            if fallback_document and not self._is_valid_script_document(fallback_document):
                fallback_document = ''
            if not fallback_document and content_buffer.strip():
                fallback_document = extract_script_document_from_stream_buffer(content_buffer)
            if fallback_document and self._is_valid_script_document(fallback_document):
                llm_result_for_intent['script_document'] = fallback_document
                if not normalize_custom_block_intent(llm_result.get('intent')):
                    llm_result_for_intent['intent'] = 'code'
            else:
                llm_result_for_intent['script_document'] = ''

            intent = resolve_custom_block_response_intent(
                user_description,
                llm_result_for_intent,
                is_valid_script_document=self._is_valid_script_document,
            )

            if not thought:
                thought = (
                    '已按需求更新脚本。'
                    if intent == 'code'
                    else sanitize_speech_channel(reasoning_content)
                )

            edit_mode: Optional[str] = None
            replacements: List[Dict[str, str]] = []
            script_document = ''

            if intent == 'code':
                edit_result = resolve_script_edit(
                    current_script,
                    llm_result_for_intent,
                    intent='code',
                )
                if not edit_result.ok:
                    intent = 'chat'
                    patch_error = edit_result.error or '脚本修改应用失败，请重试'
                    if thought:
                        thought = f'{thought}\n\n（{patch_error}）'
                    else:
                        thought = patch_error
                    stream_display = thought
                else:
                    script_document = edit_result.document
                    edit_mode = edit_result.edit_mode
                    replacements = edit_result.replacements

                    if edit_result.edit_mode == 'replace':
                        patch_count = len(replacements)
                        stream_display = '\n\n'.join(
                            part
                            for part in (
                                thought,
                                f'已应用 {patch_count} 处局部修改。',
                            )
                            if part
                        )
                    else:
                        stream_display = build_script_stream_display_content(
                            thought,
                            script_document,
                            'html',
                        )
            else:
                stream_display = thought

            if stream_display:
                yield {'type': 'content', 'content': stream_display}

            if intent == 'chat':
                yield {
                    'type': 'complete',
                    'intent': 'chat',
                    'thought': thought or '请问有什么可以帮您的？如需生成脚本，请描述具体需求。',
                    'reasoning': reasoning_content,
                    'script_document': '',
                    'edit_mode': None,
                    'replacements': [],
                }
                return

            if not script_document:
                yield {
                    'type': 'complete',
                    'intent': 'chat',
                    'thought': thought or '未能生成有效脚本，请补充具体需求描述。',
                    'reasoning': reasoning_content,
                    'script_document': '',
                    'edit_mode': None,
                    'replacements': [],
                }
                return

            if not self._is_valid_script_document(script_document):
                yield {
                    'type': 'complete',
                    'intent': 'chat',
                    'thought': (
                        thought
                        or '生成的脚本文档格式无效：<template> 须含非空可见内容，'
                        '禁止仅靠 mounted/updated 脚本渲染 UI'
                    ),
                    'reasoning': reasoning_content,
                    'script_document': '',
                    'edit_mode': None,
                    'replacements': [],
                }
                return

            yield {
                'type': 'complete',
                'intent': 'code',
                'thought': thought,
                'reasoning': reasoning_content,
                'script_document': script_document,
                'edit_mode': edit_mode,
                'replacements': replacements,
            }
        except Exception as exc:
            logger.exception('TextToCustomBlockScriptNode 流式执行失败: %s', exc)
            yield {'type': 'error', 'message': f'节点执行失败: {str(exc)}'}

    def _parse_runtime_config(self, context: NodeContext) -> Dict[str, Any]:
        cfg = dict(context.node_config or {}) if isinstance(context.node_config, dict) else {}
        if isinstance(self.config, dict):
            cfg.update(self.config)

        user_description = str(cfg.get('user_description', '') or '').strip()
        model_id = cfg.get('model_id', '')
        conversation_history = cfg.get('conversation_history') or []
        current_script = str(cfg.get('current_script', '') or '')
        form_fields = cfg.get('form_fields') or []
        table_configs = cfg.get('table_configs') or []
        form_name = str(cfg.get('form_name', '') or '')
        form_code = str(cfg.get('form_code', '') or '')
        block_label = str(cfg.get('block_label', '') or '')
        is_custom_page = bool(cfg.get('is_custom_page', False))
        page_widgets = cfg.get('page_widgets') or []

        if isinstance(conversation_history, str):
            try:
                conversation_history = json.loads(conversation_history)
            except json.JSONDecodeError:
                conversation_history = []

        if isinstance(form_fields, str):
            try:
                form_fields = json.loads(form_fields)
            except json.JSONDecodeError:
                form_fields = []

        if isinstance(table_configs, str):
            try:
                table_configs = json.loads(table_configs)
            except json.JSONDecodeError:
                table_configs = []

        if isinstance(page_widgets, str):
            try:
                page_widgets = json.loads(page_widgets)
            except json.JSONDecodeError:
                page_widgets = []

        if not user_description:
            return {'error': '请输入脚本需求描述'}
        if not model_id:
            return {'error': '请选择 AI 模型'}

        return {
            'user_description': user_description,
            'model_id': model_id,
            'conversation_history': conversation_history,
            'current_script': current_script,
            'form_fields': form_fields,
            'table_configs': table_configs,
            'form_name': form_name,
            'form_code': form_code,
            'block_label': block_label,
            'is_custom_page': is_custom_page,
            'page_widgets': page_widgets if isinstance(page_widgets, list) else [],
            'enable_thinking': cfg.get('enable_thinking', True),
        }

    def _build_page_widgets_context(self, page_widgets: List[Dict[str, Any]]) -> str:
        if not page_widgets:
            return (
                '（页面尚未配置 chart 组件；若用户需要 chart，在 template 中使用 '
                '<pg-widget widget-id="...">，并提示用户在「组件管理」中创建对应组件）'
            )
        lines = [
            '以下是页面**已配置的组件**（pg-widget 的 widget-id 必须从此列表选择，禁止编造 id）：',
        ]
        valid_count = 0
        for item in page_widgets:
            if not isinstance(item, dict):
                continue
            widget_id = str(item.get('id') or item.get('i') or '').strip()
            if not widget_id:
                continue
            valid_count += 1
            widget_type = str(item.get('type') or '').strip()
            title = str(item.get('title') or '').strip()
            label = f'{title} ({widget_type})' if title else widget_type
            lines.append(f'- id="{widget_id}" type="{widget_type}" title="{label}"')
        if valid_count == 0:
            return (
                '（页面尚未配置 chart 组件；若用户需要 chart，在 template 中使用 '
                '<pg-widget widget-id="...">，并提示用户在「组件管理」中创建对应组件）'
            )
        return '\n'.join(lines)

    def _build_table_configs_context(self, table_configs: List[Dict[str, Any]]) -> str:
        """将数据源主表/从表完整字段信息格式化为 AI 提示词。"""
        if not table_configs:
            return '（未配置数据源主从表）'

        from ai_platform.nodes.builtin.form_ui_design_node import FormUIDesignNode

        ui_node = FormUIDesignNode()
        lines = [
            '以下是表单绑定的**完整主表与所有从表**（数据库字段，生成 fd-field 时以此为准）：',
            '- 主表字段：`<fd-field type="..." field="{name}" label="{comment}"></fd-field>`，绑定 model.{name}',
            '- 从表：先写 `<fd-field type="sub-table" field="{tableName}" label="{alias}">`，'
            '内层嵌套列 fd-field，列 field 用列名（不含表名前缀）',
            '- 即使画布尚未拖入某字段，只要在下表存在，仍应生成对应 fd-field',
            '',
        ]

        for table in table_configs:
            if not isinstance(table, dict):
                continue
            table_name = str(table.get('tableName') or '')
            alias = str(table.get('alias') or table_name)
            table_type = str(table.get('type') or 'main')
            type_label = '主表' if table_type == 'main' else '从表'
            lines.append(f'### [{type_label}] {alias} (tableName="{table_name}")')

            if table_type == 'sub':
                foreign_key = str(table.get('foreignKey') or '')
                related_field = str(table.get('relatedField') or '')
                relation_type = str(table.get('relationType') or 'one-to-many')
                lines.append(
                    f'- 关系：{relation_type}，外键 `{foreign_key}` → 主表 `{related_field}`'
                )
                lines.append(
                    f'- 子表容器：`<fd-field type="sub-table" field="{table_name}" '
                    f'label="{alias}">...</fd-field>`'
                )
            else:
                lines.append('- 主表字段直接放在 template 根级 fd-field 中')

            field_lines: List[str] = []
            for field in table.get('fields') or []:
                if not isinstance(field, dict):
                    continue
                name = str(field.get('name') or '')
                if not name or name in ui_node.SYSTEM_FIELDS:
                    continue
                if table_type == 'sub':
                    fk = str(table.get('foreignKey') or '')
                    if fk and name == fk:
                        continue
                comment = str(field.get('comment') or name)
                field_type = str(field.get('type') or 'varchar')
                nullable = field.get('nullable', True)
                pk = field.get('isPrimaryKey', False)
                flags: List[str] = []
                if pk:
                    flags.append('主键')
                flags.append('可空' if nullable else '必填')
                field_lines.append(
                    f'  - `{name}`: {comment} ({field_type}, {", ".join(flags)})'
                )

            if field_lines:
                lines.extend(field_lines)
            else:
                lines.append('  - （无业务字段）')
            lines.append('')

        return '\n'.join(lines).strip()

    def _build_fields_context(self, form_fields: List[Dict[str, Any]]) -> str:
        if not form_fields:
            return '（画布暂无已配置字段；请优先依据上方数据源主从表生成 fd-field）'
        lines = [
            '以下是**画布上已配置**的字段（与数据源对照，生成时保持一致）：',
        ]
        for field in form_fields:
            label = field.get('label') or field.get('field') or ''
            name = field.get('field') or ''
            ftype = field.get('type') or field.get('componentType') or 'input'
            group = field.get('group') or ''
            insert_code = field.get('insertCode') or f'model.{name}'
            prefix = f'[{group}] ' if group else ''
            lines.append(
                f'- {prefix}{label} → field="{name}" '
                f'(建议 type="{ftype}"，插值 {insert_code})'
            )
        return '\n'.join(lines)

    def _build_chat_messages(
        self,
        *,
        user_description: str,
        conversation_history: List[Dict[str, str]],
        current_script: str,
        table_configs_context: str,
        fields_context: str,
        form_name: str,
        form_code: str,
        block_label: str,
        is_custom_page: bool = False,
        page_widgets_context: str = '',
        use_function_calling: bool,
    ) -> List[Dict[str, str]]:
        assistant_role = (
            '你是页面开发中的自定义页面脚本助手。'
            if is_custom_page
            else '你是表单设计器中的自定义区块脚本助手。'
        )
        if is_custom_page:
            system_parts = [
                assistant_role
                + '禁止 Vue 语法，但**必须**使用 fd-field 声明式组件（绑定 $page）与 pg-widget 嵌入 chart。',
                INTENT_CLASSIFICATION_GUIDE,
                CHANNEL_SEPARATION_GUIDE,
                PATCH_EDIT_GUIDE,
                RENDER_VISIBILITY_GUIDE,
                FD_ICON_GUIDE,
                THEME_GUIDE,
                VUE_NOT_SUPPORTED_GUIDE,
                CUSTOM_PAGE_GUIDE,
                CUSTOM_PAGE_SCRIPT_DOCUMENT_TEMPLATE,
                get_fd_field_component_guide_text(),
                build_custom_block_intent_hint(user_description),
                f'页面名称：{form_name or "未命名"}',
                f'页面编码：{form_code or "—"}',
                '## 页面已配置组件（pg-widget 引用）',
                page_widgets_context,
                '## 页面说明',
                '自定义页面无表单字段列表；fd-field 绑定 $page 状态；chart 用 pg-widget 引用。',
            ]
            return self._finalize_chat_messages(
                system_parts, user_description, conversation_history,
                current_script, use_function_calling,
            )

        system_parts = [
            assistant_role
            + '禁止 Vue 语法，但**必须**使用 fd-field 声明式组件嵌入表单控件（fd-field 不是 Vue）。',
            INTENT_CLASSIFICATION_GUIDE,
            CHANNEL_SEPARATION_GUIDE,
            PATCH_EDIT_GUIDE,
            RENDER_VISIBILITY_GUIDE,
            FD_FIELD_PRIORITY_GUIDE,
            FD_ICON_GUIDE,
            THEME_GUIDE,
            VUE_NOT_SUPPORTED_GUIDE,
            CUSTOM_BLOCK_SCRIPT_GUIDE,
            CUSTOM_BLOCK_SCRIPT_DOCUMENT_TEMPLATE,
            get_fd_field_component_guide_text(),
            build_custom_block_intent_hint(user_description),
        ]
        system_parts.extend([
            f'表单名称：{form_name or "未命名"}',
            f'表单编码：{form_code or "—"}',
            f'区块标签：{block_label or "自定义区块"}',
            '## 数据源主从表（完整字段，优先参考）',
            table_configs_context,
            '## 画布已配置字段（补充参考）',
            fields_context,
        ])
        return self._finalize_chat_messages(
            system_parts, user_description, conversation_history,
            current_script, use_function_calling,
        )

    def _finalize_chat_messages(
        self,
        system_parts: List[str],
        user_description: str,
        conversation_history: List[Dict[str, str]],
        current_script: str,
        use_function_calling: bool,
    ) -> List[Dict[str, str]]:
        if not use_function_calling:
            system_parts.append(JSON_OUTPUT_INSTRUCTION)

        messages: List[Dict[str, str]] = [
            {'role': 'system', 'content': '\n'.join(system_parts)},
        ]

        for item in sanitize_script_ai_conversation_history(conversation_history):
            role = item.get('role')
            content = str(item.get('content', '') or '').strip()
            if role in ('user', 'assistant') and content:
                messages.append({'role': role, 'content': content})

        messages.append({
            'role': 'user',
            'content': build_current_file_user_message(
                user_description,
                current_script,
                file_label='current_script',
                empty_hint='请 edit_mode=write，从零生成完整脚本文档。',
            ),
        })
        return messages

    def _parse_llm_response(self, text: str) -> Optional[Dict[str, Any]]:
        if not text or not str(text).strip():
            return None

        raw = str(text).strip()
        candidates = [raw]

        fence = re.search(
            r'```(?:json|javascript|js|html)?\s*([\s\S]*?)```',
            raw,
            re.IGNORECASE,
        )
        if fence:
            candidates.insert(0, fence.group(1).strip())

        brace = re.search(r'\{[\s\S]*\}', raw)
        if brace:
            candidates.append(brace.group(0).strip())

        for candidate in candidates:
            try:
                data = json.loads(candidate)
                if isinstance(data, dict) and (
                    'thought' in data
                    or 'intent' in data
                    or data.get('script_document') is not None
                ):
                    if isinstance(data.get('script_document'), str):
                        data['script_document'] = strip_markdown_code_fences(
                            data['script_document'],
                        )
                    return data
            except json.JSONDecodeError:
                continue

        if '<template>' in raw.lower() or re.search(
            r'<script\s+(?:mounted|updated|unmounted)',
            raw,
            re.IGNORECASE,
        ):
            return {
                'intent': 'code',
                'thought': '',
                'script_document': strip_markdown_code_fences(raw),
            }

        if raw and not raw.startswith('{'):
            return {'intent': 'chat', 'thought': raw, 'script_document': ''}

        return None

    def _extract_template_body(self, doc: str) -> str:
        match = re.search(r'<template>\s*([\s\S]*?)</template>', doc, re.IGNORECASE)
        return match.group(1).strip() if match else ''

    def _has_lifecycle_script_block(self, doc: str) -> bool:
        return bool(
            re.search(
                r'<script\s+(?:slot\s*=\s*["\']?(?:mounted|updated|unmounted)["\']?|'
                r'lifecycle\s*=\s*["\']?(?:mounted|updated|unmounted)["\']?|'
                r'(?:mounted|updated|unmounted))\s*>',
                doc,
                re.IGNORECASE,
            ),
        )

    def _is_valid_script_document(self, doc: str) -> bool:
        if not doc or not doc.strip():
            return False
        template_body = self._extract_template_body(doc)
        if template_body:
            return True
        if self._has_lifecycle_script_block(doc) or '<template>' in doc.lower():
            return False
        return False
