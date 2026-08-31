<script setup lang="ts">
import { ref } from 'vue';

import { ElButton, ElCard, ElSwitch } from 'element-plus';

import { RichTextEditor } from '#/components/zq-form/rich-text-editor';

const content = ref(`<h1>富文本编辑器示例</h1>
<p>这是一个功能完整的富文本编辑器，支持多种格式和媒体。</p>

<h2>文本格式</h2>
<p>支持 <strong>加粗</strong>、<em>斜体</em>、<u>下划线</u>、<s>删除线</s>、<code>代码</code> 等格式。</p>

<h2>列表</h2>
<ul>
  <li>无序列表项 1</li>
  <li>无序列表项 2</li>
  <li>无序列表项 3</li>
</ul>

<ol>
  <li>有序列表项 1</li>
  <li>有序列表项 2</li>
  <li>有序列表项 3</li>
</ol>

<h2>引用</h2>
<blockquote>
  <p>这是一个引用块，可以用来引用他人的话或重要内容。</p>
</blockquote>

<h2>代码块</h2>
<pre><code>// JavaScript 代码示例
function hello() {
  console.log('Hello, World!');
}</code></pre>

<h2>表格</h2>
<table>
  <thead>
    <tr>
      <th>列1</th>
      <th>列2</th>
      <th>列3</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td>数据1</td>
      <td>数据2</td>
      <td>数据3</td>
    </tr>
    <tr>
      <td>数据4</td>
      <td>数据5</td>
      <td>数据6</td>
    </tr>
  </tbody>
</table>

<p>试试使用工具栏的各种功能来编辑这些内容！</p>
`);

const htmlOutput = ref('');
const disabled = ref(false);
const readonly = ref(false);

function handleChange(value: string) {
  htmlOutput.value = value;
}

function clearContent() {
  content.value = '';
}

function resetContent() {
  content.value = '<h1>新的开始</h1><p>开始你的创作...</p>';
}
</script>

<template>
  <div class="p-6">
    <div class="mb-6">
      <h1 class="mb-2 text-2xl font-bold">富文本编辑器 Demo</h1>
      <p class="text-[var(--el-text-color-secondary)]">
        功能完整的富文本编辑器，支持文本格式、列表、表格、图片、视频等
      </p>
    </div>

    <!-- 控制选项 -->
    <ElCard class="mb-6">
      <template #header>
        <span class="font-semibold">编辑器选项</span>
      </template>

      <div class="flex items-center gap-6">
        <div class="flex items-center gap-2">
          <span class="text-sm">禁用：</span>
          <ElSwitch v-model="disabled" />
        </div>
        <div class="flex items-center gap-2">
          <span class="text-sm">只读：</span>
          <ElSwitch v-model="readonly" />
        </div>
        <div class="flex-1"></div>
        <ElButton size="small" @click="resetContent">重置</ElButton>
        <ElButton size="small" type="danger" @click="clearContent">
          清空
        </ElButton>
      </div>
    </ElCard>

    <div class="grid grid-cols-1 gap-6 lg:grid-cols-2">
      <!-- 编辑器 -->
      <ElCard>
        <template #header>
          <span class="font-semibold">编辑器</span>
        </template>

        <RichTextEditor
          v-model="content"
          :min-height="500"
          :max-height="700"
          :disabled="disabled"
          :readonly="readonly"
          placeholder="请输入内容..."
          @change="handleChange"
        />
      </ElCard>

      <!-- HTML 输出 -->
      <ElCard>
        <template #header>
          <span class="font-semibold">HTML 输出</span>
        </template>

        <div class="html-output">
          <pre class="text-sm">{{ htmlOutput || content }}</pre>
        </div>
      </ElCard>
    </div>

    <!-- 功能说明 -->
    <ElCard class="mt-6">
      <template #header>
        <span class="font-semibold">功能列表</span>
      </template>

      <div class="grid grid-cols-1 gap-6 md:grid-cols-4">
        <div>
          <h3 class="mb-2 font-semibold text-[var(--el-color-primary)]">
            文本格式
          </h3>
          <ul class="space-y-1 text-sm text-[var(--el-text-color-secondary)]">
            <li>• 加粗、斜体、下划线</li>
            <li>• 删除线、代码</li>
            <li>• 上标、下标</li>
            <li>• 文字颜色</li>
            <li>• 背景高亮</li>
          </ul>
        </div>

        <div>
          <h3 class="mb-2 font-semibold text-[var(--el-color-primary)]">
            段落格式
          </h3>
          <ul class="space-y-1 text-sm text-[var(--el-text-color-secondary)]">
            <li>• 标题 (H1-H3)</li>
            <li>• 无序列表</li>
            <li>• 有序列表</li>
            <li>• 引用块</li>
            <li>• 代码块</li>
          </ul>
        </div>

        <div>
          <h3 class="mb-2 font-semibold text-[var(--el-color-primary)]">
            插入内容
          </h3>
          <ul class="space-y-1 text-sm text-[var(--el-text-color-secondary)]">
            <li>• 图片上传</li>
            <li>• 视频上传</li>
            <li>• 附件上传</li>
            <li>• 链接插入</li>
            <li>• 表格插入</li>
          </ul>
        </div>

        <div>
          <h3 class="mb-2 font-semibold text-[var(--el-color-primary)]">
            其他功能
          </h3>
          <ul class="space-y-1 text-sm text-[var(--el-text-color-secondary)]">
            <li>• 撤销/重做</li>
            <li>• 清除格式</li>
            <li>• 文本对齐</li>
            <li>• 字数统计</li>
            <li>• 全屏编辑</li>
          </ul>
        </div>
      </div>
    </ElCard>
  </div>
</template>

<style scoped>
.html-output {
  max-height: 700px;
  overflow-y: auto;
  background-color: var(--el-fill-color-light);
  border-radius: 0.5rem;
  padding: 1rem;
}

.html-output pre {
  margin: 0;
  white-space: pre-wrap;
  word-wrap: break-word;
  font-family: ui-monospace, monospace;
  line-height: 1.6;
}
</style>
