<script setup lang="ts">
import type { Extension } from '@codemirror/state';

import type {
  CodeEditorEmits,
  CodeEditorExpose,
  CodeEditorProps,
} from './types';

import {
  computed,
  onBeforeUnmount,
  onMounted,
  ref,
  shallowRef,
  useAttrs,
  watch,
} from 'vue';

import { usePreferences } from '@vben/preferences';

import { autocompletion } from '@codemirror/autocomplete';
import {
  defaultKeymap,
  history,
  historyKeymap,
  indentWithTab,
  redo as cmRedo,
  redoDepth,
  undo as cmUndo,
  undoDepth,
} from '@codemirror/commands';
import {
  bracketMatching,
  defaultHighlightStyle,
  foldGutter,
  indentOnInput,
  syntaxHighlighting,
} from '@codemirror/language';
import { Compartment, EditorState } from '@codemirror/state';
import { oneDark } from '@codemirror/theme-one-dark';
import {
  crosshairCursor,
  drawSelection,
  dropCursor,
  EditorView,
  highlightActiveLine,
  highlightActiveLineGutter,
  highlightSpecialChars,
  keymap,
  lineNumbers,
  placeholder as placeholderExt,
  rectangularSelection,
} from '@codemirror/view';

import { getLanguageExtension } from './languages';

defineOptions({
  name: 'CodeEditor',
  inheritAttrs: false,
});

const props = withDefaults(defineProps<CodeEditorProps>(), {
  modelValue: '',
  language: 'javascript',
  theme: 'auto',
  readonly: false,
  disabled: false,
  height: 'auto',
  minHeight: '100px',
  tabSize: 2,
  lineNumbers: true,
  lineWrapping: false,
  foldGutter: true,
  highlightActiveLine: true,
  bracketMatching: true,
  autocompletion: true,
  indentGuide: true,
});

const emit = defineEmits<CodeEditorEmits>();

const attrs = useAttrs();

const editorRef = ref<HTMLDivElement>();
const view = shallowRef<EditorView | null>(null);

// 主题跟随系统
const { isDark } = usePreferences();

// Compartments 用于动态更新配置
const languageCompartment = new Compartment();
const themeCompartment = new Compartment();
const readonlyCompartment = new Compartment();
const lineNumbersCompartment = new Compartment();
const lineWrappingCompartment = new Compartment();
const foldGutterCompartment = new Compartment();
const highlightActiveLineCompartment = new Compartment();
const bracketMatchingCompartment = new Compartment();
const autocompletionCompartment = new Compartment();
const placeholderCompartment = new Compartment();
const tabSizeCompartment = new Compartment();

// 计算当前主题
const currentTheme = computed(() => {
  if (props.theme === 'auto') {
    return isDark.value ? 'dark' : 'light';
  }
  return props.theme;
});

// 计算样式（合并外部传入的 width 等 style，排除非编辑器布局属性）
const editorStyle = computed(() => {
  const style: Record<string, string> = {};
  const externalStyle = attrs.style;

  if (externalStyle && typeof externalStyle === 'object' && !Array.isArray(externalStyle)) {
    Object.assign(style, externalStyle as Record<string, string>);
  }

  if (props.height !== 'auto') {
    style.height =
      typeof props.height === 'number' ? `${props.height}px` : props.height;
  }

  if (props.minHeight) {
    style.minHeight =
      typeof props.minHeight === 'number'
        ? `${props.minHeight}px`
        : props.minHeight;
  }

  if (props.maxHeight) {
    style.maxHeight =
      typeof props.maxHeight === 'number'
        ? `${props.maxHeight}px`
        : props.maxHeight;
  }

  return style;
});

// 获取主题扩展
function getThemeExtension(): Extension {
  return currentTheme.value === 'dark' ? oneDark : [];
}

// 创建基础扩展
function createBaseExtensions(): Extension[] {
  return [
    highlightSpecialChars(),
    history(),
    drawSelection(),
    dropCursor(),
    crosshairCursor(),
    rectangularSelection(),
    indentOnInput(),
    syntaxHighlighting(defaultHighlightStyle, { fallback: true }),
    keymap.of([...defaultKeymap, ...historyKeymap, indentWithTab]),
    EditorView.updateListener.of((update) => {
      if (update.docChanged) {
        const value = update.state.doc.toString();
        emit('update:modelValue', value);
        emit('change', value);
      }
      if (update.docChanged || update.transactions.length > 0) {
        emit('historyChange', {
          canUndo: undoDepth(update.state) > 0,
          canRedo: redoDepth(update.state) > 0,
        });
      }
      if (update.focusChanged) {
        if (update.view.hasFocus) {
          emit('focus');
        } else {
          emit('blur');
        }
      }
    }),
  ];
}

function emitHistoryState() {
  if (!view.value) {
    emit('historyChange', { canUndo: false, canRedo: false });
    return;
  }
  emit('historyChange', {
    canUndo: undoDepth(view.value.state) > 0,
    canRedo: redoDepth(view.value.state) > 0,
  });
}

// 初始化编辑器
async function initEditor() {
  if (!editorRef.value) return;

  const languageExt = await getLanguageExtension(props.language);

  const extensions: Extension[] = [
    ...createBaseExtensions(),
    languageCompartment.of(languageExt || []),
    themeCompartment.of(getThemeExtension()),
    readonlyCompartment.of(
      EditorState.readOnly.of(props.readonly || props.disabled),
    ),
    tabSizeCompartment.of(EditorState.tabSize.of(props.tabSize)),
    lineNumbersCompartment.of(
      props.lineNumbers ? [lineNumbers(), highlightActiveLineGutter()] : [],
    ),
    lineWrappingCompartment.of(
      props.lineWrapping ? EditorView.lineWrapping : [],
    ),
    foldGutterCompartment.of(props.foldGutter ? foldGutter() : []),
    highlightActiveLineCompartment.of(
      props.highlightActiveLine ? highlightActiveLine() : [],
    ),
    bracketMatchingCompartment.of(
      props.bracketMatching ? bracketMatching() : [],
    ),
    autocompletionCompartment.of(props.autocompletion ? autocompletion() : []),
    placeholderCompartment.of(
      props.placeholder ? placeholderExt(props.placeholder) : [],
    ),
  ];

  const state = EditorState.create({
    doc: props.modelValue ?? '',
    extensions,
  });

  view.value = new EditorView({
    state,
    parent: editorRef.value,
  });

  emit('ready', view.value);
  emitHistoryState();
}

// 更新编辑器内容
function updateContent(value: string) {
  if (!view.value) return;
  const next = value ?? '';
  const currentValue = view.value.state.doc.toString();
  if (currentValue !== next) {
    view.value.dispatch({
      changes: {
        from: 0,
        to: currentValue.length,
        insert: next,
      },
    });
    emitHistoryState();
  }
}

// 监听 modelValue 变化
watch(
  () => props.modelValue,
  (value) => {
    updateContent(value ?? '');
  },
);

// 监听语言变化
watch(
  () => props.language,
  async (language) => {
    if (!view.value) return;
    const languageExt = await getLanguageExtension(language);
    view.value.dispatch({
      effects: languageCompartment.reconfigure(languageExt || []),
    });
  },
);

// 监听主题变化
watch(currentTheme, () => {
  if (!view.value) return;
  view.value.dispatch({
    effects: themeCompartment.reconfigure(getThemeExtension()),
  });
});

// 监听只读状态变化
watch(
  () => [props.readonly, props.disabled],
  ([readonly, disabled]) => {
    if (!view.value) return;
    view.value.dispatch({
      effects: readonlyCompartment.reconfigure(
        EditorState.readOnly.of(Boolean(readonly || disabled)),
      ),
    });
  },
);

// 监听行号显示变化
watch(
  () => props.lineNumbers,
  (show) => {
    if (!view.value) return;
    view.value.dispatch({
      effects: lineNumbersCompartment.reconfigure(
        show ? [lineNumbers(), highlightActiveLineGutter()] : [],
      ),
    });
  },
);

// 监听自动换行变化
watch(
  () => props.lineWrapping,
  (wrap) => {
    if (!view.value) return;
    view.value.dispatch({
      effects: lineWrappingCompartment.reconfigure(
        wrap ? EditorView.lineWrapping : [],
      ),
    });
  },
);

// 监听代码折叠 gutter
watch(
  () => props.foldGutter,
  (show) => {
    if (!view.value) return;
    view.value.dispatch({
      effects: foldGutterCompartment.reconfigure(show ? foldGutter() : []),
    });
  },
);

// 监听 Tab 宽度
watch(
  () => props.tabSize,
  (size) => {
    if (!view.value) return;
    view.value.dispatch({
      effects: tabSizeCompartment.reconfigure(
        EditorState.tabSize.of(size ?? 2),
      ),
    });
  },
);

// 监听当前行高亮
watch(
  () => props.highlightActiveLine,
  (show) => {
    if (!view.value) return;
    view.value.dispatch({
      effects: highlightActiveLineCompartment.reconfigure(
        show ? highlightActiveLine() : [],
      ),
    });
  },
);

// 监听括号匹配
watch(
  () => props.bracketMatching,
  (show) => {
    if (!view.value) return;
    view.value.dispatch({
      effects: bracketMatchingCompartment.reconfigure(
        show ? bracketMatching() : [],
      ),
    });
  },
);

// 监听自动补全
watch(
  () => props.autocompletion,
  (enabled) => {
    if (!view.value) return;
    view.value.dispatch({
      effects: autocompletionCompartment.reconfigure(
        enabled ? autocompletion() : [],
      ),
    });
  },
);

// 监听占位符变化
watch(
  () => props.placeholder,
  (text) => {
    if (!view.value) return;
    view.value.dispatch({
      effects: placeholderCompartment.reconfigure(
        text ? placeholderExt(text) : [],
      ),
    });
  },
);

// 暴露方法
const expose: CodeEditorExpose = {
  getView: () => view.value,
  focus: () => view.value?.focus(),
  getValue: () => view.value?.state.doc.toString() || '',
  setValue: (value: string) => updateContent(value),
  undo: () => {
    if (!view.value) return false;
    const ok = cmUndo(view.value);
    emitHistoryState();
    return ok;
  },
  redo: () => {
    if (!view.value) return false;
    const ok = cmRedo(view.value);
    emitHistoryState();
    return ok;
  },
  canUndo: () => (view.value ? undoDepth(view.value.state) > 0 : false),
  canRedo: () => (view.value ? redoDepth(view.value.state) > 0 : false),
  format: () => {
    if (!view.value || props.language !== 'json') return;
    try {
      const content = view.value.state.doc.toString();
      const formatted = JSON.stringify(
        JSON.parse(content),
        null,
        props.tabSize,
      );
      updateContent(formatted);
    } catch {
      // JSON 解析失败，忽略
    }
  },
  refreshLayout: () => {
    view.value?.requestMeasure();
  },
};

defineExpose(expose);

onMounted(() => {
  void initEditor();
});

onBeforeUnmount(() => {
  view.value?.destroy();
  view.value = null;
});
</script>

<template>
  <div
    ref="editorRef"
    class="code-editor"
    :class="{
      'code-editor--disabled': disabled,
      'code-editor--readonly': readonly,
      'code-editor--dark': currentTheme === 'dark',
    }"
    :style="editorStyle"
  ></div>
</template>

<style scoped>
.code-editor {
  width: 100%;
  overflow: auto;
  background-color: var(--el-bg-color);
  border: 1px solid var(--el-border-color);
  border-radius: var(--el-border-radius-base);
}

.code-editor :deep(.cm-editor) {
  width: 100%;
  height: 100%;
  outline: none;
}

.code-editor :deep(.cm-content) {
  width: 99%;
}

.code-editor :deep(.cm-scroller) {
  font-family: 'Fira Code', Monaco, Menlo, 'Ubuntu Mono', Consolas, monospace;
  font-size: 14px;
  line-height: 1.5;
}

.code-editor :deep(.cm-focused) {
  outline: none;
}

.code-editor:focus-within {
  border-color: var(--el-color-primary);
}

.code-editor--disabled {
  cursor: not-allowed;
  opacity: 0.6;
}

.code-editor--disabled :deep(.cm-editor) {
  pointer-events: none;
}

.code-editor :deep(.cm-gutters) {
  background-color: transparent;
  border-right: none;
}

.code-editor :deep(.cm-activeLineGutter) {
  background-color: transparent;
}

.code-editor :deep(.cm-placeholder) {
  color: var(--el-text-color-placeholder);
}
</style>
