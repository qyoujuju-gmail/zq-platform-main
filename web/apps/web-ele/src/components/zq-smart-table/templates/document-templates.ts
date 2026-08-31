export interface DocumentTemplate {
  id: string
  name: string
  category: string
  icon: string
  description: string
  content: Record<string, any>
}

export interface DocTemplateCategory {
  id: string
  label: string
  icon: string
}

export const DOC_TEMPLATE_CATEGORIES: DocTemplateCategory[] = [
  { id: 'all', label: '全部模板', icon: 'FileText' },
  { id: 'work', label: '工作文档', icon: 'Briefcase' },
  { id: 'meeting', label: '会议记录', icon: 'CalendarCheck' },
  { id: 'product', label: '产品设计', icon: 'Lightbulb' },
  { id: 'knowledge', label: '知识沉淀', icon: 'BookOpen' },
  { id: 'personal', label: '个人效率', icon: 'Target' },
]

function heading(level: number, text: string) {
  return {
    type: 'heading',
    attrs: { level },
    content: [{ type: 'text', text }],
  }
}

function paragraph(text: string) {
  if (!text) return { type: 'paragraph' }
  return {
    type: 'paragraph',
    content: [{ type: 'text', text }],
  }
}

function bold(text: string) {
  return { type: 'text', text, marks: [{ type: 'bold' }] }
}

function bulletList(...items: string[]) {
  return {
    type: 'bulletList',
    content: items.map((t) => ({
      type: 'listItem',
      content: [{ type: 'paragraph', content: [{ type: 'text', text: t }] }],
    })),
  }
}

function orderedList(...items: string[]) {
  return {
    type: 'orderedList',
    content: items.map((t) => ({
      type: 'listItem',
      content: [{ type: 'paragraph', content: [{ type: 'text', text: t }] }],
    })),
  }
}

function taskList(...items: Array<{ text: string; checked?: boolean }>) {
  return {
    type: 'taskList',
    content: items.map((it) => ({
      type: 'taskItem',
      attrs: { checked: it.checked ?? false },
      content: [{ type: 'paragraph', content: [{ type: 'text', text: it.text }] }],
    })),
  }
}

function blockquote(text: string) {
  return {
    type: 'blockquote',
    content: [paragraph(text)],
  }
}

function divider() {
  return { type: 'horizontalRule' }
}

function table(headers: string[], rows: string[][]) {
  const headerRow = {
    type: 'tableRow',
    content: headers.map((h) => ({
      type: 'tableHeader',
      content: [{ type: 'paragraph', content: [bold(h)] }],
    })),
  }
  const dataRows = rows.map((row) => ({
    type: 'tableRow',
    content: row.map((cell) => ({
      type: 'tableCell',
      content: [paragraph(cell)],
    })),
  }))
  return { type: 'table', content: [headerRow, ...dataRows] }
}

export const DOCUMENT_TEMPLATES: DocumentTemplate[] = [
  // ==================== 空白文档 ====================
  {
    id: 'blank',
    name: '空白文档',
    category: 'all',
    icon: 'FilePlus',
    description: '从零开始创建',
    content: {
      type: 'doc',
      content: [paragraph('')],
    },
  },

  // ==================== 工作文档 ====================
  {
    id: 'weekly-report',
    name: '周报',
    category: 'work',
    icon: 'ScrollText',
    description: '记录本周工作与下周计划',
    content: {
      type: 'doc',
      content: [
        heading(1, '周报'),
        heading(2, '本周完成'),
        orderedList('完成 XX 功能开发与测试', '修复 XX 模块若干 Bug', '参与 XX 项目需求评审'),
        heading(2, '下周计划'),
        orderedList('推进 XX 功能上线', '完成 XX 模块性能优化', '编写 XX 技术文档'),
        heading(2, '需要协助'),
        bulletList('需要设计同学支持 XX 页面设计', '需要后端同学配合 XX 接口联调'),
        heading(2, '总结与思考'),
        paragraph(''),
      ],
    },
  },
  {
    id: 'work-plan',
    name: '工作计划',
    category: 'work',
    icon: 'CalendarDays',
    description: '制定阶段性工作计划',
    content: {
      type: 'doc',
      content: [
        heading(1, '工作计划'),
        heading(2, '目标'),
        paragraph('明确本阶段的核心目标和预期成果。'),
        heading(2, '任务分解'),
        table(
          ['任务', '负责人', '截止日期', '状态'],
          [
            ['任务一', '', '', '未开始'],
            ['任务二', '', '', '未开始'],
            ['任务三', '', '', '未开始'],
          ],
        ),
        heading(2, '里程碑'),
        bulletList('第一阶段：需求确认', '第二阶段：开发实现', '第三阶段：测试上线'),
        heading(2, '风险与应对'),
        paragraph(''),
      ],
    },
  },
  {
    id: 'project-summary',
    name: '项目总结',
    category: 'work',
    icon: 'Flag',
    description: '项目复盘与经验总结',
    content: {
      type: 'doc',
      content: [
        heading(1, '项目总结'),
        heading(2, '项目概述'),
        paragraph('简要描述项目背景、目标和范围。'),
        heading(2, '完成情况'),
        table(
          ['目标', '完成度', '说明'],
          [
            ['目标一', '100%', '按时完成'],
            ['目标二', '80%', '部分延期'],
          ],
        ),
        heading(2, '亮点与成果'),
        bulletList('成果一', '成果二'),
        heading(2, '问题与改进'),
        bulletList('问题一：原因分析及改进措施', '问题二：原因分析及改进措施'),
        heading(2, '经验教训'),
        paragraph(''),
      ],
    },
  },

  // ==================== 会议记录 ====================
  {
    id: 'meeting-notes',
    name: '会议纪要',
    category: 'meeting',
    icon: 'CalendarCheck',
    description: '记录会议要点与行动项',
    content: {
      type: 'doc',
      content: [
        heading(1, '会议纪要'),
        table(
          ['项目', '内容'],
          [
            ['会议主题', ''],
            ['会议时间', ''],
            ['参会人员', ''],
            ['会议地点', ''],
          ],
        ),
        divider(),
        heading(2, '会议议题'),
        orderedList('议题一', '议题二', '议题三'),
        heading(2, '讨论要点'),
        paragraph(''),
        heading(2, '决议事项'),
        bulletList('决议一', '决议二'),
        heading(2, '待办事项'),
        taskList(
          { text: '待办一（负责人：XX，截止：XX）' },
          { text: '待办二（负责人：XX，截止：XX）' },
          { text: '待办三（负责人：XX，截止：XX）' },
        ),
      ],
    },
  },
  {
    id: 'brainstorm',
    name: '头脑风暴',
    category: 'meeting',
    icon: 'Lightbulb',
    description: '记录创意讨论与灵感',
    content: {
      type: 'doc',
      content: [
        heading(1, '头脑风暴'),
        heading(2, '主题'),
        paragraph('本次头脑风暴的核心议题。'),
        heading(2, '背景'),
        paragraph('简述讨论背景和目标。'),
        heading(2, '创意收集'),
        bulletList('创意 1：描述...', '创意 2：描述...', '创意 3：描述...'),
        heading(2, '评估与筛选'),
        table(
          ['创意', '可行性', '影响力', '优先级'],
          [
            ['创意 1', '高', '高', 'P0'],
            ['创意 2', '中', '高', 'P1'],
          ],
        ),
        heading(2, '下一步行动'),
        taskList(
          { text: '行动一' },
          { text: '行动二' },
        ),
      ],
    },
  },

  // ==================== 产品设计 ====================
  {
    id: 'prd',
    name: '产品需求文档',
    category: 'product',
    icon: 'Rocket',
    description: 'PRD 标准模板',
    content: {
      type: 'doc',
      content: [
        heading(1, '产品需求文档 (PRD)'),
        heading(2, '1. 文档信息'),
        table(
          ['项目', '内容'],
          [
            ['产品名称', ''],
            ['版本号', 'v1.0'],
            ['作者', ''],
            ['日期', ''],
          ],
        ),
        heading(2, '2. 背景与目标'),
        heading(3, '2.1 背景'),
        paragraph('描述当前问题和业务背景。'),
        heading(3, '2.2 目标'),
        bulletList('目标一', '目标二'),
        heading(2, '3. 用户故事'),
        blockquote('作为 [角色]，我希望 [功能]，以便 [价值]。'),
        heading(2, '4. 功能需求'),
        heading(3, '4.1 功能一'),
        paragraph('详细描述功能需求、交互逻辑和边界条件。'),
        heading(3, '4.2 功能二'),
        paragraph(''),
        heading(2, '5. 非功能需求'),
        bulletList('性能要求', '安全要求', '兼容性要求'),
        heading(2, '6. 数据埋点'),
        table(
          ['事件名称', '触发条件', '参数'],
          [['', '', '']],
        ),
        heading(2, '7. 排期计划'),
        paragraph(''),
      ],
    },
  },
  {
    id: 'tech-design',
    name: '技术方案',
    category: 'product',
    icon: 'Monitor',
    description: '技术设计与架构方案',
    content: {
      type: 'doc',
      content: [
        heading(1, '技术方案'),
        heading(2, '1. 背景'),
        paragraph('描述技术需求的背景和动机。'),
        heading(2, '2. 目标'),
        bulletList('目标一', '目标二'),
        heading(2, '3. 方案设计'),
        heading(3, '3.1 整体架构'),
        paragraph('描述系统整体架构设计。'),
        heading(3, '3.2 核心流程'),
        paragraph('描述核心业务流程。'),
        heading(3, '3.3 数据模型'),
        paragraph('描述数据表结构和关系。'),
        heading(2, '4. 接口设计'),
        table(
          ['接口', '方法', '路径', '说明'],
          [['', 'GET/POST', '', '']],
        ),
        heading(2, '5. 风险评估'),
        bulletList('风险一：影响及应对措施', '风险二：影响及应对措施'),
        heading(2, '6. 排期'),
        paragraph(''),
      ],
    },
  },
  {
    id: 'api-doc',
    name: 'API 文档',
    category: 'product',
    icon: 'ScrollText',
    description: '接口文档模板',
    content: {
      type: 'doc',
      content: [
        heading(1, 'API 文档'),
        heading(2, '接口概述'),
        table(
          ['项目', '内容'],
          [
            ['接口名称', ''],
            ['请求方式', 'POST'],
            ['接口路径', '/api/v1/xxx'],
            ['Content-Type', 'application/json'],
          ],
        ),
        heading(2, '请求参数'),
        table(
          ['参数名', '类型', '必填', '说明'],
          [
            ['id', 'string', '是', '唯一标识'],
            ['name', 'string', '否', '名称'],
          ],
        ),
        heading(2, '响应参数'),
        table(
          ['参数名', '类型', '说明'],
          [
            ['code', 'number', '状态码'],
            ['message', 'string', '提示信息'],
            ['data', 'object', '业务数据'],
          ],
        ),
        heading(2, '请求示例'),
        paragraph(''),
        heading(2, '响应示例'),
        paragraph(''),
        heading(2, '错误码'),
        table(
          ['错误码', '说明'],
          [
            ['400', '参数错误'],
            ['401', '未授权'],
            ['500', '服务器错误'],
          ],
        ),
      ],
    },
  },

  // ==================== 知识沉淀 ====================
  {
    id: 'knowledge-base',
    name: '知识库文章',
    category: 'knowledge',
    icon: 'BookOpen',
    description: '结构化知识沉淀',
    content: {
      type: 'doc',
      content: [
        heading(1, '知识库文章标题'),
        blockquote('一句话摘要：简要描述本文核心内容。'),
        heading(2, '概述'),
        paragraph('介绍主题的背景和重要性。'),
        heading(2, '详细内容'),
        heading(3, '要点一'),
        paragraph(''),
        heading(3, '要点二'),
        paragraph(''),
        heading(2, '最佳实践'),
        bulletList('实践一', '实践二', '实践三'),
        heading(2, '常见问题'),
        heading(3, 'Q: 问题一？'),
        paragraph('A: 回答一。'),
        heading(3, 'Q: 问题二？'),
        paragraph('A: 回答二。'),
        heading(2, '参考资料'),
        bulletList('参考链接一', '参考链接二'),
      ],
    },
  },
  {
    id: 'troubleshoot',
    name: '故障排查手册',
    category: 'knowledge',
    icon: 'Bug',
    description: '记录故障处理流程',
    content: {
      type: 'doc',
      content: [
        heading(1, '故障排查手册'),
        heading(2, '故障概述'),
        table(
          ['项目', '内容'],
          [
            ['故障名称', ''],
            ['影响范围', ''],
            ['严重等级', 'P0 / P1 / P2'],
            ['发现时间', ''],
          ],
        ),
        heading(2, '现象描述'),
        paragraph('描述故障的具体表现。'),
        heading(2, '排查步骤'),
        orderedList('步骤一：检查...', '步骤二：确认...', '步骤三：定位...'),
        heading(2, '根因分析'),
        paragraph(''),
        heading(2, '解决方案'),
        paragraph(''),
        heading(2, '预防措施'),
        bulletList('措施一', '措施二'),
      ],
    },
  },

  // ==================== 个人效率 ====================
  {
    id: 'daily-journal',
    name: '每日日志',
    category: 'personal',
    icon: 'NotebookPen',
    description: '记录每日工作与反思',
    content: {
      type: 'doc',
      content: [
        heading(1, '每日日志'),
        heading(2, '今日完成'),
        taskList(
          { text: '任务一', checked: true },
          { text: '任务二' },
          { text: '任务三' },
        ),
        heading(2, '明日计划'),
        taskList(
          { text: '计划一' },
          { text: '计划二' },
        ),
        heading(2, '遇到的问题'),
        paragraph(''),
        heading(2, '今日收获'),
        paragraph(''),
      ],
    },
  },
  {
    id: 'reading-notes',
    name: '读书笔记',
    category: 'personal',
    icon: 'BookOpen',
    description: '记录阅读心得与摘要',
    content: {
      type: 'doc',
      content: [
        heading(1, '读书笔记'),
        table(
          ['项目', '内容'],
          [
            ['书名', ''],
            ['作者', ''],
            ['阅读日期', ''],
            ['推荐指数', '★★★★☆'],
          ],
        ),
        heading(2, '内容摘要'),
        paragraph('用自己的话概括本书的核心观点。'),
        heading(2, '精彩摘录'),
        blockquote('摘录一'),
        blockquote('摘录二'),
        heading(2, '个人感悟'),
        paragraph(''),
        heading(2, '行动计划'),
        taskList(
          { text: '将 XX 理念应用到工作中' },
          { text: '深入学习 XX 相关内容' },
        ),
      ],
    },
  },
  {
    id: 'goal-planning',
    name: '目标规划',
    category: 'personal',
    icon: 'Target',
    description: '制定个人目标与行动计划',
    content: {
      type: 'doc',
      content: [
        heading(1, '目标规划'),
        heading(2, '愿景'),
        paragraph('描述你的长期愿景。'),
        heading(2, '目标分解'),
        table(
          ['目标', '关键结果', '截止日期', '状态'],
          [
            ['目标一', 'KR1: ...', '', '进行中'],
            ['目标二', 'KR1: ...', '', '未开始'],
          ],
        ),
        heading(2, '行动计划'),
        heading(3, '短期（本月）'),
        taskList(
          { text: '行动一' },
          { text: '行动二' },
        ),
        heading(3, '中期（本季度）'),
        taskList(
          { text: '行动一' },
          { text: '行动二' },
        ),
        heading(2, '回顾与调整'),
        paragraph('定期回顾目标进展，及时调整策略。'),
      ],
    },
  },
]
