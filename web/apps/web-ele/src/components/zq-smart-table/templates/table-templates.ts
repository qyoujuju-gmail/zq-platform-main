import { FieldType } from '#/types/zq-smart-table/field'
import { ViewType } from '#/types/zq-smart-table/table'

export interface TemplateFieldDef {
  name: string
  type: FieldType
  width?: number
  options?: Array<{ label: string; color: string }>
  multiple?: boolean
  currencySymbol?: '¥' | '$' | '€' | '£' | '₩'
  dateFormat?: string
  includeTime?: boolean
  maxRating?: number
}

export interface TableTemplate {
  id: string
  name: string
  category: string
  icon: string
  description: string
  fields: TemplateFieldDef[]
  viewType: ViewType
  viewName?: string
  kanbanFieldName?: string
  sampleData?: Array<Record<string, any>>
}

export interface TemplateCategory {
  id: string
  label: string
  icon: string
}

export const TEMPLATE_CATEGORIES: TemplateCategory[] = [
  { id: 'all', label: '全部模板', icon: 'ClipboardList' },
  { id: 'project', label: '项目管理', icon: 'BarChart2' },
  { id: 'sales', label: '销售运营', icon: 'Coins' },
  { id: 'hr', label: '人事行政', icon: 'Users' },
  { id: 'product', label: '产品研发', icon: 'Rocket' },
  { id: 'office', label: '日常办公', icon: 'NotebookPen' },
]

const STATUS_COLORS = ['#4e83fd', '#ff991f', '#36b37e', '#f54a45', '#8777d9']
const PRIORITY_COLORS = ['#f54a45', '#ff991f', '#36b37e', '#8777d9']

let _templates: TableTemplate[] | null = null

export function getTableTemplates(): TableTemplate[] {
  if (_templates) return _templates
  _templates = [
  // ==================== 空白表格 ====================
  {
    id: 'blank',
    name: '空白表格',
    category: 'all',
    icon: 'FilePlus',
    description: '从零开始创建',
    fields: [
      { name: '标题', type: FieldType.Text, width: 200 },
    ],
    viewType: ViewType.Grid,
  },

  // ==================== 项目管理 ====================
  {
    id: 'project-plan',
    name: '项目计划',
    category: 'project',
    icon: 'CalendarDays',
    description: '管理项目任务、进度和里程碑',
    fields: [
      { name: '任务名称', type: FieldType.Text, width: 220 },
      {
        name: '状态', type: FieldType.SingleSelect, width: 120,
        options: [
          { label: '未开始', color: STATUS_COLORS[0]! },
          { label: '进行中', color: STATUS_COLORS[1]! },
          { label: '已完成', color: STATUS_COLORS[2]! },
          { label: '已延期', color: STATUS_COLORS[3]! },
        ],
      },
      {
        name: '优先级', type: FieldType.SingleSelect, width: 100,
        options: [
          { label: '紧急', color: PRIORITY_COLORS[0]! },
          { label: '高', color: PRIORITY_COLORS[1]! },
          { label: '中', color: PRIORITY_COLORS[2]! },
          { label: '低', color: PRIORITY_COLORS[3]! },
        ],
      },
      { name: '负责人', type: FieldType.User, width: 120 },
      { name: '截止日期', type: FieldType.Date, width: 130 },
      { name: '进度', type: FieldType.Progress, width: 150 },
    ],
    viewType: ViewType.Grid,
    sampleData: [
      { '任务名称': '需求分析与评审', '状态': '已完成', '优先级': '紧急', '截止日期': '2026-04-05', '进度': 100 },
      { '任务名称': 'UI 设计稿输出', '状态': '已完成', '优先级': '高', '截止日期': '2026-04-10', '进度': 100 },
      { '任务名称': '后端接口开发', '状态': '进行中', '优先级': '紧急', '截止日期': '2026-04-18', '进度': 65 },
      { '任务名称': '前端页面开发', '状态': '进行中', '优先级': '高', '截止日期': '2026-04-20', '进度': 40 },
      { '任务名称': '联调测试', '状态': '未开始', '优先级': '中', '截止日期': '2026-04-25', '进度': 0 },
      { '任务名称': '部署上线', '状态': '未开始', '优先级': '高', '截止日期': '2026-04-30', '进度': 0 },
    ],
  },
  {
    id: 'task-kanban',
    name: '任务看板',
    category: 'project',
    icon: 'Pin',
    description: '用看板视图管理任务流转',
    fields: [
      { name: '任务', type: FieldType.Text, width: 220 },
      {
        name: '阶段', type: FieldType.SingleSelect, width: 120,
        options: [
          { label: '待处理', color: STATUS_COLORS[0]! },
          { label: '进行中', color: STATUS_COLORS[1]! },
          { label: '测试中', color: '#00b8d9' },
          { label: '已完成', color: STATUS_COLORS[2]! },
        ],
      },
      {
        name: '优先级', type: FieldType.SingleSelect, width: 100,
        options: [
          { label: 'P0', color: PRIORITY_COLORS[0]! },
          { label: 'P1', color: PRIORITY_COLORS[1]! },
          { label: 'P2', color: PRIORITY_COLORS[2]! },
          { label: 'P3', color: PRIORITY_COLORS[3]! },
        ],
      },
      { name: '负责人', type: FieldType.User, width: 120 },
      { name: '截止日期', type: FieldType.Date, width: 130 },
    ],
    viewType: ViewType.Kanban,
    kanbanFieldName: '阶段',
    sampleData: [
      { '任务': '修复登录页样式错位', '阶段': '已完成', '优先级': 'P1', '截止日期': '2026-04-02' },
      { '任务': '优化首页加载速度', '阶段': '测试中', '优先级': 'P0', '截止日期': '2026-04-08' },
      { '任务': '实现消息通知功能', '阶段': '进行中', '优先级': 'P1', '截止日期': '2026-04-12' },
      { '任务': '重构用户权限模块', '阶段': '进行中', '优先级': 'P0', '截止日期': '2026-04-15' },
      { '任务': '添加数据导出功能', '阶段': '待处理', '优先级': 'P2', '截止日期': '2026-04-20' },
      { '任务': '编写单元测试', '阶段': '待处理', '优先级': 'P3', '截止日期': '2026-04-25' },
      { '任务': '国际化支持', '阶段': '待处理', '优先级': 'P2', '截止日期': '2026-04-22' },
    ],
  },
  {
    id: 'milestone',
    name: '里程碑追踪',
    category: 'project',
    icon: 'Flag',
    description: '跟踪项目关键里程碑节点',
    fields: [
      { name: '里程碑名称', type: FieldType.Text, width: 200 },
      {
        name: '状态', type: FieldType.SingleSelect, width: 120,
        options: [
          { label: '规划中', color: STATUS_COLORS[0]! },
          { label: '进行中', color: STATUS_COLORS[1]! },
          { label: '已达成', color: STATUS_COLORS[2]! },
          { label: '已延期', color: STATUS_COLORS[3]! },
        ],
      },
      { name: '计划日期', type: FieldType.Date, width: 130 },
      { name: '实际日期', type: FieldType.Date, width: 130 },
      { name: '负责人', type: FieldType.User, width: 120 },
      { name: '备注', type: FieldType.Text, width: 200 },
    ],
    viewType: ViewType.Grid,
    sampleData: [
      { '里程碑名称': '项目启动', '状态': '已达成', '计划日期': '2026-03-01', '实际日期': '2026-03-01', '备注': '项目正式立项' },
      { '里程碑名称': '需求冻结', '状态': '已达成', '计划日期': '2026-03-15', '实际日期': '2026-03-17', '备注': '延期2天，新增3个需求' },
      { '里程碑名称': '设计评审通过', '状态': '进行中', '计划日期': '2026-04-01', '备注': '等待UI终稿确认' },
      { '里程碑名称': 'Alpha 版本发布', '状态': '规划中', '计划日期': '2026-04-20', '备注': '内部测试版本' },
      { '里程碑名称': 'Beta 版本发布', '状态': '规划中', '计划日期': '2026-05-10', '备注': '公开测试版本' },
      { '里程碑名称': '正式上线', '状态': '规划中', '计划日期': '2026-05-30', '备注': '全量发布' },
    ],
  },

  // ==================== 销售运营 ====================
  {
    id: 'crm',
    name: '客户管理',
    category: 'sales',
    icon: 'HeartHandshake',
    description: '管理客户信息与跟进记录',
    fields: [
      { name: '客户名称', type: FieldType.Text, width: 180 },
      { name: '联系人', type: FieldType.Text, width: 120 },
      { name: '手机号', type: FieldType.Phone, width: 140 },
      { name: '邮箱', type: FieldType.Email, width: 180 },
      {
        name: '客户阶段', type: FieldType.SingleSelect, width: 120,
        options: [
          { label: '潜在客户', color: STATUS_COLORS[0]! },
          { label: '意向客户', color: STATUS_COLORS[1]! },
          { label: '商务谈判', color: '#00b8d9' },
          { label: '已成交', color: STATUS_COLORS[2]! },
          { label: '已流失', color: STATUS_COLORS[3]! },
        ],
      },
      { name: '预计金额', type: FieldType.Currency, width: 130, currencySymbol: '¥' },
      { name: '跟进人', type: FieldType.User, width: 120 },
    ],
    viewType: ViewType.Grid,
    sampleData: [
      { '客户名称': '星辰科技有限公司', '联系人': '张明', '手机号': '13800138001', '邮箱': 'zhangming@xctech.com', '客户阶段': '已成交', '预计金额': 580000 },
      { '客户名称': '蓝海网络集团', '联系人': '李娜', '手机号': '13900139002', '邮箱': 'lina@bluesea.cn', '客户阶段': '商务谈判', '预计金额': 320000 },
      { '客户名称': '云端数据服务', '联系人': '王强', '手机号': '13700137003', '邮箱': 'wangqiang@clouddata.io', '客户阶段': '意向客户', '预计金额': 150000 },
      { '客户名称': '绿叶生物科技', '联系人': '赵丽', '手机号': '13600136004', '邮箱': 'zhaoli@greenleaf.com', '客户阶段': '潜在客户', '预计金额': 200000 },
      { '客户名称': '鼎盛传媒', '联系人': '陈浩', '手机号': '13500135005', '邮箱': 'chenhao@dsmedia.cn', '客户阶段': '已流失', '预计金额': 90000 },
    ],
  },
  {
    id: 'sales-funnel',
    name: '销售漏斗',
    category: 'sales',
    icon: 'TrendingUp',
    description: '管理销售商机与转化流程',
    fields: [
      { name: '商机名称', type: FieldType.Text, width: 200 },
      { name: '客户', type: FieldType.Text, width: 150 },
      {
        name: '阶段', type: FieldType.SingleSelect, width: 120,
        options: [
          { label: '初步接触', color: STATUS_COLORS[0]! },
          { label: '需求确认', color: STATUS_COLORS[1]! },
          { label: '方案报价', color: '#00b8d9' },
          { label: '合同签订', color: STATUS_COLORS[2]! },
          { label: '已关闭', color: STATUS_COLORS[3]! },
        ],
      },
      { name: '金额', type: FieldType.Currency, width: 130, currencySymbol: '¥' },
      { name: '预计成交日', type: FieldType.Date, width: 130 },
      { name: '负责人', type: FieldType.User, width: 120 },
    ],
    viewType: ViewType.Kanban,
    kanbanFieldName: '阶段',
    sampleData: [
      { '商机名称': 'ERP系统升级项目', '客户': '星辰科技', '阶段': '合同签订', '金额': 450000, '预计成交日': '2026-04-10' },
      { '商机名称': '数据中台建设', '客户': '蓝海网络', '阶段': '方案报价', '金额': 680000, '预计成交日': '2026-04-25' },
      { '商机名称': 'CRM系统采购', '客户': '云端数据', '阶段': '需求确认', '金额': 220000, '预计成交日': '2026-05-15' },
      { '商机名称': '官网改版', '客户': '绿叶生物', '阶段': '初步接触', '金额': 85000, '预计成交日': '2026-05-30' },
      { '商机名称': '移动端App开发', '客户': '鼎盛传媒', '阶段': '已关闭', '金额': 350000, '预计成交日': '2026-03-20' },
      { '商机名称': '智能客服系统', '客户': '星辰科技', '阶段': '需求确认', '金额': 180000, '预计成交日': '2026-05-20' },
    ],
  },

  // ==================== 人事行政 ====================
  {
    id: 'recruitment',
    name: '人员招聘',
    category: 'hr',
    icon: 'Briefcase',
    description: '追踪招聘流程与候选人状态',
    fields: [
      { name: '职位', type: FieldType.Text, width: 180 },
      { name: '候选人', type: FieldType.Text, width: 130 },
      {
        name: '状态', type: FieldType.SingleSelect, width: 120,
        options: [
          { label: '简历筛选', color: STATUS_COLORS[0]! },
          { label: '面试中', color: STATUS_COLORS[1]! },
          { label: '已录用', color: STATUS_COLORS[2]! },
          { label: '已淘汰', color: STATUS_COLORS[3]! },
        ],
      },
      { name: '面试官', type: FieldType.User, width: 120 },
      { name: '面试日期', type: FieldType.Date, width: 130 },
      { name: '评价', type: FieldType.Rating, width: 140, maxRating: 5 },
      { name: '手机号', type: FieldType.Phone, width: 140 },
    ],
    viewType: ViewType.Grid,
    sampleData: [
      { '职位': '高级前端工程师', '候选人': '刘洋', '状态': '已录用', '面试日期': '2026-03-20', '评价': 5, '手机号': '13811138001' },
      { '职位': '高级前端工程师', '候选人': '周婷', '状态': '面试中', '面试日期': '2026-04-02', '评价': 4, '手机号': '13922239002' },
      { '职位': '产品经理', '候选人': '吴磊', '状态': '面试中', '面试日期': '2026-04-05', '评价': 3, '手机号': '13733337003' },
      { '职位': '后端工程师', '候选人': '孙悦', '状态': '简历筛选', '面试日期': '2026-04-10', '手机号': '13644436004' },
      { '职位': 'UI 设计师', '候选人': '郑凯', '状态': '已淘汰', '面试日期': '2026-03-15', '评价': 2, '手机号': '13555535005' },
      { '职位': '测试工程师', '候选人': '黄蕾', '状态': '简历筛选', '手机号': '13466634006' },
    ],
  },
  {
    id: 'employee-roster',
    name: '员工花名册',
    category: 'hr',
    icon: 'IdCard',
    description: '统一管理员工基本信息',
    fields: [
      { name: '姓名', type: FieldType.Text, width: 120 },
      { name: '部门', type: FieldType.Department, width: 150 },
      { name: '职位', type: FieldType.Text, width: 140 },
      { name: '入职日期', type: FieldType.Date, width: 130 },
      { name: '手机号', type: FieldType.Phone, width: 140 },
      { name: '邮箱', type: FieldType.Email, width: 180 },
      { name: '地区', type: FieldType.Region, width: 180 },
    ],
    viewType: ViewType.Grid,
    sampleData: [
      { '姓名': '张伟', '职位': '技术总监', '入职日期': '2022-03-15', '手机号': '13800001001', '邮箱': 'zhangwei@company.com' },
      { '姓名': '李芳', '职位': '产品经理', '入职日期': '2023-06-01', '手机号': '13900002002', '邮箱': 'lifang@company.com' },
      { '姓名': '王磊', '职位': '高级前端工程师', '入职日期': '2023-09-12', '手机号': '13700003003', '邮箱': 'wanglei@company.com' },
      { '姓名': '赵敏', '职位': 'UI 设计师', '入职日期': '2024-01-08', '手机号': '13600004004', '邮箱': 'zhaomin@company.com' },
      { '姓名': '陈杰', '职位': '后端工程师', '入职日期': '2024-07-20', '手机号': '13500005005', '邮箱': 'chenjie@company.com' },
      { '姓名': '孙莉', '职位': '人事专员', '入职日期': '2025-02-10', '手机号': '13400006006', '邮箱': 'sunli@company.com' },
    ],
  },

  // ==================== 产品研发 ====================
  {
    id: 'requirement-pool',
    name: '需求池',
    category: 'product',
    icon: 'Lightbulb',
    description: '收集和管理产品需求',
    fields: [
      { name: '需求名称', type: FieldType.Text, width: 220 },
      {
        name: '优先级', type: FieldType.SingleSelect, width: 100,
        options: [
          { label: '紧急', color: PRIORITY_COLORS[0]! },
          { label: '高', color: PRIORITY_COLORS[1]! },
          { label: '中', color: PRIORITY_COLORS[2]! },
          { label: '低', color: PRIORITY_COLORS[3]! },
        ],
      },
      {
        name: '状态', type: FieldType.SingleSelect, width: 120,
        options: [
          { label: '待评审', color: STATUS_COLORS[0]! },
          { label: '已排期', color: STATUS_COLORS[1]! },
          { label: '开发中', color: '#00b8d9' },
          { label: '已上线', color: STATUS_COLORS[2]! },
          { label: '已拒绝', color: STATUS_COLORS[3]! },
        ],
      },
      { name: '负责人', type: FieldType.User, width: 120 },
      { name: '截止日期', type: FieldType.Date, width: 130 },
      { name: '描述', type: FieldType.RichText, width: 250 },
    ],
    viewType: ViewType.Grid,
    sampleData: [
      { '需求名称': '支持深色模式', '优先级': '高', '状态': '已上线', '截止日期': '2026-03-20', '描述': '全局支持 dark/light 主题切换' },
      { '需求名称': '数据导出为 Excel', '优先级': '紧急', '状态': '开发中', '截止日期': '2026-04-10', '描述': '支持将表格数据导出为 .xlsx 格式' },
      { '需求名称': '多语言国际化', '优先级': '高', '状态': '开发中', '截止日期': '2026-04-15', '描述': '支持中文、英文、繁体中文' },
      { '需求名称': '移动端适配', '优先级': '中', '状态': '已排期', '截止日期': '2026-05-01', '描述': '响应式布局适配手机和平板' },
      { '需求名称': '批量操作功能', '优先级': '中', '状态': '待评审', '截止日期': '2026-05-15', '描述': '支持批量删除、批量修改状态' },
      { '需求名称': '自定义仪表盘', '优先级': '低', '状态': '待评审', '截止日期': '2026-06-01', '描述': '用户可自定义首页仪表盘布局' },
    ],
  },
  {
    id: 'bug-tracker',
    name: 'Bug 追踪',
    category: 'product',
    icon: 'Bug',
    description: '记录和追踪软件缺陷',
    fields: [
      { name: '标题', type: FieldType.Text, width: 220 },
      {
        name: '严重程度', type: FieldType.SingleSelect, width: 120,
        options: [
          { label: '致命', color: '#f54a45' },
          { label: '严重', color: '#ff991f' },
          { label: '一般', color: '#4e83fd' },
          { label: '轻微', color: '#36b37e' },
        ],
      },
      {
        name: '状态', type: FieldType.SingleSelect, width: 120,
        options: [
          { label: '待修复', color: STATUS_COLORS[0]! },
          { label: '修复中', color: STATUS_COLORS[1]! },
          { label: '已修复', color: STATUS_COLORS[2]! },
          { label: '已关闭', color: STATUS_COLORS[3]! },
        ],
      },
      { name: '指派给', type: FieldType.User, width: 120 },
      { name: '提交日期', type: FieldType.Date, width: 130 },
      { name: '复现步骤', type: FieldType.RichText, width: 250 },
    ],
    viewType: ViewType.Grid,
    sampleData: [
      { '标题': '登录页面在 Safari 下白屏', '严重程度': '致命', '状态': '已修复', '提交日期': '2026-03-18', '复现步骤': '使用 Safari 16 打开登录页，输入账号密码后页面白屏' },
      { '标题': '表格排序后分页数据错乱', '严重程度': '严重', '状态': '修复中', '提交日期': '2026-03-25', '复现步骤': '点击表头排序后切换到第2页，数据与第1页重复' },
      { '标题': '导出文件名包含特殊字符时失败', '严重程度': '一般', '状态': '待修复', '提交日期': '2026-03-28', '复现步骤': '将表格命名为 "测试/数据" 后点击导出' },
      { '标题': '头像上传后不刷新', '严重程度': '轻微', '状态': '待修复', '提交日期': '2026-04-01', '复现步骤': '个人设置中上传新头像，页面不自动刷新显示' },
      { '标题': '深色模式下弹窗背景色异常', '严重程度': '一般', '状态': '已关闭', '提交日期': '2026-03-10', '复现步骤': '切换到深色模式，打开任意弹窗，背景色为白色' },
    ],
  },

  // ==================== 日常办公 ====================
  {
    id: 'meeting-notes',
    name: '会议记录',
    category: 'office',
    icon: 'CalendarCheck',
    description: '记录会议要点与待办事项',
    fields: [
      { name: '会议主题', type: FieldType.Text, width: 200 },
      { name: '会议日期', type: FieldType.Date, width: 130, includeTime: true },
      { name: '参会人', type: FieldType.User, width: 160, multiple: true },
      { name: '会议纪要', type: FieldType.RichText, width: 280 },
      { name: '待办事项', type: FieldType.Text, width: 200 },
    ],
    viewType: ViewType.Grid,
    sampleData: [
      { '会议主题': 'Q2 产品规划评审', '会议日期': '2026-04-01 10:00', '会议纪要': '确定Q2核心功能：数据导出、权限管理、移动端适配', '待办事项': '产品组输出PRD，4月5日前完成' },
      { '会议主题': '技术方案讨论会', '会议日期': '2026-04-03 14:00', '会议纪要': '决定采用微服务架构重构用户模块', '待办事项': '后端组出技术方案文档' },
      { '会议主题': '周一站会', '会议日期': '2026-04-07 09:30', '会议纪要': '各组同步本周计划，无阻塞问题', '待办事项': '各组按计划推进' },
      { '会议主题': '客户需求对接', '会议日期': '2026-04-08 15:00', '会议纪要': '客户提出新增报表定制功能需求', '待办事项': '产品评估可行性，本周五反馈' },
    ],
  },
  {
    id: 'okr',
    name: 'OKR 管理',
    category: 'office',
    icon: 'Target',
    description: '设定目标与关键结果',
    fields: [
      { name: '目标', type: FieldType.Text, width: 220 },
      { name: '关键结果', type: FieldType.Text, width: 220 },
      { name: '负责人', type: FieldType.User, width: 120 },
      { name: '进度', type: FieldType.Progress, width: 150 },
      {
        name: '季度', type: FieldType.SingleSelect, width: 100,
        options: [
          { label: 'Q1', color: '#4e83fd' },
          { label: 'Q2', color: '#36b37e' },
          { label: 'Q3', color: '#ff991f' },
          { label: 'Q4', color: '#8777d9' },
        ],
      },
      {
        name: '状态', type: FieldType.SingleSelect, width: 100,
        options: [
          { label: '进行中', color: STATUS_COLORS[1]! },
          { label: '已完成', color: STATUS_COLORS[2]! },
          { label: '已放弃', color: STATUS_COLORS[3]! },
        ],
      },
    ],
    viewType: ViewType.Grid,
    sampleData: [
      { '目标': '提升产品用户体验', '关键结果': '用户满意度评分达到 4.5 分以上', '进度': 80, '季度': 'Q2', '状态': '进行中' },
      { '目标': '提升产品用户体验', '关键结果': '页面平均加载时间降至 1.5s 以内', '进度': 60, '季度': 'Q2', '状态': '进行中' },
      { '目标': '扩大市场份额', '关键结果': '新增企业客户 50 家', '进度': 35, '季度': 'Q2', '状态': '进行中' },
      { '目标': '扩大市场份额', '关键结果': '月活跃用户增长 30%', '进度': 20, '季度': 'Q2', '状态': '进行中' },
      { '目标': '完善基础设施', '关键结果': '核心服务可用性达到 99.9%', '进度': 100, '季度': 'Q1', '状态': '已完成' },
      { '目标': '完善基础设施', '关键结果': '自动化测试覆盖率达到 80%', '进度': 100, '季度': 'Q1', '状态': '已完成' },
    ],
  },
  {
    id: 'weekly-report',
    name: '周报',
    category: 'office',
    icon: 'ScrollText',
    description: '团队周报汇总',
    fields: [
      { name: '本周完成', type: FieldType.RichText, width: 250 },
      { name: '下周计划', type: FieldType.RichText, width: 250 },
      { name: '需要协助', type: FieldType.Text, width: 200 },
      { name: '日期', type: FieldType.Date, width: 130 },
      { name: '提交人', type: FieldType.User, width: 120 },
    ],
    viewType: ViewType.Grid,
    sampleData: [
      { '本周完成': '完成用户模块重构，修复5个线上Bug', '下周计划': '开始权限管理模块开发', '需要协助': '需要设计稿支持', '日期': '2026-03-28' },
      { '本周完成': '输出Q2产品规划文档，完成竞品分析', '下周计划': '启动数据导出功能PRD', '需要协助': '无', '日期': '2026-03-28' },
      { '本周完成': '完成首页UI改版设计', '下周计划': '设计权限管理页面', '需要协助': '需要产品确认交互细节', '日期': '2026-03-28' },
    ],
  },
  {
    id: 'asset-mgmt',
    name: '资产管理',
    category: 'office',
    icon: 'Monitor',
    description: '登记和管理公司资产',
    fields: [
      { name: '资产名称', type: FieldType.Text, width: 180 },
      {
        name: '类型', type: FieldType.SingleSelect, width: 120,
        options: [
          { label: '电脑', color: '#4e83fd' },
          { label: '显示器', color: '#36b37e' },
          { label: '手机', color: '#ff991f' },
          { label: '其他', color: '#8777d9' },
        ],
      },
      {
        name: '状态', type: FieldType.SingleSelect, width: 100,
        options: [
          { label: '在用', color: '#36b37e' },
          { label: '闲置', color: '#ff991f' },
          { label: '报废', color: '#f54a45' },
        ],
      },
      { name: '使用人', type: FieldType.User, width: 120 },
      { name: '购入日期', type: FieldType.Date, width: 130 },
      { name: '编号', type: FieldType.AutoNumber, width: 100 },
    ],
    viewType: ViewType.Grid,
    sampleData: [
      { '资产名称': 'MacBook Pro 16" M3', '类型': '电脑', '状态': '在用', '购入日期': '2025-06-15' },
      { '资产名称': 'Dell U2723QE 4K 显示器', '类型': '显示器', '状态': '在用', '购入日期': '2025-06-15' },
      { '资产名称': 'ThinkPad X1 Carbon', '类型': '电脑', '状态': '在用', '购入日期': '2024-12-01' },
      { '资产名称': 'iPhone 16 Pro', '类型': '手机', '状态': '在用', '购入日期': '2025-09-20' },
      { '资产名称': 'MacBook Air M2', '类型': '电脑', '状态': '闲置', '购入日期': '2023-08-10' },
      { '资产名称': 'Dell P2422H 显示器', '类型': '显示器', '状态': '报废', '购入日期': '2021-03-05' },
    ],
  },
  ]
  return _templates
}
