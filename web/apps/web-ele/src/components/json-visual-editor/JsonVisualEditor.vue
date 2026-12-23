<script lang="ts" setup>
import type {
  JsonVisualEditMode,
  JsonVisualEditorEmits,
  JsonVisualEditorProps,
  JsonVisualTreeNode,
  JsonVisualValueType,
} from './types';

import { computed, nextTick, ref, watch } from 'vue';

import { Code, List, CirclePlus } from '@vben/icons';
import { $t } from '@vben/locales';

import {
  ElAlert,
  ElButton,
  ElMessage,
  ElOption,
  ElSelect,
} from 'element-plus';

import { JsonCodeEditor } from '#/components/json-code-editor';

import JsonTreeNodeRow from './JsonTreeNodeRow.vue';
import {
  applyNodeType,
  createEmptyNode,
  deepCloneJson,
  isJsonEqual,
  isPlainObject,
  safeParseJson,
  stringifyJson,
  treeToValue,
  valueToTree,
} from './utils';

defineOptions({
  name: 'JsonVisualEditor',
});

const props = withDefaults(defineProps<JsonVisualEditorProps>(), {
  modelValue: () => ({}),
  height: '320px',
  minHeight: '200px',
  defaultMode: 'visual',
  readonly: false,
  disabled: false,
  placeholder: '{}',
  rootAsObject: false,
  visualMaxHeight: '480px',
});

const emit = defineEmits<JsonVisualEditorEmits>();

const editMode = ref<JsonVisualEditMode>(props.defaultMode);
const rootNode = ref<JsonVisualTreeNode>(
  valueToTree(normalizeIncoming(props.modelValue)),
);
const expandedNodes = ref<Set<string>>(new Set([rootNode.value.id]));
const jsonContent = ref(stringifyJson(treeToValue(rootNode.value)));
const jsonError = ref('');
const syncingFromInternal = ref(false);

const interactive = computed(() => !props.readonly && !props.disabled);

const visualMaxHeightStyle = computed(() => {
  const h = props.visualMaxHeight;
  return typeof h === 'number' ? `${h}px` : h;
});

/** 仅当根值已是对象（或空默认将成为对象）时锁定根类型，避免把已有数组/原始值静默改成 {} */
const lockRootType = computed(() => {
  if (!props.rootAsObject) return false;
  return rootNode.value.type === 'object';
});

const showRootTypeWarning = computed(
  () => props.rootAsObject && rootNode.value.type !== 'object',
);

/** 根为对象/数组时不渲染「根」行，直接展示子节点（与结构化输出配置一致） */
const isRootContainer = computed(
  () =>
    rootNode.value.type === 'object' || rootNode.value.type === 'array',
);

const rootTypeOptions = computed(() => [
  {
    label: $t('common.jsonVisualEditor.typeString'),
    value: 'string' as const,
  },
  {
    label: $t('common.jsonVisualEditor.typeNumber'),
    value: 'number' as const,
  },
  {
    label: $t('common.jsonVisualEditor.typeBoolean'),
    value: 'boolean' as const,
  },
  {
    label: $t('common.jsonVisualEditor.typeNull'),
    value: 'null' as const,
  },
  {
    label: $t('common.jsonVisualEditor.typeObject'),
    value: 'object' as const,
  },
  {
    label: $t('common.jsonVisualEditor.typeArray'),
    value: 'array' as const,
  },
]);

function normalizeIncoming(value: unknown): unknown {
  // 只把空值规范为默认根；绝不把已有数组/原始值静默改成 {}
  if (value === undefined || value === null) {
    return props.rootAsObject ? {} : null;
  }
  return value;
}

function rebuildFromValue(value: unknown) {
  const nextRoot = valueToTree(normalizeIncoming(value));
  rootNode.value = nextRoot;
  expandedNodes.value = new Set([nextRoot.id]);
  jsonContent.value = stringifyJson(treeToValue(nextRoot));
  jsonError.value = '';
}

function collectEmptyKeys(node: JsonVisualTreeNode): boolean {
  if (node.type === 'object') {
    for (const child of node.children || []) {
      if (!(child.key ?? '').trim()) return true;
      if (collectEmptyKeys(child)) return true;
    }
  } else if (node.type === 'array') {
    for (const child of node.children || []) {
      if (collectEmptyKeys(child)) return true;
    }
  }
  return false;
}

function collectDuplicateKeys(node: JsonVisualTreeNode): string[] {
  const duplicates: string[] = [];
  if (node.type === 'object') {
    const seen = new Set<string>();
    for (const child of node.children || []) {
      const key = (child.key ?? '').trim();
      if (!key) continue;
      if (seen.has(key)) duplicates.push(key);
      else seen.add(key);
      duplicates.push(...collectDuplicateKeys(child));
    }
  } else if (node.type === 'array') {
    for (const child of node.children || []) {
      duplicates.push(...collectDuplicateKeys(child));
    }
  }
  return duplicates;
}

function emitValue(value: unknown) {
  syncingFromInternal.value = true;
  const cloned = deepCloneJson(value);
  emit('update:modelValue', cloned);
  emit('change', cloned);
  emit('valid');
  nextTick(() => {
    syncingFromInternal.value = false;
  });
}

function syncJsonFromTree() {
  const value = treeToValue(rootNode.value);
  jsonContent.value = stringifyJson(value);
  jsonError.value = '';
  return value;
}

function syncTreeFromJson(): boolean {
  const raw = jsonContent.value.trim();
  if (!raw) {
    const emptyValue = props.rootAsObject ? {} : null;
    rebuildFromValue(emptyValue);
    jsonError.value = '';
    return true;
  }

  const parsed = safeParseJson(raw);
  if (!parsed.ok) {
    jsonError.value = $t('common.jsonVisualEditor.parseError', [
      parsed.error,
    ]);
    emit('invalid', parsed.error);
    return false;
  }

  if (props.rootAsObject && !isPlainObject(parsed.value)) {
    jsonError.value = $t('common.jsonVisualEditor.rootObjectRequired');
    emit('invalid', jsonError.value);
    return false;
  }

  rebuildFromValue(parsed.value);
  return true;
}

function switchEditMode(mode: JsonVisualEditMode) {
  if (mode === editMode.value) return;

  if (mode === 'json' && editMode.value === 'visual') {
    if (collectEmptyKeys(rootNode.value)) {
      ElMessage.warning($t('common.jsonVisualEditor.emptyKeySwitchHint'));
    }
    const duplicates = collectDuplicateKeys(rootNode.value);
    if (duplicates.length > 0) {
      ElMessage.warning(
        $t('common.jsonVisualEditor.duplicateKeyHint', [
          [...new Set(duplicates)].join(', '),
        ]),
      );
    }
    syncJsonFromTree();
  } else if (mode === 'visual' && editMode.value === 'json') {
    if (!syncTreeFromJson()) {
      ElMessage.warning($t('common.jsonVisualEditor.switchFailed'));
      return;
    }
  }
  editMode.value = mode;
}

function toggleExpand(id: string) {
  const next = new Set(expandedNodes.value);
  if (next.has(id)) {
    next.delete(id);
  } else {
    next.add(id);
  }
  expandedNodes.value = next;
}

function handleVisualChange() {
  if (!interactive.value) return;
  const duplicates = collectDuplicateKeys(rootNode.value);
  if (duplicates.length > 0) {
    ElMessage.warning(
      $t('common.jsonVisualEditor.duplicateKeyHint', [
        [...new Set(duplicates)].join(', '),
      ]),
    );
  }
  const value = syncJsonFromTree();
  emitValue(value);
}

function handleJsonChange(text: string) {
  jsonContent.value = text;
  if (!interactive.value || editMode.value !== 'json') return;

  const raw = text.trim();
  if (!raw) {
    jsonError.value = '';
    emitValue(props.rootAsObject ? {} : null);
    return;
  }

  const parsed = safeParseJson(raw);
  if (!parsed.ok) {
    jsonError.value = $t('common.jsonVisualEditor.parseError', [
      parsed.error,
    ]);
    emit('invalid', parsed.error);
    return;
  }

  if (props.rootAsObject && !isPlainObject(parsed.value)) {
    jsonError.value = $t('common.jsonVisualEditor.rootObjectRequired');
    emit('invalid', jsonError.value);
    return;
  }

  jsonError.value = '';
  emitValue(parsed.value);
}

function addRootChild() {
  if (rootNode.value.type === 'object') {
    if (!rootNode.value.children) rootNode.value.children = [];
    rootNode.value.children.push(createEmptyNode('string', ''));
  } else if (rootNode.value.type === 'array') {
    if (!rootNode.value.children) rootNode.value.children = [];
    rootNode.value.children.push(createEmptyNode('string'));
  } else {
    return;
  }
  if (!expandedNodes.value.has(rootNode.value.id)) {
    toggleExpand(rootNode.value.id);
  }
  handleVisualChange();
}

function handleRootTypeChange(type: JsonVisualValueType) {
  applyNodeType(rootNode.value, type);
  if (
    (type === 'object' || type === 'array') &&
    !expandedNodes.value.has(rootNode.value.id)
  ) {
    toggleExpand(rootNode.value.id);
  }
  handleVisualChange();
}

function removeRootChild(childId: string) {
  const list = rootNode.value.children;
  if (!list) return;
  const index = list.findIndex((item) => item.id === childId);
  if (index < 0) return;
  list.splice(index, 1);
  handleVisualChange();
}

function resetToEmptyObject() {
  rebuildFromValue({});
  handleVisualChange();
}

function handleBlur() {
  emit('blur');
}

function tryGetValue():
  | { ok: true; value: unknown }
  | { ok: false; error?: string } {
  if (editMode.value === 'json') {
    if (!syncTreeFromJson()) {
      return { ok: false, error: jsonError.value || undefined };
    }
  }
  return { ok: true, value: deepCloneJson(treeToValue(rootNode.value)) };
}

function getValue(): unknown {
  const result = tryGetValue();
  if (!result.ok) {
    throw new Error(result.error || 'Invalid JSON');
  }
  return result.value;
}

defineExpose({
  getValue,
  tryGetValue,
  switchEditMode,
  resetToEmptyObject,
});

watch(
  () => props.modelValue,
  (val) => {
    if (syncingFromInternal.value) return;
    const incoming = normalizeIncoming(val);
    const current = treeToValue(rootNode.value);
    if (isJsonEqual(incoming, current)) return;
    rebuildFromValue(val);
  },
  { deep: true },
);

watch(
  () => props.defaultMode,
  (mode) => {
    if (mode && mode !== editMode.value) {
      switchEditMode(mode);
    }
  },
);

// rootAsObject 开启时：仅当当前根为空值才规范成对象；已有数组/原始值不强制改写
watch(
  () => props.rootAsObject,
  (locked) => {
    if (!locked) return;
    if (rootNode.value.type === 'object') return;
    const current = treeToValue(rootNode.value);
    if (current === null || current === undefined) {
      rebuildFromValue({});
      handleVisualChange();
    }
  },
);
</script>

<template>
  <div
    class="json-visual-editor"
    :class="{
      'is-readonly': readonly,
      'is-disabled': disabled,
    }"
    @focusout="handleBlur"
  >
    <div class="json-visual-editor__toolbar">
      <div class="flex items-center gap-2">
        <button
          type="button"
          class="json-visual-editor__mode-btn"
          :class="{ 'is-active': editMode === 'visual' }"
          :disabled="disabled"
          @click="switchEditMode('visual')"
        >
          <List class="size-4" />
          {{ $t('common.jsonVisualEditor.visual') }}
        </button>
        <button
          type="button"
          class="json-visual-editor__mode-btn"
          :class="{ 'is-active': editMode === 'json' }"
          :disabled="disabled"
          @click="switchEditMode('json')"
        >
          <Code class="size-4" />
          JSON
        </button>
      </div>

      <div
        v-if="editMode === 'visual' && interactive"
        class="flex items-center gap-2"
      >
        <ElSelect
          v-if="isRootContainer && !lockRootType"
          :model-value="rootNode.type"
          size="small"
          class="json-visual-editor__root-type"
          @change="(val: JsonVisualValueType) => handleRootTypeChange(val)"
        >
          <ElOption
            v-for="opt in rootTypeOptions"
            :key="opt.value"
            :label="opt.label"
            :value="opt.value"
          />
        </ElSelect>
        <ElButton
          v-if="isRootContainer"
          type="primary"
          link
          :icon="CirclePlus"
          @click="addRootChild"
        >
          {{
            rootNode.type === 'object'
              ? $t('common.jsonVisualEditor.addProperty')
              : $t('common.jsonVisualEditor.addItem')
          }}
        </ElButton>
      </div>
    </div>

    <ElAlert
      v-if="showRootTypeWarning"
      type="warning"
      :closable="false"
      show-icon
      class="mb-2"
      :title="$t('common.jsonVisualEditor.rootNotObjectHint')"
    />

    <div v-if="editMode === 'json'" class="json-visual-editor__panel">
      <JsonCodeEditor
        :model-value="jsonContent"
        mode="json"
        :height="height"
        :min-height="minHeight"
        :placeholder="placeholder"
        :readonly="readonly || disabled"
        @update:model-value="handleJsonChange"
      />
      <div v-if="jsonError" class="text-destructive mt-2 text-xs">
        {{ jsonError }}
      </div>
    </div>

    <div
      v-else
      class="json-visual-editor__panel json-visual-editor__visual"
      :style="{ maxHeight: visualMaxHeightStyle }"
    >
      <div class="json-visual-editor__tree">
        <div class="json-visual-editor__header">
          <span class="json-visual-editor__header-expand" />
          <span class="json-visual-editor__header-key">
            {{ $t('common.jsonVisualEditor.columnKey') }}
          </span>
          <span class="json-visual-editor__header-type">
            {{ $t('common.jsonVisualEditor.columnType') }}
          </span>
          <span class="json-visual-editor__header-value">
            {{ $t('common.jsonVisualEditor.columnValue') }}
          </span>
          <span class="json-visual-editor__header-action" />
        </div>

        <!-- 根为对象/数组：不展示「根」行，直接列出属性/元素 -->
        <template v-if="isRootContainer">
          <div
            v-if="!rootNode.children?.length"
            class="json-visual-editor__empty text-muted-foreground"
          >
            {{
              rootNode.type === 'object'
                ? $t('common.jsonVisualEditor.emptyObject')
                : $t('common.jsonVisualEditor.emptyArray')
            }}
          </div>
          <JsonTreeNodeRow
            v-for="(child, childIndex) in rootNode.children"
            :key="child.id"
            :node="child"
            :depth="0"
            :expanded="expandedNodes"
            :show-key="rootNode.type === 'object'"
            :index-label="rootNode.type === 'array' ? `[${childIndex}]` : ''"
            :readonly="readonly"
            :disabled="disabled"
            :can-delete="true"
            @toggle-expand="toggleExpand"
            @remove="removeRootChild(child.id)"
            @change="handleVisualChange"
          />
        </template>
        <!-- 根为原始值：保留一行编辑类型与值 -->
        <JsonTreeNodeRow
          v-else
          :node="rootNode"
          :depth="0"
          :expanded="expandedNodes"
          :show-key="false"
          :index-label="$t('common.jsonVisualEditor.rootLabel')"
          :readonly="readonly"
          :disabled="disabled"
          :lock-type="lockRootType"
          :can-delete="false"
          @toggle-expand="toggleExpand"
          @change="handleVisualChange"
        />
      </div>
    </div>
  </div>
</template>

<style scoped>
.json-visual-editor {
  width: 100%;
}

.json-visual-editor.is-disabled {
  pointer-events: none;
  opacity: 0.65;
}

.json-visual-editor__toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 8px;
}

.json-visual-editor__root-type {
  width: 120px;
}

.json-visual-editor__empty {
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 24px 12px;
  font-size: 12px;
}

.json-visual-editor__mode-btn {
  display: inline-flex;
  gap: 4px;
  align-items: center;
  padding: 4px 8px;
  font-size: 13px;
  color: hsl(var(--muted-foreground));
  border-radius: 4px;
}

.json-visual-editor__mode-btn:hover:not(:disabled) {
  background: hsl(var(--muted) / 50%);
}

.json-visual-editor__mode-btn.is-active {
  color: hsl(var(--primary));
  background: hsl(var(--primary) / 10%);
}

.json-visual-editor__mode-btn:disabled {
  cursor: not-allowed;
  opacity: 0.6;
}

.json-visual-editor__visual {
  overflow: auto;
  border: 1px solid hsl(var(--border));
  border-radius: 6px;
}

.json-visual-editor__header {
  position: sticky;
  top: 0;
  z-index: 1;
  display: flex;
  gap: 8px;
  align-items: center;
  padding: 6px 8px;
  font-size: 12px;
  font-weight: 500;
  color: hsl(var(--muted-foreground));
  background: hsl(var(--muted) / 40%);
  border-bottom: 1px solid hsl(var(--border));
}

.json-visual-editor__header-expand {
  flex: 0 0 24px;
}

.json-visual-editor__header-key {
  flex: 0 0 140px;
}

.json-visual-editor__header-type {
  flex: 0 0 120px;
}

.json-visual-editor__header-value {
  flex: 1;
}

.json-visual-editor__header-action {
  flex: 0 0 28px;
}
</style>
