<script lang="ts" setup>
import { ElTableColumn } from 'element-plus';

defineOptions({ name: 'PreviewHeaderColumn' });

defineProps<{
  col: any;
}>();
</script>

<template>
  <ElTableColumn
    v-if="col.children?.length"
    :label="col.label"
    align="center"
  >
    <PreviewHeaderColumn
      v-for="(child, idx) in col.children"
      :key="child.prop || child.label || idx"
      :col="child"
    />
  </ElTableColumn>
  <ElTableColumn
    v-else
    :prop="col.prop"
    :label="col.label"
    :min-width="col.minWidth || 100"
  />
</template>
