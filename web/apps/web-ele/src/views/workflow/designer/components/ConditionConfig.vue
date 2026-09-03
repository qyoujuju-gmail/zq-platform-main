<template>
  <div class="space-y-4">
    <div v-for="(branch, idx) in branches" :key="branch.branchId" class="border rounded p-3">
      <div class="flex items-center justify-between mb-2">
        <div class="flex items-center gap-2">
          <el-tag :type="branch.isDefault ? 'info' : ''" size="small">
            {{ branch.isDefault ? '默认分支' : `分支 ${idx + 1}` }}
          </el-tag>
          <el-input
            :model-value="branch.name"
            @update:model-value="(v) => updateBranch(idx, { name: v })"
            size="small"
            style="width: 150px"
          />
        </div>
        <div class="flex gap-1">
          <el-checkbox
            :model-value="branch.isDefault"
            @change="(v) => setDefault(idx)"
            size="small"
          >默认</el-checkbox>
          <el-button type="danger" link size="small" @click="removeBranch(idx)" :disabled="branch.isDefault">删除</el-button>
        </div>
      </div>
    </div>
    <el-button size="small" @click="addBranch">+ 添加分支</el-button>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue';
import type { FlowNode, ConditionBranch } from '../types';

const props = defineProps<{ node: FlowNode }>();
const emit = defineEmits<{ (e: 'update', u: Partial<FlowNode>): void }>();

const branches = computed<ConditionBranch[]>(() => props.node.config?.branches || []);

function addBranch() {
  const b = [...branches.value, { branchId: `b_${Date.now()}`, name: `分支`, nextNodeIds: [], isDefault: false }];
  emit('update', { config: { ...props.node.config, branches: b } });
}

function removeBranch(idx: number) {
  const b = [...branches.value];
  b.splice(idx, 1);
  emit('update', { config: { ...props.node.config, branches: b } });
}

function updateBranch(idx: number, updates: Partial<ConditionBranch>) {
  const b = branches.value.map((br, i) => (i === idx ? { ...br, ...updates } : br));
  emit('update', { config: { ...props.node.config, branches: b } });
}

function setDefault(idx: number) {
  const b = branches.value.map((br, i) => ({ ...br, isDefault: i === idx }));
  emit('update', { config: { ...props.node.config, branches: b } });
}
</script>
