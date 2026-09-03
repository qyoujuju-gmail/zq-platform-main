<template>
  <div class="task-list-table">
    <el-table
      v-loading="loading"
      :data="data"
      stripe
      highlight-current-row
      @row-click="handleRowClick"
    >
      <el-table-column prop="node_name" label="节点" width="160" />
      <el-table-column prop="assignee_name" label="处理人" width="120" />
      <el-table-column prop="status" label="状态" width="100">
        <template #default="{ row }">
          <el-tag :type="statusType(row.status)" size="small">
            {{ statusLabel(row.status) }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="comment" label="意见" show-overflow-tooltip />
      <el-table-column prop="sys_create_datetime" label="创建时间" width="180" />
    </el-table>
    <div class="flex justify-end mt-4">
      <el-pagination
        v-if="total > 0"
        :current-page="page"
        :page-size="20"
        :total="total"
        layout="prev, pager, next"
        @current-change="handlePageChange"
      />
    </div>
  </div>
</template>

<script setup lang="ts">
defineProps<{
  data: any[];
  loading: boolean;
  total: number;
  page: number;
}>();

const emit = defineEmits<{
  (e: 'page-change', page: number): void;
  (e: 'click-row', row: any): void;
}>();

function handleRowClick(row: any) {
  emit('click-row', row);
}

function handlePageChange(p: number) {
  emit('page-change', p);
}

function statusType(status: string) {
  const map: Record<string, string> = {
    pending: 'warning',
    approved: 'success',
    rejected: 'danger',
    returned: 'warning',
    read: 'info',
    superseded: 'info',
  };
  return (map[status] || '') as any;
}

function statusLabel(status: string) {
  const map: Record<string, string> = {
    pending: '待处理',
    approved: '已通过',
    rejected: '已拒绝',
    returned: '已驳回',
    read: '已读',
    superseded: '已过期',
  };
  return map[status] || status;
}
</script>
