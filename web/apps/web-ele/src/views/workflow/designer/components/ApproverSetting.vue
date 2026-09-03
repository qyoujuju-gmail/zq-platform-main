<template>
  <div>
    <el-form label-width="80px">
      <el-form-item label="审批模式">
        <el-radio-group :model-value="node.config?.approveMode || 'or'" @change="(v) => $emit('update', { config: { ...node.config, approveMode: v } })">
          <el-radio value="or">或签（一人通过即可）</el-radio>
          <el-radio value="and">会签（全员通过）</el-radio>
          <el-radio value="sequential">串行（按顺序）</el-radio>
        </el-radio-group>
      </el-form-item>
      <el-form-item label="审批人来源">
        <div class="space-y-2 w-full">
          <div v-for="(src, idx) in (node.config?.approvers || [])" :key="idx" class="flex gap-2 items-center">
            <el-select :model-value="src.type" @change="(v) => updateSource(idx, v)" style="width: 140px">
              <el-option label="指定用户" value="user" />
              <el-option label="按角色" value="role" />
              <el-option label="按部门" value="dept" />
              <el-option label="发起人本人" value="submit_user" />
              <el-option label="发起人领导" value="submit_leader" />
              <el-option label="表单字段" value="form_field" />
            </el-select>
            <el-button type="danger" link @click="removeSource(idx)">删除</el-button>
          </div>
          <el-button size="small" @click="addSource">+ 添加来源</el-button>
        </div>
      </el-form-item>
    </el-form>
  </div>
</template>

<script setup lang="ts">
import type { FlowNode } from '../types';

const props = defineProps<{ node: FlowNode }>();
const emit = defineEmits<{ (e: 'update', u: Partial<FlowNode>): void }>();

function addSource() {
  const approvers = [...(props.node.config?.approvers || []), { type: 'user', value: [] }];
  emit('update', { config: { ...props.node.config, approvers } });
}

function removeSource(idx: number) {
  const approvers = [...(props.node.config?.approvers || [])];
  approvers.splice(idx, 1);
  emit('update', { config: { ...props.node.config, approvers } });
}

function updateSource(idx: number, type: string) {
  const approvers = [...(props.node.config?.approvers || [])];
  approvers[idx] = { ...approvers[idx], type: type as any };
  emit('update', { config: { ...props.node.config, approvers } });
}
</script>
