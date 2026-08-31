<script setup lang="ts">
import type { ContractElement } from '../store/contractDesignStore';

import { computed, nextTick, ref } from 'vue';

import { ArrowDown, ArrowUp, Copy, Plus, Trash2 } from '@vben/icons';

import {
  ElDropdown,
  ElDropdownItem,
  ElDropdownMenu,
  ElIcon,
  ElInput,
  ElTooltip,
} from 'element-plus';

import RichTextEditor from '#/components/zq-form/rich-text-editor/rich-text-editor.vue';

import {
  predefinedVariables,
  useContractDesignStore,
} from '../store/contractDesignStore';
import ElementRenderer from './ElementRenderer.vue';

const props = defineProps<{
  element: ContractElement;
  index: number;
  total: number;
}>();

const store = useContractDesignStore();

const isActive = computed(() => store.activeId === props.element.id);

// 编辑状态
const isEditing = ref(false);
const editingContent = ref('');
const inputRef = ref<InstanceType<typeof ElInput> | null>(null);

// 是否可编辑的元素类型
const isEditable = computed(() => {
  return ['paragraph', 'rich-text', 'title'].includes(props.element.type);
});

// 富文本编辑内容
const richTextContent = ref('');

// 富文本编辑器实例引用
const richTextEditorRef = ref<any>(null);

// 可用变量列表（预定义 + 模板自定义）
const availableVariables = computed(() => {
  const customVars = store.templateConfig.variables || [];
  return [...predefinedVariables, ...customVars];
});

const handleSelect = (e: MouseEvent) => {
  e.stopPropagation();
  store.setActive(props.element.id);
};

// 双击进入编辑模式
const handleDoubleClick = (e: MouseEvent) => {
  e.stopPropagation();
  if (!isEditable.value) return;

  isEditing.value = true;
  editingContent.value = props.element.props.content || '';

  // 富文本直接进入编辑模式
  if (props.element.type === 'rich-text') {
    richTextContent.value = props.element.props.content || '';
    return;
  }

  nextTick(() => {
    if (inputRef.value) {
      inputRef.value.focus();
    }
  });
};

// 保存富文本
const handleSaveRichText = () => {
  // 优先使用组件暴露的 getHTML 方法获取最新内容
  let content = richTextContent.value;

  if (richTextEditorRef.value) {
    // 尝试使用 getHTML 方法
    const html = richTextEditorRef.value.getHTML?.();
    if (html && html !== '<p></p>') {
      content = html;
    } else {
      // 备用：尝试从编辑器实例获取
      const editor = richTextEditorRef.value.getEditor?.();
      if (editor) {
        const editorHtml = editor.getHTML();
        if (editorHtml && editorHtml !== '<p></p>') {
          content = editorHtml;
        }
      }
    }
  }

  // 如果获取到的内容为空或只有空段落，使用原始内容
  if (!content || content === '<p></p>') {
    content = props.element.props.content || '';
  }

  store.updateElementProps(props.element.id, {
    content,
  });
  store.recordSnapshot();
  isEditing.value = false;
};

// 富文本内容变化
const handleRichTextChange = (content: string) => {
  richTextContent.value = content;
};

// 根据 code 获取变量名称
const getVariableName = (code: string) => {
  const variable = availableVariables.value.find((v) => v.code === code);
  return variable?.name || code;
};

// 插入变量到富文本
const handleInsertVariable = (variableCode: string) => {
  // 获取编辑器实例并插入
  const editor = richTextEditorRef.value?.getEditor?.();
  const variableName = getVariableName(variableCode);
  // 使用特殊格式：【变量名称|变量code】，便于后续解析
  const variableText = `【${variableName}|${variableCode}】`;

  if (editor) {
    // 直接插入文本格式的变量标记
    editor.chain().focus().insertContent(variableText).run();
  } else {
    // 备用方案：直接追加到内容末尾
    richTextContent.value += variableText;
  }
};

// 保存编辑
const handleSaveEdit = () => {
  if (editingContent.value !== props.element.props.content) {
    store.updateElementProps(props.element.id, {
      content: editingContent.value,
    });
    store.recordSnapshot();
  }
  isEditing.value = false;
};

// 取消编辑
const handleCancelEdit = () => {
  isEditing.value = false;
  editingContent.value = props.element.props.content || '';
};

// 处理键盘事件
const handleKeydown = (e: KeyboardEvent) => {
  if (e.key === 'Enter' && !e.shiftKey && props.element.type === 'title') {
    e.preventDefault();
    handleSaveEdit();
  } else if (e.key === 'Escape') {
    handleCancelEdit();
  }
};

const handleDelete = (e: MouseEvent) => {
  e.stopPropagation();
  store.deleteElement(props.element.id);
};

const handleCopy = (e: MouseEvent) => {
  e.stopPropagation();
  store.copyElement(props.element.id);
};

const handleMoveUp = (e: MouseEvent) => {
  e.stopPropagation();
  store.moveElement(props.element.id, 'up');
};

const handleMoveDown = (e: MouseEvent) => {
  e.stopPropagation();
  store.moveElement(props.element.id, 'down');
};

// 元素类型标签
const typeLabels: Record<string, string> = {
  title: '标题',
  paragraph: '段落',
  'rich-text': '富文本',
  variable: '变量',
  table: '表格',
  'signature-zone': '签名区',
  'seal-zone': '盖章区',
  'date-zone': '日期区',
  divider: '分割线',
  'page-break': '分页符',
  image: '图片',
};
</script>

<template>
  <div
    class="element-wrapper group relative"
    :class="{ 'is-active': isActive, 'is-editing': isEditing }"
    @click="handleSelect"
    @dblclick="handleDoubleClick"
  >
    <!-- 元素类型标签 -->
    <div
      v-if="isActive && !isEditing"
      class="element-type-label absolute -top-5 left-0 rounded-t bg-[var(--el-color-primary)] px-2 py-0.5 text-xs text-white"
    >
      {{ typeLabels[element.type] || element.type }}
      <span v-if="isEditable" class="ml-1 opacity-70">(双击编辑)</span>
    </div>

    <!-- 操作按钮 -->
    <div
      v-show="isActive && !isEditing"
      class="element-actions absolute -right-1 -top-1 z-10 flex gap-1 rounded bg-[var(--el-bg-color)] p-1 shadow"
    >
      <ElTooltip content="上移" placement="top" :show-after="500">
        <button
          class="action-btn"
          :disabled="index === 0"
          @click="handleMoveUp"
        >
          <ElIcon :size="14"><ArrowUp /></ElIcon>
        </button>
      </ElTooltip>
      <ElTooltip content="下移" placement="top" :show-after="500">
        <button
          class="action-btn"
          :disabled="index === total - 1"
          @click="handleMoveDown"
        >
          <ElIcon :size="14"><ArrowDown /></ElIcon>
        </button>
      </ElTooltip>
      <ElTooltip content="复制" placement="top" :show-after="500">
        <button class="action-btn" @click="handleCopy">
          <ElIcon :size="14"><Copy /></ElIcon>
        </button>
      </ElTooltip>
      <ElTooltip content="删除" placement="top" :show-after="500">
        <button class="action-btn action-btn-danger" @click="handleDelete">
          <ElIcon :size="14"><Trash2 /></ElIcon>
        </button>
      </ElTooltip>
    </div>

    <!-- 编辑模式 -->
    <div v-if="isEditing" class="editing-content" @click.stop>
      <!-- 标题编辑 -->
      <ElInput
        v-if="element.type === 'title'"
        ref="inputRef"
        v-model="editingContent"
        placeholder="请输入标题"
        :style="{
          fontSize: `${element.props.fontSize}px`,
          fontWeight: element.props.fontWeight,
          textAlign: element.props.align,
        }"
        @blur="handleSaveEdit"
        @keydown="handleKeydown"
      />
      <!-- 段落编辑 -->
      <ElInput
        v-else-if="element.type === 'paragraph'"
        ref="inputRef"
        v-model="editingContent"
        type="textarea"
        :rows="4"
        placeholder="请输入段落内容"
        :autosize="{ minRows: 2, maxRows: 10 }"
        @blur="handleSaveEdit"
        @keydown="handleKeydown"
      />
      <!-- 富文本编辑 -->
      <div v-else-if="element.type === 'rich-text'" class="rich-text-editing">
        <!-- 变量插入工具栏 -->
        <div class="variable-toolbar">
          <ElDropdown trigger="click" @command="handleInsertVariable">
            <button class="variable-insert-btn">
              <ElIcon :size="14"><Plus /></ElIcon>
              <span>插入变量</span>
            </button>
            <template #dropdown>
              <ElDropdownMenu>
                <div class="variable-dropdown-header">预定义变量</div>
                <ElDropdownItem
                  v-for="v in availableVariables.slice(0, 14)"
                  :key="v.code"
                  :command="v.code"
                >
                  <span class="variable-name">{{ v.name }}</span>
                  <span class="variable-code">{{ v.code }}</span>
                </ElDropdownItem>
                <template v-if="availableVariables.length > 14">
                  <div class="variable-dropdown-header">自定义变量</div>
                  <ElDropdownItem
                    v-for="v in availableVariables.slice(14)"
                    :key="v.code"
                    :command="v.code"
                  >
                    <span class="variable-name">{{ v.name }}</span>
                    <span class="variable-code">{{ v.code }}</span>
                  </ElDropdownItem>
                </template>
              </ElDropdownMenu>
            </template>
          </ElDropdown>
          <span class="variable-tip"
            >提示：插入的变量将在合同签署时自动替换为实际值</span
          >
        </div>
        <RichTextEditor
          ref="richTextEditorRef"
          v-model="richTextContent"
          :min-height="150"
          :max-height="400"
          placeholder="请输入内容..."
          @change="handleRichTextChange"
        />
        <div class="mt-2 flex justify-end gap-2">
          <button class="edit-btn" @click="handleCancelEdit">取消</button>
          <button class="edit-btn edit-btn-primary" @click="handleSaveRichText">
            保存
          </button>
        </div>
      </div>
      <!-- 标题/段落的保存按钮 -->
      <div
        v-if="element.type !== 'rich-text'"
        class="mt-2 flex justify-end gap-2"
      >
        <button class="edit-btn" @click="handleCancelEdit">取消</button>
        <button class="edit-btn edit-btn-primary" @click="handleSaveEdit">
          保存
        </button>
      </div>
    </div>

    <!-- 元素内容（非编辑模式） -->
    <div v-else class="element-content">
      <ElementRenderer :element="element" :is-design="true" />
    </div>

    <!-- 拖拽手柄 -->
    <div
      v-show="isActive && !isEditing"
      class="drag-handle absolute left-0 top-1/2 -translate-x-full -translate-y-1/2 cursor-move rounded-l bg-[var(--el-color-primary)] px-1 py-2 text-white opacity-80"
    >
      <div class="flex flex-col gap-0.5">
        <div class="h-0.5 w-2 rounded bg-white"></div>
        <div class="h-0.5 w-2 rounded bg-white"></div>
        <div class="h-0.5 w-2 rounded bg-white"></div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.element-wrapper {
  position: relative;
  padding: 8px;
  margin: 4px 0;
  cursor: pointer;
  border: 1px solid transparent;
  border-radius: 4px;
  transition: all 0.2s;
}

.element-wrapper:hover {
  background-color: var(--el-fill-color-lighter);
  border-color: var(--el-border-color);
}

.element-wrapper.is-active {
  background-color: var(--el-color-primary-light-9);
  border-color: var(--el-color-primary);
}

.action-btn {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 24px;
  height: 24px;
  color: var(--el-text-color-regular);
  cursor: pointer;
  background: var(--el-fill-color-light);
  border: none;
  border-radius: 4px;
  transition: all 0.2s;
}

.action-btn:hover:not(:disabled) {
  color: var(--el-color-primary);
  background: var(--el-color-primary-light-9);
}

.action-btn:disabled {
  cursor: not-allowed;
  opacity: 0.5;
}

.action-btn-danger:hover:not(:disabled) {
  color: var(--el-color-danger);
  background: var(--el-color-danger-light-9);
}

.element-content {
  min-height: 20px;
}

.element-wrapper.is-editing {
  background-color: var(--el-bg-color);
  border-color: var(--el-color-primary);
}

.editing-content {
  padding: 4px;
}

.edit-btn {
  padding: 4px 12px;
  font-size: 12px;
  color: var(--el-text-color-regular);
  cursor: pointer;
  background: var(--el-bg-color);
  border: 1px solid var(--el-border-color);
  border-radius: 4px;
  transition: all 0.2s;
}

.edit-btn:hover {
  color: var(--el-color-primary);
  border-color: var(--el-color-primary);
}

.edit-btn-primary {
  color: white;
  background: var(--el-color-primary);
  border-color: var(--el-color-primary);
}

.edit-btn-primary:hover {
  color: white;
  background: var(--el-color-primary-light-3);
  border-color: var(--el-color-primary-light-3);
}

.rich-text-editing {
  overflow: hidden;
  border: 1px solid var(--el-color-primary);
  border-radius: 4px;
}

.rich-text-editing :deep(.rich-text-editor) {
  border: none;
}

/* 变量插入工具栏 */
.variable-toolbar {
  display: flex;
  gap: 12px;
  align-items: center;
  padding: 8px 12px;
  background: var(--el-fill-color-light);
  border-bottom: 1px solid var(--el-border-color-light);
}

.variable-insert-btn {
  display: flex;
  gap: 4px;
  align-items: center;
  padding: 4px 10px;
  font-size: 12px;
  color: var(--el-color-primary);
  cursor: pointer;
  background: var(--el-color-primary-light-9);
  border: 1px solid var(--el-color-primary);
  border-radius: 4px;
  transition: all 0.2s;
}

.variable-insert-btn:hover {
  color: white;
  background: var(--el-color-primary);
}

.variable-tip {
  font-size: 12px;
  color: var(--el-text-color-secondary);
}

.variable-dropdown-header {
  padding: 6px 12px;
  font-size: 12px;
  font-weight: 500;
  color: var(--el-text-color-secondary);
  background: var(--el-fill-color-light);
}

.variable-name {
  margin-right: 8px;
}

.variable-code {
  font-family: monospace;
  font-size: 11px;
  color: var(--el-text-color-placeholder);
}

/* 变量标签样式 */
:deep(.contract-variable-tag) {
  display: inline-block;
  padding: 0 6px;
  margin: 0 2px;
  font-family: monospace;
  font-size: 12px;
  color: var(--el-color-primary);
  cursor: default;
  user-select: none;
  background: var(--el-color-primary-light-9);
  border: 1px solid var(--el-color-primary-light-5);
  border-radius: 3px;
}
</style>
