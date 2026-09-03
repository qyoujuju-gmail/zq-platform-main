import type { RouteRecordRaw } from 'vue-router';

const routes: RouteRecordRaw[] = [
  // 表单设计器 - 主应用
  {
    meta: {
      hideInMenu: true,
      title: '表单设计器',
      noBasicLayout: true,
    },
    name: 'FormDesignEditor',
    path: '/online-dev/form-manager/editor/:id',
    component: () =>
      import('#/views/online-dev/form-manager/editor/index.vue'),
  },
  // 表单设计器 - 子应用
  {
    meta: {
      hideInMenu: true,
      title: '表单设计器',
      noBasicLayout: true,
    },
    name: 'SubAppFormDesignEditor',
    path: '/app/:appCode/online-dev/form-manager/editor/:id',
    component: () =>
      import('#/views/online-dev/form-manager/editor/index.vue'),
  },
  // 表单设计器 - 子应用开发模式
  {
    meta: {
      hideInMenu: true,
      title: '表单设计器',
      noBasicLayout: true,
    },
    name: 'SubAppDevFormDesignEditor',
    path: '/app-dev/:appCode/online-dev/form-manager/editor/:id',
    component: () =>
      import('#/views/online-dev/form-manager/editor/index.vue'),
  },
  // 页面设计器 - 主应用
  {
    meta: {
      hideInMenu: true,
      title: '页面设计器',
      noBasicLayout: true,
    },
    name: 'PageDesignEditor',
    path: '/online-dev/page-manager/editor/:id',
    component: () =>
      import('#/views/online-dev/page-manager/editor/index.vue'),
  },
  // 页面设计器 - 子应用
  {
    meta: {
      hideInMenu: true,
      title: '页面设计器',
      noBasicLayout: true,
    },
    name: 'SubAppPageDesignEditor',
    path: '/app/:appCode/online-dev/page-manager/editor/:id',
    component: () =>
      import('#/views/online-dev/page-manager/editor/index.vue'),
  },
  // 页面设计器 - 子应用开发模式
  {
    meta: {
      hideInMenu: true,
      title: '页面设计器',
      noBasicLayout: true,
    },
    name: 'SubAppDevPageDesignEditor',
    path: '/app-dev/:appCode/online-dev/page-manager/editor/:id',
    component: () =>
      import('#/views/online-dev/page-manager/editor/index.vue'),
  },

  // ==================== 工作流模块 ====================
  // 待办列表 - 主应用
  {
    meta: {
      title: '工作台-待办',
      icon: 'lucide:clipboard-list',
    },
    name: 'WorkflowTodo',
    path: '/workflow/todo',
    component: () => import('#/views/workflow/todo/index.vue'),
  },
  // 待办列表 - 子应用
  {
    meta: {
      title: '工作台-待办',
      icon: 'lucide:clipboard-list',
    },
    name: 'SubAppWorkflowTodo',
    path: '/app/:appCode/workflow/todo',
    component: () => import('#/views/workflow/todo/index.vue'),
  },
  // 待办列表 - 子应用开发模式
  {
    meta: {
      title: '工作台-待办',
      icon: 'lucide:clipboard-list',
    },
    name: 'SubAppDevWorkflowTodo',
    path: '/app-dev/:appCode/workflow/todo',
    component: () => import('#/views/workflow/todo/index.vue'),
  },
  // 审批处理页 - 主应用
  {
    meta: {
      hideInMenu: true,
      title: '审批处理',
    },
    name: 'WorkflowApproval',
    path: '/workflow/approval/:taskId',
    component: () => import('#/views/workflow/approval/index.vue'),
  },
  // 审批处理页 - 子应用
  {
    meta: {
      hideInMenu: true,
      title: '审批处理',
    },
    name: 'SubAppWorkflowApproval',
    path: '/app/:appCode/workflow/approval/:taskId',
    component: () => import('#/views/workflow/approval/index.vue'),
  },
  // 审批处理页 - 子应用开发模式
  {
    meta: {
      hideInMenu: true,
      title: '审批处理',
    },
    name: 'SubAppDevWorkflowApproval',
    path: '/app-dev/:appCode/workflow/approval/:taskId',
    component: () => import('#/views/workflow/approval/index.vue'),
  },
  // 流程进度 - 主应用
  {
    meta: {
      hideInMenu: true,
      title: '流程进度',
    },
    name: 'WorkflowProgress',
    path: '/workflow/progress/:instanceId',
    component: () => import('#/views/workflow/progress/index.vue'),
  },
  // 流程进度 - 子应用
  {
    meta: {
      hideInMenu: true,
      title: '流程进度',
    },
    name: 'SubAppWorkflowProgress',
    path: '/app/:appCode/workflow/progress/:instanceId',
    component: () => import('#/views/workflow/progress/index.vue'),
  },
  // 流程进度 - 子应用开发模式
  {
    meta: {
      hideInMenu: true,
      title: '流程进度',
    },
    name: 'SubAppDevWorkflowProgress',
    path: '/app-dev/:appCode/workflow/progress/:instanceId',
    component: () => import('#/views/workflow/progress/index.vue'),
  },
  // 流程设计器 - 主应用
  {
    meta: {
      hideInMenu: true,
      title: '流程设计器',
      noBasicLayout: true,
    },
    name: 'WorkflowDesigner',
    path: '/workflow/designer/:id',
    component: () => import('#/views/workflow/designer/index.vue'),
  },
  // 流程设计器 - 子应用
  {
    meta: {
      hideInMenu: true,
      title: '流程设计器',
      noBasicLayout: true,
    },
    name: 'SubAppWorkflowDesigner',
    path: '/app/:appCode/workflow/designer/:id',
    component: () => import('#/views/workflow/designer/index.vue'),
  },
  // 流程设计器 - 子应用开发模式
  {
    meta: {
      hideInMenu: true,
      title: '流程设计器',
      noBasicLayout: true,
    },
    name: 'SubAppDevWorkflowDesigner',
    path: '/app-dev/:appCode/workflow/designer/:id',
    component: () => import('#/views/workflow/designer/index.vue'),
  },
];

export default routes;
