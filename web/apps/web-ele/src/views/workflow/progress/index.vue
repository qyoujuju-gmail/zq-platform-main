<template>
  <div class="workflow-progress p-4" v-if="progress">
    <el-card shadow="never" class="mb-4">
      <div class="text-lg font-bold">流程进度</div>
      <div class="text-sm text-gray-500 mt-1">
        {{ progress.instance?.title }} · {{ progress.instance?.status }}
      </div>
    </el-card>

    <el-timeline v-if="progress.logs?.length">
      <el-timeline-item
        v-for="log in progress.logs"
        :key="log.id"
        :timestamp="log.sys_create_datetime"
        :type="logType(log.action)"
      >
        <strong>{{ log.operator_name }}</strong> {{ actionLabel(log.action) }}
        <template v-if="log.comment">：{{ log.comment }}</template>
      </el-timeline-item>
    </el-timeline>
    <el-empty v-else description="暂无操作记录" />
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue';
import { useRoute } from 'vue-router';
import { getInstanceProgressApi } from '#/api/online-dev/workflow';

defineOptions({ name: 'WorkflowProgress' });

const route = useRoute();
const instanceId = route.params.instanceId as string;
const progress = ref<any>(null);

async function loadProgress() {
  progress.value = await getInstanceProgressApi(instanceId);
}

function logType(action: string) {
  const map: Record<string, string> = {
    submit: 'primary',
    approve: 'success',
    reject: 'danger',
    return: 'warning',
  };
  return (map[action] || '') as any;
}

function actionLabel(action: string) {
  const map: Record<string, string> = {
    submit: '提交了流程',
    approve: '审批通过',
    reject: '审批拒绝',
    return: '驳回了流程',
  };
  return map[action] || action;
}

onMounted(loadProgress);
</script>
