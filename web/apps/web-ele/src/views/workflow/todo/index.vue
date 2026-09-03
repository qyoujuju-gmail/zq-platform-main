<template>
  <div class="workflow-todo p-4">
    <el-tabs v-model="activeTab" @tab-change="loadTasks">
      <el-tab-pane label="我的待办" name="pending" />
      <el-tab-pane label="我的已办" name="handled" />
      <el-tab-pane label="我发起的" name="initiated" />
      <el-tab-pane label="抄送我的" name="copy" />
    </el-tabs>
    <TaskListTable
      :data="taskList"
      :loading="loading"
      :total="total"
      :page="page"
      @page-change="handlePageChange"
      @click-row="handleClickRow"
    />
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue';
import { useRouter } from 'vue-router';
import {
  getMyPendingTasksApi,
  getMyHandledTasksApi,
} from '#/api/online-dev/workflow';
import TaskListTable from './components/TaskListTable.vue';

defineOptions({ name: 'WorkflowTodo' });

const router = useRouter();
const activeTab = ref('pending');
const taskList = ref<any[]>([]);
const loading = ref(false);
const total = ref(0);
const page = ref(1);

// mock 数据，等后端接口 ready 后删除
const mockInitiatedApi = async (_params: any) => ({ items: [], total: 0 });
const mockCopyApi = async (_params: any) => ({ items: [], total: 0 });

const apiMap: Record<string, Function> = {
  pending: getMyPendingTasksApi,
  handled: getMyHandledTasksApi,
  initiated: mockInitiatedApi,
  copy: mockCopyApi,
};

async function loadTasks() {
  loading.value = true;
  try {
    const api = apiMap[activeTab.value];
    const res = await api({ page: page.value, page_size: 20 });
    taskList.value = res.items || [];
    total.value = res.total || 0;
  } finally {
    loading.value = false;
  }
}

function handlePageChange(p: number) {
  page.value = p;
  loadTasks();
}

function handleClickRow(row: any) {
  if (activeTab.value === 'pending') {
    router.push(`/workflow/approval/${row.id}`);
  } else if (
    activeTab.value === 'initiated' &&
    (row.status === 'rejected' || row.status === 'returned')
  ) {
    // P0-4.1 驳回重提
    router.push({
      path: `/workflow/start/${row.workflow_code}`,
      query: { resubmit_from: row.instance_id },
    });
  } else {
    router.push(`/workflow/progress/${row.instance_id}`);
  }
}

onMounted(loadTasks);
</script>
