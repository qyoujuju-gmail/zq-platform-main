import { composeCustomBlockScriptDocument } from './customBlockScriptDocument';
import {
  FD_FIELD_ADVANCED_TYPES,
  FD_FIELD_BASIC_TYPES,
  FD_FIELD_LAYOUT_TYPES,
} from './fdFieldTypes';

/** 插入编辑器用的 fd-field 骨架 */
export function getFdFieldSkeleton(type = 'input'): string {
  return `<fd-field type="${type}" field="field_name" label="字段标签" props='{}' />`;
}

/** 声明式表单区块完整示例 */
export function getFdFieldDeclarativeDemoDocument(): string {
  return composeCustomBlockScriptDocument({
    templateHtml: `<div class="fd-demo-header mb-3">
  <h4>{{ model.name || '学生信息' }}</h4>
  <p class="text-secondary">学号：{{ model.student_no || '—' }}</p>
</div>

<fd-field type="grid" props='{"gutter":16}'>
  <fd-col span="12">
    <fd-field type="input" field="name" label="姓名" props='{"clearable":true,"placeholder":"请输入姓名"}' />
  </fd-col>
  <fd-col span="12">
    <fd-field type="select" field="gender" label="性别" props='{"clearable":true,"placeholder":"请选择"}' options='[{"label":"男","value":"男"},{"label":"女","value":"女"}]' />
  </fd-col>
</fd-field>

<fd-field type="sub-table" field="score" label="成绩" props='{"displayMode":"table"}'>
  <fd-field type="input" field="course_no" label="课程号" props='{}' />
  <fd-field type="input-number" field="score" label="分数" props='{"min":0,"max":100}' />
</fd-field>`,
    mountedScript: `// fd-field 组件由 PreviewItem 渲染，可直接读写 model
console.log('声明式区块已挂载', model.name);`,
  });
}

export const FD_FIELD_TYPE_GROUPS = [
  { key: 'basic', types: [...FD_FIELD_BASIC_TYPES] },
  { key: 'advanced', types: [...FD_FIELD_ADVANCED_TYPES] },
  { key: 'layout', types: [...FD_FIELD_LAYOUT_TYPES] },
] as const;
