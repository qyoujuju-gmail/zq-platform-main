<script setup lang="ts">
import { ref } from 'vue';

import { ElButton, ElCard } from 'element-plus';

import { NotionEditor } from '#/components/zq-form/notion-editor';

const content = ref(`# Notion-like 编辑器示例

这是一个基于 Tiptap 的 Notion 风格编辑器。

## 主要功能

### 1. Slash 命令
输入 \`/\` 可以打开命令菜单，支持：
- 标题 1/2/3
- 无序列表
- 有序列表
- 引用
- 代码块
- 分割线

### 2. 浮动工具栏
选中文本时会显示浮动工具栏，支持：
- **加粗** (Ctrl+B)
- *斜体* (Ctrl+I)
- <u>下划线</u> (Ctrl+U)
- ~~删除线~~
- \`代码\`
- 高亮
- 链接
- 对齐方式

### 3. 快捷键
- \`Ctrl+B\` - 加粗
- \`Ctrl+I\` - 斜体
- \`Ctrl+U\` - 下划线
- \`Ctrl+K\` - 插入链接

## 示例内容

> 这是一个引用块
> 可以包含多行内容

\`\`\`javascript
// 这是代码块
function hello() {
  console.log('Hello, Notion!');
}
\`\`\`

---

**试试以下操作：**
1. 输入 \`/\` 打开命令菜单
2. 选中文本查看浮动工具栏
3. 使用快捷键格式化文本
`);

const markdownOutput = ref('');

function handleChange(value: string) {
  markdownOutput.value = value;
}

function clearContent() {
  content.value = '';
}

function resetContent() {
  content.value = `# 新的开始

开始你的创作...`;
}
</script>

<template>
  <div class="p-6">
    <div class="mb-6">
      <h1 class="mb-2 text-2xl font-bold">Notion-like 编辑器 Demo</h1>
      <p class="text-[var(--el-text-color-secondary)]">
        基于 Tiptap 的 Notion 风格编辑器，支持 Slash 命令、浮动工具栏、Markdown
        等功能
      </p>
    </div>

    <div class="grid grid-cols-1 gap-6 lg:grid-cols-2">
      <!-- 编辑器 -->
      <ElCard>
        <template #header>
          <div class="flex items-center justify-between">
            <span class="font-semibold">编辑器</span>
            <div class="flex gap-2">
              <ElButton size="small" @click="resetContent">重置</ElButton>
              <ElButton size="small" type="danger" @click="clearContent">
                清空
              </ElButton>
            </div>
          </div>
        </template>

        <NotionEditor
          v-model="content"
          :min-height="500"
          :max-height="700"
          placeholder="输入 / 打开命令菜单..."
          @change="handleChange"
        />
      </ElCard>

      <!-- Markdown 输出 -->
      <ElCard>
        <template #header>
          <span class="font-semibold">Markdown 输出</span>
        </template>

        <div class="markdown-output">
          <pre class="text-sm">{{ markdownOutput || content }}</pre>
        </div>
      </ElCard>
    </div>

    <!-- 功能说明 -->
    <ElCard class="mt-6">
      <template #header>
        <span class="font-semibold">功能说明</span>
      </template>

      <div class="grid grid-cols-1 gap-6 md:grid-cols-3">
        <div>
          <h3 class="mb-2 font-semibold text-[var(--el-color-primary)]">
            Slash 命令
          </h3>
          <ul class="space-y-1 text-sm text-[var(--el-text-color-secondary)]">
            <li>• 输入 <code>/</code> 打开命令菜单</li>
            <li>• 使用上下箭头导航</li>
            <li>• 回车选择命令</li>
            <li>• Escape 关闭菜单</li>
          </ul>
        </div>

        <div>
          <h3 class="mb-2 font-semibold text-[var(--el-color-primary)]">
            浮动工具栏
          </h3>
          <ul class="space-y-1 text-sm text-[var(--el-text-color-secondary)]">
            <li>• 选中文本自动显示</li>
            <li>• 支持格式化操作</li>
            <li>• 支持高亮和链接</li>
            <li>• 支持文本对齐</li>
          </ul>
        </div>

        <div>
          <h3 class="mb-2 font-semibold text-[var(--el-color-primary)]">
            Markdown 支持
          </h3>
          <ul class="space-y-1 text-sm text-[var(--el-text-color-secondary)]">
            <li>• 原生 Markdown 输入输出</li>
            <li>• 实时转换为富文本</li>
            <li>• 保留所有格式</li>
            <li>• 支持代码块和表格</li>
          </ul>
        </div>
      </div>
    </ElCard>
  </div>
</template>

<style scoped>
.markdown-output {
  max-height: 700px;
  overflow-y: auto;
  background-color: var(--el-fill-color-light);
  border-radius: 0.5rem;
  padding: 1rem;
}

.markdown-output pre {
  margin: 0;
  white-space: pre-wrap;
  word-wrap: break-word;
  font-family: ui-monospace, monospace;
  line-height: 1.6;
}

code {
  background-color: var(--el-fill-color);
  padding: 0.125rem 0.375rem;
  border-radius: 0.25rem;
  font-family: ui-monospace, monospace;
  font-size: 0.875em;
}
</style>
