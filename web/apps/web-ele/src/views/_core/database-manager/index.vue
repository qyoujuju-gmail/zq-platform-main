<script setup lang="ts">
import ManagerWorkspace from './modules/manager-workspace.vue';

export type { TreeNode } from './types';

defineOptions({ name: 'DatabaseManager' });
</script>

<template>
  <ManagerWorkspace />
</template>
