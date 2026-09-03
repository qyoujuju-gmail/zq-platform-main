<template>
  <div class="p-4">
    <div class="flex items-center justify-between mb-4">
      <div class="flex items-center gap-2">
        <div
          class="w-6 h-6 rounded-full flex items-center justify-center text-white text-xs"
          :style="{ background: styleInfo.color }"
        >
          {{ styleInfo.icon[0] }}
        </div>
        <span class="font-bold">{{ node.name }}</span>
      </div>
      <el-button link @click="$emit('close')">
        <el-icon><Close /></el-icon>
      </el-button>
    </div>

    <!-- 节点名称 -->
    <el-form label-width="80px" class="mb-4">
      <el-form-item label="节点名称">
        <el-input :model-value="node.name" @update:model-value="(v) => $emit('update', { name: v })" />
      </el-form-item>
    </el-form>

    <!-- 审批节点配置 -->
    <template v-if="node.type === 'approval'">
      <el-tabs v-model="activeTab">
        <el-tab-pane label="审批人" name="approvers">
          <ApproverSetting :node="node" @update="(u) => $emit('update', u)" />
        </el-tab-pane>
        <el-tab-pane label="操作按钮" name="buttons">
          <OperationButtonConfig :node="node" @update="(u) => $emit('update', u)" />
        </el-tab-pane>
        <el-tab-pane label="字段权限" name="fields">
          <FieldPermissionConfig :node="node" @update="(u) => $emit('update', u)" />
        </el-tab-pane>
        <el-tab-pane label="高级设置" name="advanced">
          <AdvancedSetting :node="node" @update="(u) => $emit('update', u)" />
        </el-tab-pane>
      </el-tabs>
    </template>

    <!-- 条件分支配置 -->
    <template v-else-if="node.type === 'condition'">
      <ConditionConfig :node="node" @update="(u) => $emit('update', u)" />
    </template>

    <!-- 抄送配置 -->
    <template v-else-if="node.type === 'copy'">
      <CopyConfig :node="node" @update="(u) => $emit('update', u)" />
    </template>
  </div>
</template>

<script setup lang="ts">
import { ref, computed } from 'vue';
import { Close } from '@element-plus/icons-vue';
import type { FlowNode } from '../types';
import { NODE_STYLE_MAP } from '../types';
import ApproverSetting from './ApproverSetting.vue';
import OperationButtonConfig from './OperationButtonConfig.vue';
import FieldPermissionConfig from './FieldPermissionConfig.vue';
import AdvancedSetting from './AdvancedSetting.vue';
import ConditionConfig from './ConditionConfig.vue';
import CopyConfig from './CopyConfig.vue';

const props = defineProps<{
  node: FlowNode;
}>();

defineEmits<{
  (e: 'update', updates: Partial<FlowNode>): void;
  (e: 'close'): void;
}>();

const activeTab = ref('approvers');

const styleInfo = computed(() => NODE_STYLE_MAP[props.node.type] || { icon: '?', color: '#999', label: '' });
</script>
