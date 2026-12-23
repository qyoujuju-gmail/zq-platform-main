<script lang="ts" setup>
import type { JsonVisualTreeNode, JsonVisualValueType } from './types';

import { computed } from 'vue';

import {
  ChevronDown,
  ChevronRight,
  CirclePlus,
  Trash2,
} from '@vben/icons';
import { $t } from '@vben/locales';

import {
  ElButton,
  ElInput,
  ElInputNumber,
  ElOption,
  ElSelect,
  ElSwitch,
} from 'element-plus';

import {
  applyNodeType,
  createEmptyNode,
} from './utils';

// 递归自引用
import JsonTreeNodeRow from './JsonTreeNodeRow.vue';

defineOptions({
  name: 'JsonTreeNodeRow',
});

const props = withDefaults(
  defineProps<{
    node: JsonVisualTreeNode;
    depth?: number;
    expanded: Set<string>;
    /** object 属性显示 key；array 元素显示下标 */
    showKey?: boolean;
    indexLabel?: string;
    readonly?: boolean;
    disabled?: boolean;
    /** 根节点且 rootAsObject 时锁定类型 */
    lockType?: boolean;
    canDelete?: boolean;
  }>(),
  {
    depth: 0,
    showKey: true,
    indexLabel: '',
    readonly: false,
    disabled: false,
    lockType: false,
    canDelete: true,
  },
);

const emit = defineEmits<{
  toggleExpand: [id: string];
  remove: [];
  change: [];
}>();

const typeOptions = computed(() => [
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

const isContainer = computed(
  () => props.node.type === 'object' || props.node.type === 'array',
);

const isExpanded = computed(() => props.expanded.has(props.node.id));

const indentStyle = computed(() => ({
  paddingLeft: `${Math.min(props.depth, 8) * 12}px`,
}));

const interactive = computed(() => !props.readonly && !props.disabled);

function handleTypeChange(type: JsonVisualValueType) {
  applyNodeType(props.node, type);
  if (
    (type === 'object' || type === 'array') &&
    !props.expanded.has(props.node.id)
  ) {
    emit('toggleExpand', props.node.id);
  }
  emit('change');
}

function handleToggle() {
  emit('toggleExpand', props.node.id);
}

function addChild() {
  if (!props.node.children) {
    props.node.children = [];
  }
  if (props.node.type === 'object') {
    props.node.children.push(createEmptyNode('string', ''));
  } else if (props.node.type === 'array') {
    props.node.children.push(createEmptyNode('string'));
  }
  if (!props.expanded.has(props.node.id)) {
    emit('toggleExpand', props.node.id);
  }
  emit('change');
}

function removeChild(childId: string) {
  const list = props.node.children;
  if (!list) return;
  const index = list.findIndex((item) => item.id === childId);
  if (index < 0) return;
  list.splice(index, 1);
  emit('change');
}

function onChildChange() {
  emit('change');
}

function onPrimitiveChange() {
  emit('change');
}
</script>

<template>
  <div class="json-tree-node">
    <div class="json-tree-node__row" :style="indentStyle">
      <button
        v-if="isContainer"
        type="button"
        class="json-tree-node__expand"
        @click="handleToggle"
      >
        <ChevronDown v-if="isExpanded" class="size-4" />
        <ChevronRight v-else class="size-4" />
      </button>
      <span v-else class="json-tree-node__expand-placeholder" />

      <template v-if="showKey">
        <ElInput
          :model-value="node.key ?? ''"
          class="json-tree-node__key"
          size="small"
          :placeholder="$t('common.jsonVisualEditor.keyPlaceholder')"
          :disabled="!interactive"
          @update:model-value="
            (val: string) => {
              node.key = val;
              onPrimitiveChange();
            }
          "
        />
      </template>
      <span
        v-else-if="indexLabel"
        class="json-tree-node__index text-muted-foreground"
      >
        {{ indexLabel }}
      </span>

      <ElSelect
        :model-value="node.type"
        class="json-tree-node__type"
        size="small"
        :disabled="!interactive || lockType"
        @change="(val: JsonVisualValueType) => handleTypeChange(val)"
      >
        <ElOption
          v-for="opt in typeOptions"
          :key="opt.value"
          :label="opt.label"
          :value="opt.value"
        />
      </ElSelect>

      <div class="json-tree-node__value">
        <ElInput
          v-if="node.type === 'string'"
          :model-value="String(node.value ?? '')"
          size="small"
          :placeholder="$t('common.jsonVisualEditor.valuePlaceholder')"
          :disabled="!interactive"
          @update:model-value="
            (val: string) => {
              node.value = val;
              onPrimitiveChange();
            }
          "
        />
        <ElInputNumber
          v-else-if="node.type === 'number'"
          :model-value="Number(node.value ?? 0)"
          size="small"
          controls-position="right"
          class="!w-full"
          :disabled="!interactive"
          @update:model-value="
            (val: number | undefined) => {
              node.value = val ?? 0;
              onPrimitiveChange();
            }
          "
        />
        <div v-else-if="node.type === 'boolean'" class="flex items-center gap-2">
          <ElSwitch
            :model-value="Boolean(node.value)"
            size="small"
            :disabled="!interactive"
            @update:model-value="
              (val: boolean) => {
                node.value = val;
                onPrimitiveChange();
              }
            "
          />
          <span class="text-muted-foreground text-xs">
            {{ node.value ? 'true' : 'false' }}
          </span>
        </div>
        <span
          v-else-if="node.type === 'null'"
          class="text-muted-foreground text-xs"
        >
          null
        </span>
        <div
          v-else
          class="text-muted-foreground flex items-center gap-2 text-xs"
        >
          <span>
            {{
              node.type === 'object'
                ? $t('common.jsonVisualEditor.objectSummary', [
                    node.children?.length || 0,
                  ])
                : $t('common.jsonVisualEditor.arraySummary', [
                    node.children?.length || 0,
                  ])
            }}
          </span>
          <ElButton
            v-if="interactive"
            type="primary"
            link
            size="small"
            :icon="CirclePlus"
            @click="addChild"
          >
            {{
              node.type === 'object'
                ? $t('common.jsonVisualEditor.addProperty')
                : $t('common.jsonVisualEditor.addItem')
            }}
          </ElButton>
        </div>
      </div>

      <ElButton
        v-if="canDelete && interactive"
        type="danger"
        link
        size="small"
        :icon="Trash2"
        @click="emit('remove')"
      />
      <span v-else class="json-tree-node__action-placeholder" />
    </div>

    <template v-if="isContainer && isExpanded">
      <div
        v-if="!node.children?.length"
        class="json-tree-node__empty text-muted-foreground"
        :style="{ paddingLeft: `${(depth + 1) * 12 + 28}px` }"
      >
        {{
          node.type === 'object'
            ? $t('common.jsonVisualEditor.emptyObject')
            : $t('common.jsonVisualEditor.emptyArray')
        }}
        <ElButton
          v-if="interactive"
          type="primary"
          link
          size="small"
          :icon="CirclePlus"
          @click="addChild"
        >
          {{
            node.type === 'object'
              ? $t('common.jsonVisualEditor.addProperty')
              : $t('common.jsonVisualEditor.addItem')
          }}
        </ElButton>
      </div>
      <JsonTreeNodeRow
        v-for="(child, childIndex) in node.children"
        :key="child.id"
        :node="child"
        :depth="depth + 1"
        :expanded="expanded"
        :show-key="node.type === 'object'"
        :index-label="node.type === 'array' ? `[${childIndex}]` : ''"
        :readonly="readonly"
        :disabled="disabled"
        :can-delete="true"
        @toggle-expand="(id) => emit('toggleExpand', id)"
        @remove="removeChild(child.id)"
        @change="onChildChange"
      />
    </template>
  </div>
</template>

<style scoped>
.json-tree-node__row {
  display: flex;
  gap: 8px;
  align-items: center;
  padding: 6px 8px;
  border-bottom: 1px solid hsl(var(--border) / 60%);
}

.json-tree-node__expand,
.json-tree-node__expand-placeholder {
  display: inline-flex;
  flex: 0 0 24px;
  align-items: center;
  justify-content: center;
  width: 24px;
  height: 24px;
  color: hsl(var(--muted-foreground));
  border-radius: 4px;
}

.json-tree-node__expand:hover:not(:disabled) {
  background: hsl(var(--muted) / 50%);
}

.json-tree-node__key {
  flex: 0 0 140px;
  width: 140px;
}

.json-tree-node__index {
  flex: 0 0 140px;
  overflow: hidden;
  text-overflow: ellipsis;
  font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
  font-size: 12px;
  white-space: nowrap;
}

.json-tree-node__type {
  flex: 0 0 120px;
  width: 120px;
}

.json-tree-node__value {
  flex: 1;
  min-width: 0;
}

.json-tree-node__action-placeholder {
  flex: 0 0 28px;
}

.json-tree-node__empty {
  display: flex;
  gap: 8px;
  align-items: center;
  padding: 8px;
  font-size: 12px;
}
</style>
