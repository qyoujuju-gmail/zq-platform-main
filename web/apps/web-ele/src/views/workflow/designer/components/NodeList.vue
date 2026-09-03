<template>
  <div class="node-list">
    <h3 class="text-sm font-bold mb-3">节点列表</h3>

    <!-- 人工节点 -->
    <div class="mb-3">
      <div class="text-xs text-gray-400 mb-1">人工节点</div>
      <div class="flex flex-wrap gap-2">
        <el-button
          v-for="t in humanNodes"
          :key="t.type"
          size="small"
          @click="$emit('add-node', t.type)"
        >
          {{ t.label }}
        </el-button>
      </div>
    </div>

    <!-- 分支节点 -->
    <div class="mb-3">
      <div class="text-xs text-gray-400 mb-1">分支节点</div>
      <div class="flex flex-wrap gap-2">
        <el-button
          v-for="t in branchNodes"
          :key="t.type"
          size="small"
          @click="$emit('add-node', t.type)"
        >
          {{ t.label }}
        </el-button>
      </div>
    </div>

    <!-- 消息节点 -->
    <div class="mb-3">
      <div class="text-xs text-gray-400 mb-1">消息节点</div>
      <div class="flex flex-wrap gap-2">
        <el-button
          v-for="t in messageNodes"
          :key="t.type"
          size="small"
          @click="$emit('add-node', t.type)"
        >
          {{ t.label }}
        </el-button>
      </div>
    </div>

    <!-- 数据节点 -->
    <div class="mb-3">
      <div class="text-xs text-gray-400 mb-1">数据节点</div>
      <div class="flex flex-wrap gap-2">
        <el-button
          v-for="t in dataNodes"
          :key="t.type"
          size="small"
          @click="$emit('add-node', t.type)"
        >
          {{ t.label }}
        </el-button>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import type { NodeType } from '../types';

defineEmits<{
  (e: 'add-node', type: NodeType): void;
}>();

const humanNodes = [
  { type: 'approval' as NodeType, label: '审批' },
  { type: 'copy' as NodeType, label: '抄送' },
];

const branchNodes = [
  { type: 'condition' as NodeType, label: '条件分支' },
  { type: 'parallel' as NodeType, label: '并行分支' },
];

const messageNodes = [
  { type: 'notification' as NodeType, label: '通知' },
  { type: 'email' as NodeType, label: '邮件' },
];

const dataNodes = [
  { type: 'data_create' as NodeType, label: '新增数据' },
  { type: 'data_update' as NodeType, label: '更新数据' },
  { type: 'data_read_single' as NodeType, label: '获取单条' },
  { type: 'data_read_multi' as NodeType, label: '获取多条' },
  { type: 'data_delete' as NodeType, label: '删除数据' },
];
</script>
