<template>
  <el-form label-width="80px">
    <el-form-item label="抄送人">
      <div class="space-y-2 w-full">
        <div v-for="(uid, idx) in copyUsers" :key="idx" class="flex gap-2 items-center">
          <el-input :model-value="uid" @update:model-value="(v) => updateUser(idx, v)" placeholder="用户ID" />
          <el-button type="danger" link @click="removeUser(idx)">删除</el-button>
        </div>
        <el-button size="small" @click="addUser">+ 添加抄送人</el-button>
      </div>
    </el-form-item>
  </el-form>
</template>

<script setup lang="ts">
import { computed } from 'vue';
import type { FlowNode } from '../types';

const props = defineProps<{ node: FlowNode }>();
const emit = defineEmits<{ (e: 'update', u: Partial<FlowNode>): void }>();

const copyUsers = computed<string[]>(() => props.node.config?.copyUsers || []);

function addUser() {
  emit('update', { config: { ...props.node.config, copyUsers: [...copyUsers.value, ''] } });
}

function removeUser(idx: number) {
  const users = [...copyUsers.value];
  users.splice(idx, 1);
  emit('update', { config: { ...props.node.config, copyUsers: users } });
}

function updateUser(idx: number, value: string) {
  const users = [...copyUsers.value];
  users[idx] = value;
  emit('update', { config: { ...props.node.config, copyUsers: users } });
}
</script>
