<template>
  <div class="workflow-approval p-4" v-if="taskDetail">
    <!-- 任务头信息 -->
    <el-card shadow="never" class="mb-4">
      <div class="flex items-center gap-3">
        <div class="text-lg font-bold">{{ taskDetail.node_name }}</div>
        <el-tag :type="statusType(taskDetail.status)" size="small">
          {{ statusLabel(taskDetail.status) }}
        </el-tag>
      </div>
    </el-card>

    <!-- 串行审批进度 -->
    <div v-if="sequentialInfo" class="mb-4">
      <el-steps :active="sequentialInfo.index" finish-status="success" align-center>
        <el-step
          v-for="(name, idx) in sequentialInfo.steps"
          :key="idx"
          :title="name"
          :status="stepStatus(idx, sequentialInfo.index)"
        />
      </el-steps>
    </div>

    <!-- 表单渲染 -->
    <el-card shadow="never" class="mb-4">
      <FormRenderer
        :form-config="formConfig"
        :form-data="formData"
        :field-auth="fieldAuth"
      />
    </el-card>

    <!-- 审批意见 -->
    <el-card shadow="never" class="mb-4">
      <el-form>
        <el-form-item label="审批意见">
          <el-input
            v-model="opinion"
            type="textarea"
            :rows="3"
            :placeholder="opinionPlaceholder"
          />
        </el-form-item>
      </el-form>
    </el-card>

    <!-- 操作按钮 -->
    <div class="flex gap-3">
      <el-button
        v-if="taskDetail.operation_auth_json?.approve"
        type="success"
        @click="handleApprove('approve')"
      >
        同意
      </el-button>
      <el-button
        v-if="taskDetail.operation_auth_json?.reject"
        type="danger"
        @click="handleApprove('reject')"
      >
        拒绝
      </el-button>
      <el-button
        v-if="taskDetail.operation_auth_json?.return"
        type="warning"
        @click="handleApprove('return')"
      >
        驳回
      </el-button>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, computed } from 'vue';
import { useRoute, useRouter } from 'vue-router';
import { ElMessage } from 'element-plus';
import { getTaskDetailApi, approveTaskApi } from '#/api/online-dev/workflow';
import FormRenderer from '#/components/FormRenderer/index.vue';

defineOptions({ name: 'WorkflowApproval' });

const route = useRoute();
const router = useRouter();
const taskId = route.params.taskId as string;

const taskDetail = ref<any>(null);
const formConfig = ref<Record<string, any>>({});
const formData = ref<Record<string, any>>({});
const fieldAuth = ref<Record<string, string>>({});
const opinion = ref('');

const opinionPlaceholder = computed(() => {
  if (taskDetail.value?.need_opinion_reject) return '拒绝时必填意见';
  return '请输入审批意见';
});

async function loadTask() {
  const detail = await getTaskDetailApi(taskId);
  taskDetail.value = detail;
  formConfig.value = detail.form_data_snapshot?.formConfig || {};
  formData.value = detail.form_data_snapshot?.formData || {};
  fieldAuth.value = detail.field_auth_json || {};
}

async function handleApprove(action: string) {
  if (taskDetail.value?.need_opinion_reject && action === 'reject' && !opinion.value) {
    ElMessage.warning('请填写审批意见');
    return;
  }

  try {
    await approveTaskApi(taskId, {
      action,
      comment: opinion.value,
      idempotency_key: crypto.randomUUID(),
      updated_at: taskDetail.value?.sys_update_datetime,
    });
    ElMessage.success('审批成功');
    router.back();
  } catch (e: any) {
    if (e.message?.includes('已被处理')) {
      ElMessage.error('任务已被他人处理，请刷新');
    } else {
      ElMessage.error(e.message || '审批失败');
    }
  }
}

// 串行审批进度
const sequentialInfo = computed(() => {
  if (!taskDetail.value) return null;
  const inst = taskDetail.value.instance_info;
  if (!inst?.pending_sequential_approvers?.length) return null;
  return {
    steps: inst.pending_sequential_approvers,
    index: inst.sequential_index || 0,
  };
});

function stepStatus(idx: number, activeIdx: number) {
  if (idx < activeIdx) return 'success';
  if (idx === activeIdx) return 'process';
  return 'wait';
}

function statusType(status: string) {
  const map: Record<string, string> = {
    pending: 'warning',
    approved: 'success',
    rejected: 'danger',
  };
  return (map[status] || '') as any;
}

function statusLabel(status: string) {
  const map: Record<string, string> = {
    pending: '待处理',
    approved: '已通过',
    rejected: '已拒绝',
  };
  return map[status] || status;
}

onMounted(loadTask);
</script>
