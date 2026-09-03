<template>
  <div>
    <el-table :data="permissions" size="small" border>
      <el-table-column prop="fieldKey" label="字段" />
      <el-table-column label="可编辑" width="80" align="center">
        <template #default="{ row }">
          <el-radio :model-value="row.access" value="editable" @change="() => setAccess(row.fieldKey, 'editable')" />
        </template>
      </el-table-column>
      <el-table-column label="只读" width="80" align="center">
        <template #default="{ row }">
          <el-radio :model-value="row.access" value="readonly" @change="() => setAccess(row.fieldKey, 'readonly')" />
        </template>
      </el-table-column>
      <el-table-column label="隐藏" width="80" align="center">
        <template #default="{ row }">
          <el-radio :model-value="row.access" value="hidden" @change="() => setAccess(row.fieldKey, 'hidden')" />
        </template>
      </el-table-column>
    </el-table>
    <el-button size="small" class="mt-2" @click="addField">+ 添加字段</el-button>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue';
import type { FlowNode, FieldPermission } from '../types';

const props = defineProps<{ node: FlowNode }>();
const emit = defineEmits<{ (e: 'update', u: Partial<FlowNode>): void }>();

const permissions = computed<FieldPermission[]>(
  () => props.node.config?.fieldPermissions || [],
);

function setAccess(fieldKey: string, access: 'editable' | 'readonly' | 'hidden') {
  const perms = (props.node.config?.fieldPermissions || []).map((p) =>
    p.fieldKey === fieldKey ? { ...p, access } : p,
  );
  emit('update', { config: { ...props.node.config, fieldPermissions: perms } });
}

function addField() {
  const perms = [...(props.node.config?.fieldPermissions || []), { fieldKey: '', access: 'editable' as const }];
  emit('update', { config: { ...props.node.config, fieldPermissions: perms } });
}
</script>
