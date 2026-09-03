<script setup lang="ts">
import type { ContractElement } from '../store/contractDesignStore';

import { computed, onMounted, onUnmounted, ref } from 'vue';

import { Calendar, Circle, Pencil } from '@vben/icons';

import { ElDivider, ElIcon, ElTable, ElTableColumn } from 'element-plus';

const props = defineProps<{
  editable?: boolean;
  element: ContractElement;
  isDesign?: boolean;
  variables?: Record<string, any>;
}>();

const emit = defineEmits<{
  (e: 'variableClick', code: string): void;
}>();

// 富文本容器引用
const richTextRef = ref<HTMLElement | null>(null);

// 获取变量值
const getVariableValue = (code: string) => {
  if (props.variables && props.variables[code]) {
    return props.variables[code];
  }
  return props.element.props.placeholder || `{{${code}}}`;
};

// 检查变量是否已填写
const isVariableFilled = (code: string) => {
  return (
    props.variables &&
    props.variables[code] !== undefined &&
    props.variables[code] !== ''
  );
};

// 处理富文本中的变量替换
const processRichTextContent = computed(() => {
  let content = props.element.props.content || '';

  // 替换 【变量名称|变量code】 格式的变量（新格式）
  content = content.replaceAll(
    /【([^|【】]+)\|([^【】]+)】/g,
    (_match: string, name: string, code: string) => {
      const trimmedCode = code.trim();
      const value = props.variables?.[trimmedCode];
      const displayValue =
        value !== undefined && value !== '' ? value : name.trim();
      const filledClass =
        value !== undefined && value !== '' ? 'filled' : 'empty';

      if (props.editable) {
        return `<span class="rich-text-variable ${filledClass}" data-var-code="${trimmedCode}">${displayValue}</span>`;
      } else if (value !== undefined && value !== '') {
        return `<span class="variable-replaced">${value}</span>`;
      }
      // 设计模式下显示带下划线的变量名称
      return `<span class="contract-variable-tag" data-variable="${trimmedCode}">${name.trim()}</span>`;
    },
  );

  // 替换 {{variableCode}} 格式的变量（旧格式，兼容）
  content = content.replaceAll(
    /\{\{([^}]+)\}\}/g,
    (match: string, code: string) => {
      const trimmedCode = code.trim();
      const value = props.variables?.[trimmedCode];
      const displayValue =
        value !== undefined && value !== '' ? value : `点击填写`;
      const filledClass =
        value !== undefined && value !== '' ? 'filled' : 'empty';

      if (props.editable) {
        return `<span class="rich-text-variable ${filledClass}" data-var-code="${trimmedCode}">${displayValue}</span>`;
      } else if (value !== undefined && value !== '') {
        return `<span class="variable-replaced">${value}</span>`;
      }
      return match;
    },
  );

  // 替换 contract-variable-tag 标签中的变量（HTML格式，兼容）
  content = content.replaceAll(
    /<span[^>]*class="contract-variable-tag"[^>]*data-variable="([^"]+)"[^>]*>[^<]*<\/span>/g,
    (match: string, code: string) => {
      const trimmedCode = code.trim();
      const value = props.variables?.[trimmedCode];
      const displayValue =
        value !== undefined && value !== '' ? value : `点击填写`;
      const filledClass =
        value !== undefined && value !== '' ? 'filled' : 'empty';

      if (props.editable) {
        return `<span class="rich-text-variable ${filledClass}" data-var-code="${trimmedCode}">${displayValue}</span>`;
      } else if (value !== undefined && value !== '') {
        return `<span class="variable-replaced">${value}</span>`;
      }
      return match;
    },
  );

  return content;
});

// 处理富文本中变量的点击事件
const handleRichTextClick = (e: MouseEvent) => {
  if (!props.editable) return;

  const target = e.target as HTMLElement;
  if (target.classList.contains('rich-text-variable')) {
    const varCode = target.dataset.varCode;
    if (varCode) {
      emit('variableClick', varCode);
    }
  }
};

// 挂载和卸载事件监听
onMounted(() => {
  if (richTextRef.value) {
    richTextRef.value.addEventListener('click', handleRichTextClick);
  }
});

onUnmounted(() => {
  if (richTextRef.value) {
    richTextRef.value.removeEventListener('click', handleRichTextClick);
  }
});

// 计算样式
const titleStyle = computed(() => {
  const { fontSize, fontWeight, align } = props.element.props;
  return {
    fontSize: `${fontSize}px`,
    fontWeight,
    textAlign: align,
  };
});

const paragraphStyle = computed(() => {
  const { fontSize, lineHeight, align, indent } = props.element.props;
  return {
    fontSize: `${fontSize}px`,
    lineHeight,
    textAlign: align,
    textIndent: indent ? `${indent}em` : undefined,
  };
});

const variableStyle = computed(() => {
  const { underline, minWidth } = props.element.props;
  return {
    minWidth: `${minWidth}px`,
    borderBottom: underline ? '1px solid var(--el-text-color-primary)' : 'none',
    display: 'inline-block',
    textAlign: 'center' as const,
  };
});

const signatureStyle = computed(() => {
  const { width, height, showBorder } = props.element.props;
  return {
    width: `${width}px`,
    height: `${height}px`,
    border: showBorder ? '1px dashed var(--el-border-color)' : 'none',
  };
});

// 签署区容器对齐样式
const signatureContainerStyle = computed(() => {
  const align = props.element.props.align || 'right';
  return {
    display: 'flex',
    justifyContent:
      align === 'center'
        ? 'center'
        : align === 'right'
          ? 'flex-end'
          : 'flex-start',
  };
});

const imageStyle = computed(() => {
  const { width, height, align } = props.element.props;
  return {
    width: typeof width === 'number' ? `${width}px` : width,
    height: height === 'auto' ? 'auto' : `${height}px`,
    display: 'block',
    margin:
      align === 'center' ? '0 auto' : (align === 'right' ? '0 0 0 auto' : '0'),
  };
});
</script>

<template>
  <div class="element-renderer">
    <!-- 标题 -->
    <template v-if="element.type === 'title'">
      <h1
        v-if="element.props.level === 1"
        :style="titleStyle"
        class="contract-title"
      >
        {{ element.props.content }}
      </h1>
      <h2
        v-else-if="element.props.level === 2"
        :style="titleStyle"
        class="contract-title"
      >
        {{ element.props.content }}
      </h2>
      <h3 v-else :style="titleStyle" class="contract-title">
        {{ element.props.content }}
      </h3>
    </template>

    <!-- 段落 -->
    <template v-else-if="element.type === 'paragraph'">
      <p :style="paragraphStyle" class="contract-paragraph">
        {{ element.props.content }}
      </p>
    </template>

    <!-- 富文本 -->
    <template v-else-if="element.type === 'rich-text'">
      <div
        ref="richTextRef"
        class="contract-rich-text"
        :class="{ 'rich-text-editable': editable }"
        :style="{
          minHeight: `${element.props.minHeight}px`,
          padding: element.props.padding
            ? `${element.props.padding}px`
            : undefined,
          border: element.props.showBorder
            ? `1px solid ${element.props.borderColor || 'var(--el-border-color)'}`
            : undefined,
          borderRadius: element.props.showBorder ? '4px' : undefined,
          backgroundColor: element.props.backgroundColor || undefined,
        }"
        v-html="processRichTextContent"
      ></div>
    </template>

    <!-- 变量占位符 -->
    <template v-else-if="element.type === 'variable'">
      <span
        :style="variableStyle"
        class="contract-variable"
        :class="{
          'variable-filled': isVariableFilled(element.props.variableCode),
          'variable-empty': !isVariableFilled(element.props.variableCode),
        }"
      >
        {{ getVariableValue(element.props.variableCode) }}
      </span>
    </template>

    <!-- 表格 -->
    <template v-else-if="element.type === 'table'">
      <ElTable
        :data="element.tableData || []"
        :border="element.props.bordered"
        size="small"
        class="contract-table"
        :header-cell-style="{ backgroundColor: element.props.headerBgColor }"
      >
        <ElTableColumn
          v-for="col in element.tableColumns"
          :key="col.key"
          :prop="col.key"
          :label="col.title"
          :width="col.width"
          :align="col.align"
        />
      </ElTable>
    </template>

    <!-- 签名区 -->
    <template v-else-if="element.type === 'signature-zone'">
      <div class="signature-zone-container" :style="signatureContainerStyle">
        <div class="signature-zone-wrapper">
          <!-- 标签始终显示在签名区上方 -->
          <div
            v-if="element.props.showLabel !== false"
            class="signature-label mb-1 text-sm text-[var(--el-text-color-regular)]"
          >
            {{
              element.signature?.partyLabel || element.props.label || '签名'
            }}：
          </div>
          <div class="signature-zone" :style="signatureStyle">
            <div class="signature-content">
              <ElIcon
                :size="24"
                class="mb-2 text-[var(--el-text-color-placeholder)]"
              >
                <Pencil />
              </ElIcon>
              <div class="text-xs text-[var(--el-text-color-placeholder)]">
                点击签名
              </div>
            </div>
          </div>
          <div
            v-if="element.signature?.showDate"
            class="signature-date mt-2 text-xs text-[var(--el-text-color-secondary)]"
          >
            日期：____________
          </div>
        </div>
      </div>
    </template>

    <!-- 盖章区 -->
    <template v-else-if="element.type === 'seal-zone'">
      <div class="seal-zone-container" :style="signatureContainerStyle">
        <div class="seal-zone-wrapper">
          <!-- 标签始终显示在盖章区上方 -->
          <div
            v-if="element.props.showLabel !== false"
            class="seal-label mb-1 text-sm text-[var(--el-text-color-regular)]"
          >
            {{
              element.signature?.partyLabel || element.props.label || '盖章处'
            }}：
          </div>
          <div class="seal-zone" :style="signatureStyle">
            <div class="seal-content">
              <ElIcon
                :size="32"
                class="mb-2 text-[var(--el-text-color-placeholder)]"
              >
                <Circle />
              </ElIcon>
              <div class="text-xs text-[var(--el-text-color-placeholder)]">
                点击盖章
              </div>
            </div>
          </div>
        </div>
      </div>
    </template>

    <!-- 日期区 -->
    <template v-else-if="element.type === 'date-zone'">
      <div class="date-zone-container" :style="signatureContainerStyle">
        <div class="date-zone inline-flex items-center">
          <ElIcon :size="16" class="mr-1 text-[var(--el-text-color-secondary)]">
            <Calendar />
          </ElIcon>
          <span class="text-sm">{{ element.props.label }}：</span>
          <span
            :class="{
              'border-b border-[var(--el-text-color-primary)]':
                element.props.showUnderline,
            }"
            class="inline-block min-w-[120px] text-center"
          >
            {{ element.props.format }}
          </span>
        </div>
      </div>
    </template>

    <!-- 分割线 -->
    <template v-else-if="element.type === 'divider'">
      <ElDivider
        :border-style="element.props.style"
        :style="{
          margin: `${element.props.margin}px 0`,
          borderColor: element.props.color,
        }"
      />
    </template>

    <!-- 分页符 -->
    <template v-else-if="element.type === 'page-break'">
      <div class="page-break">
        <div class="page-break-line"></div>
        <span class="page-break-text">分页符</span>
        <div class="page-break-line"></div>
      </div>
    </template>

    <!-- 图片 -->
    <template v-else-if="element.type === 'image'">
      <img
        v-if="element.props.src"
        :src="element.props.src"
        :style="imageStyle"
        class="contract-image"
        alt="合同图片"
      />
      <div
        v-else
        :style="{ ...imageStyle, height: '100px' }"
        class="image-placeholder flex items-center justify-center rounded border border-dashed border-[var(--el-border-color)] bg-[var(--el-fill-color-light)]"
      >
        <span class="text-xs text-[var(--el-text-color-placeholder)]"
          >图片占位</span
        >
      </div>
    </template>
  </div>
</template>

<style scoped>
.contract-title {
  padding: 8px 0;
  margin: 0;
}

.contract-paragraph {
  padding: 4px 0;
  margin: 0;
}

.contract-rich-text {
  padding: 4px 0;
}

/* 富文本内容样式 */
.contract-rich-text :deep(h1) {
  margin: 0.67em 0;
  font-size: 2em;
  font-weight: bold;
}

.contract-rich-text :deep(h2) {
  margin: 0.83em 0;
  font-size: 1.5em;
  font-weight: bold;
}

.contract-rich-text :deep(h3) {
  margin: 1em 0;
  font-size: 1.17em;
  font-weight: bold;
}

.contract-rich-text :deep(p) {
  margin: 1em 0;
}

/* 空段落保持高度，确保空行正常显示 */
.contract-rich-text :deep(p:empty),
.contract-rich-text :deep(p:has(br:only-child)) {
  min-height: 1em;
}

.contract-rich-text :deep(p:empty::before) {
  content: '\00a0'; /* 不间断空格 */
}

.contract-rich-text :deep(strong),
.contract-rich-text :deep(b) {
  font-weight: bold;
}

.contract-rich-text :deep(em),
.contract-rich-text :deep(i) {
  font-style: italic;
}

.contract-rich-text :deep(u) {
  text-decoration: underline;
}

.contract-rich-text :deep(s),
.contract-rich-text :deep(strike) {
  text-decoration: line-through;
}

.contract-rich-text :deep(ul) {
  padding-left: 2em;
  margin: 1em 0;
  list-style-type: disc;
}

.contract-rich-text :deep(ol) {
  padding-left: 2em;
  margin: 1em 0;
  list-style-type: decimal;
}

.contract-rich-text :deep(li) {
  margin: 0.5em 0;
}

.contract-rich-text :deep(blockquote) {
  padding-left: 1em;
  margin: 1em 0;
  color: var(--el-text-color-secondary);
  border-left: 3px solid var(--el-border-color);
}

.contract-rich-text :deep(a) {
  color: var(--el-color-primary);
  text-decoration: underline;
}

.contract-rich-text :deep(code) {
  padding: 0.2em 0.4em;
  font-family: monospace;
  background-color: var(--el-fill-color-light);
  border-radius: 3px;
}

.contract-rich-text :deep(pre) {
  padding: 1em;
  overflow-x: auto;
  background-color: var(--el-fill-color-light);
  border-radius: 4px;
}

.contract-rich-text :deep(table) {
  width: 100%;
  margin: 1em 0;
  border-collapse: collapse;
}

.contract-rich-text :deep(th),
.contract-rich-text :deep(td) {
  padding: 8px 12px;
  text-align: left;
  border: 1px solid var(--el-border-color);
}

.contract-rich-text :deep(th) {
  font-weight: bold;
  background-color: var(--el-fill-color-light);
}

.contract-rich-text :deep(img) {
  max-width: 100%;
  height: auto;
}

/* 图片对齐 - 通过 data-alignment 属性 */
.contract-rich-text :deep(img[data-alignment='center']) {
  display: block !important;
  margin-right: auto !important;
  margin-left: auto !important;
}

.contract-rich-text :deep(img[data-alignment='left']) {
  display: block !important;
  margin-right: auto !important;
  margin-left: 0 !important;
}

.contract-rich-text :deep(img[data-alignment='right']) {
  display: block !important;
  margin-right: 0 !important;
  margin-left: auto !important;
}

/* 没有 data-alignment 的图片默认居中 */
.contract-rich-text :deep(img:not([data-alignment])) {
  display: block;
  margin-right: auto;
  margin-left: auto;
}

.contract-rich-text :deep(hr) {
  margin: 1em 0;
  border: none;
  border-top: 1px solid var(--el-border-color);
}

.contract-rich-text :deep(mark) {
  padding: 0 0.2em;
  background-color: #ff0;
}

/* 文本对齐 */
.contract-rich-text :deep([style*='text-align: center']),
.contract-rich-text :deep([style*='text-align:center']) {
  text-align: center;
}

.contract-rich-text :deep([style*='text-align: right']),
.contract-rich-text :deep([style*='text-align:right']) {
  text-align: right;
}

.contract-rich-text :deep([style*='text-align: justify']),
.contract-rich-text :deep([style*='text-align:justify']) {
  text-align: justify;
}

.contract-variable {
  padding: 0 4px;
}

.contract-variable.variable-filled {
  font-weight: 500;
  color: var(--el-text-color-primary);
}

.contract-variable.variable-empty {
  color: var(--el-text-color-placeholder);
}

.contract-table {
  width: 100%;
}

.signature-zone,
.seal-zone {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  border-radius: 4px;
}

.signature-content,
.seal-content {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
}

.page-break {
  display: flex;
  align-items: center;
  padding: 16px 0;
}

.page-break-line {
  flex: 1;
  height: 1px;
  background: repeating-linear-gradient(
    90deg,
    var(--el-border-color) 0,
    var(--el-border-color) 4px,
    transparent 4px,
    transparent 8px
  );
}

.page-break-text {
  padding: 0 12px;
  font-size: 12px;
  color: var(--el-text-color-placeholder);
}

.contract-image {
  max-width: 100%;
}

/* 富文本中的变量标签样式 - 添加下划线 */
.contract-rich-text :deep(.contract-variable-tag) {
  display: inline-block;
  padding: 0 6px;
  padding-bottom: 2px;
  margin: 0 2px;
  font-family: monospace;
  font-size: inherit;
  color: var(--el-color-primary);
  background: var(--el-color-primary-light-9);
  border-bottom: 2px solid var(--el-color-primary);
  border-radius: 0;
}

/* 变量替换后的样式 - 添加下划线 */
.contract-rich-text :deep(.variable-replaced) {
  padding-bottom: 1px;
  font-weight: inherit;
  color: inherit;
  border-bottom: 1px solid currentcolor;
}

/* 富文本中可编辑变量样式 - 添加下划线 */
.contract-rich-text :deep(.rich-text-variable) {
  display: inline-block;
  padding: 2px 8px;
  padding-bottom: 3px;
  margin: 0 2px;
  cursor: pointer;
  border-bottom: 2px solid var(--el-color-primary);
  border-radius: 3px 3px 0 0;
  transition: all 0.2s;
}

.contract-rich-text :deep(.rich-text-variable.filled) {
  color: var(--el-text-color-primary);
  background: var(--el-color-success-light-9);
  border-bottom: 2px solid var(--el-color-success);
}

.contract-rich-text :deep(.rich-text-variable.filled:hover) {
  background: var(--el-color-success-light-8);
}

.contract-rich-text :deep(.rich-text-variable.empty) {
  color: var(--el-color-primary);
  background: var(--el-color-primary-light-9);
  border-bottom: 2px dashed var(--el-color-primary);
}

.contract-rich-text :deep(.rich-text-variable.empty:hover) {
  background: var(--el-color-primary-light-8);
}
</style>
