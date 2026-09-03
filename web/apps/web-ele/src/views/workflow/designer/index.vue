<template>
  <div class="workflow-designer flex h-full">
    <!-- 左侧节点列表 -->
    <div class="w-64 border-r p-4 overflow-y-auto">
      <NodeList @add-node="handleAddNode" />
    </div>

    <!-- 中间画布 -->
    <div class="flex-1 overflow-y-auto p-6">
      <div class="max-w-xl mx-auto">
        <template v-for="(node, idx) in definition.nodes" :key="node.id">
          <NodeCard
            :node="node"
            :selected="selectedNodeId === node.id"
            @click="selectNode(node.id)"
            @delete="removeNode(node.id)"
          />
          <FlowConnector v-if="idx < definition.nodes.length - 1" />
        </template>
        <el-empty v-if="!definition.nodes.length" description="点击左侧添加节点" />
      </div>
    </div>

    <!-- 右侧配置面板 -->
    <transition name="slide">
      <div
        v-if="selectedNode"
        class="border-l overflow-y-auto"
        style="width: 420px"
      >
        <NodeConfigDrawer
          :node="selectedNode"
          @update="(u) => updateNode(selectedNodeId!, u)"
          @close="selectNode(null)"
        />
      </div>
    </transition>
  </div>
</template>

<script setup lang="ts">
import { onMounted } from 'vue';
import { useRoute } from 'vue-router';
import { getWorkflowDetailApi, updateWorkflowApi, publishWorkflowApi } from '#/api/online-dev/workflow';
import { ElMessage, ElMessageBox } from 'element-plus';
import { useWorkflowDesigner } from './composables/useWorkflowDesigner';
import NodeList from './components/NodeList.vue';
import NodeCard from './components/NodeCard.vue';
import NodeConfigDrawer from './components/NodeConfigDrawer.vue';
import FlowConnector from './components/FlowConnector.vue';
import type { NodeType } from './types';

defineOptions({ name: 'WorkflowDesigner' });

const route = useRoute();
const workflowId = route.params.id as string;

const {
  definition,
  selectedNodeId,
  selectedNode,
  dirty,
  selectNode,
  addNode,
  removeNode,
  updateNode,
  setDefinition,
} = useWorkflowDesigner();

async function loadDefinition() {
  if (!workflowId) return;
  const detail = await getWorkflowDetailApi(workflowId);
  setDefinition(detail.definition || { nodes: [], schemaVersion: 1 });
}

function handleAddNode(type: NodeType) {
  addNode(type, selectedNodeId.value || undefined);
}

async function handleSave() {
  await updateWorkflowApi(workflowId, { definition: definition.value });
  dirty.value = false;
  ElMessage.success('保存成功');
}

async function handlePublish() {
  try {
    await ElMessageBox.confirm('发布后将替换当前线上版本，确定发布？', '确认发布');
    await publishWorkflowApi(workflowId);
    ElMessage.success('发布成功');
  } catch {
    // cancelled
  }
}

onMounted(loadDefinition);
</script>

<style scoped>
.slide-enter-active,
.slide-leave-active {
  transition: transform 0.3s ease;
}
.slide-enter-from,
.slide-leave-to {
  transform: translateX(100%);
}
</style>
