<template>
  <el-form label-width="100px">
    <el-form-item label="超时(小时)">
      <el-input-number :model-value="node.config?.advanced?.timeout || 0" @change="(v) => updateAdvanced({ timeout: v })" :min="0" />
    </el-form-item>
    <el-form-item label="超时动作">
      <el-select :model-value="node.config?.advanced?.timeoutAction || 'notify_only'" @change="(v) => updateAdvanced({ timeoutAction: v })">
        <el-option label="仅通知" value="notify_only" />
        <el-option label="自动通过" value="auto_approve" />
        <el-option label="自动拒绝" value="auto_reject" />
      </el-select>
    </el-form-item>
    <el-form-item label="手写签名">
      <el-switch :model-value="node.config?.advanced?.need_signature || false" @change="(v) => updateAdvanced({ need_signature: v })" />
    </el-form-item>
  </el-form>
</template>

<script setup lang="ts">
import type { FlowNode, NodeAdvancedConfig } from '../types';

const props = defineProps<{ node: FlowNode }>();
const emit = defineEmits<{ (e: 'update', u: Partial<FlowNode>): void }>();

function updateAdvanced(updates: Partial<NodeAdvancedConfig>) {
  const advanced = { ...(props.node.config?.advanced || {}), ...updates };
  emit('update', { config: { ...props.node.config, advanced } });
}
</script>
