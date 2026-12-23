import type { RouteRecordRaw } from 'vue-router';

const routes: RouteRecordRaw[] = [
  {
    meta: {
      hideInMenu: true,
      title: '执行历史',
    },
    name: 'AIWorkflowRuns',
    path: '/logic-engine/workflow-runs',
    component: () => import('#/views/ai-platform/workflow-runs/index.vue'),
  },
  {
    meta: {
      hideInMenu: true,
      title: '执行历史',
    },
    name: 'SubAppAIWorkflowRuns',
    path: '/app/:appCode/logic-engine/workflow-runs',
    component: () => import('#/views/ai-platform/workflow-runs/index.vue'),
  },
  {
    meta: {
      hideInMenu: true,
      title: '执行历史',
    },
    name: 'SubAppDevAIWorkflowRuns',
    path: '/app-dev/:appCode/logic-engine/workflow-runs',
    component: () => import('#/views/ai-platform/workflow-runs/index.vue'),
  },
  // 工作流编辑器 - 主应用
  {
    meta: {
      hideInMenu: true,
      title: '工作流编辑器',
      noBasicLayout: true,
    },
    name: 'AIWorkflowEditor',
    path: '/logic-engine/workflow/editor/:id',
    component: () => import('#/views/ai-platform/workflow/editor/index.vue'),
  },
  // 工作流编辑器 - 子应用
  {
    meta: {
      hideInMenu: true,
      title: '工作流编辑器',
      noBasicLayout: true,
    },
    name: 'SubAppAIWorkflowEditor',
    path: '/app/:appCode/logic-engine/workflow/editor/:id',
    component: () => import('#/views/ai-platform/workflow/editor/index.vue'),
  },
  // 工作流编辑器 - 子应用开发模式
  {
    meta: {
      hideInMenu: true,
      title: '工作流编辑器',
      noBasicLayout: true,
    },
    name: 'SubAppDevAIWorkflowEditor',
    path: '/app-dev/:appCode/logic-engine/workflow/editor/:id',
    component: () => import('#/views/ai-platform/workflow/editor/index.vue'),
  },
  // 智能体编辑器 - 主应用
  {
    meta: {
      hideInMenu: true,
      title: '智能体编辑器',
      noBasicLayout: true,
    },
    name: 'AIAgentEditor',
    path: '/ai-platform/agent/editor/:id',
    component: () => import('#/views/ai-platform/agent/editor/index.vue'),
  },
  // 智能体编辑器 - 子应用
  {
    meta: {
      hideInMenu: true,
      title: '智能体编辑器',
      noBasicLayout: true,
    },
    name: 'SubAppAIAgentEditor',
    path: '/app/:appCode/ai-platform/agent/editor/:id',
    component: () => import('#/views/ai-platform/agent/editor/index.vue'),
  },
  // 智能体编辑器 - 子应用开发模式
  {
    meta: {
      hideInMenu: true,
      title: '智能体编辑器',
      noBasicLayout: true,
    },
    name: 'SubAppDevAIAgentEditor',
    path: '/app-dev/:appCode/ai-platform/agent/editor/:id',
    component: () => import('#/views/ai-platform/agent/editor/index.vue'),
  },
  // 知识库详情 - 主应用
  {
    meta: {
      hideInMenu: true,
      title: '知识库详情',
    },
    name: 'AIKnowledgeDetail',
    path: '/ai-platform/knowledge/detail/:id',
    component: () => import('#/views/ai-platform/knowledge/detail/index.vue'),
  },
  // // 知识库详情 - 子应用
  {
    meta: {
      hideInMenu: true,
      title: '知识库详情',
    },
    name: 'SubAppAIKnowledgeDetail',
    path: '/app/:appCode/ai-platform/knowledge/detail/:id',
    component: () => import('#/views/ai-platform/knowledge/detail/index.vue'),
  },
  // 知识库详情 - 子应用开发模式
  {
    meta: {
      hideInMenu: true,
      title: '知识库详情',
    },
    name: 'SubAppDevAIKnowledgeDetail',
    path: '/app-dev/:appCode/ai-platform/knowledge/detail/:id',
    component: () => import('#/views/ai-platform/knowledge/detail/index.vue'),
  },
];

export default routes;
