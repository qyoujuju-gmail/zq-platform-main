// @vitest-environment happy-dom
import { describe, expect, it } from 'vitest';

import { hasFdFieldTags } from '../fdFieldTypes';
import {
  buildFormItemSchemaFromFdField,
  collectSchemasFromTemplateNodes,
  interpolateScriptTemplateNodes,
  parseScriptTemplate,
  parseScriptTemplateStructure,
  normalizeGridGutter,
  normalizeGridRowGap,
} from '../parseScriptTemplate';

describe('parseScriptTemplate', () => {
  it('detects fd-field tags', () => {
    expect(hasFdFieldTags('<fd-field type="input" field="a" />')).toBe(true);
    expect(hasFdFieldTags('<fd-icon icon="lucide:user"></fd-icon>')).toBe(true);
    expect(hasFdFieldTags('<div>plain</div>')).toBe(false);
  });

  it('parses fd-icon nodes', () => {
    const { nodes, errors } = parseScriptTemplateStructure(
      '<div class="header"><fd-icon icon="lucide:graduation-cap" class="size-8"></fd-icon><h1>Title</h1></div>',
    );
    expect(errors).toEqual([]);
    expect(nodes).toHaveLength(1);
    expect(nodes[0]?.kind).toBe('wrapper');
    if (nodes[0]?.kind === 'wrapper') {
      expect(nodes[0].children[0]?.kind).toBe('icon');
      if (nodes[0].children[0]?.kind === 'icon') {
        expect(nodes[0].children[0].icon).toBe('lucide:graduation-cap');
        expect(nodes[0].children[0].className).toBe('size-8');
      }
    }
  });

  it('parses standalone fd-icon template', () => {
    const { nodes, errors } = parseScriptTemplateStructure(
      '<fd-icon icon="user" size="20" color="#409eff"></fd-icon>',
    );
    expect(errors).toEqual([]);
    expect(nodes).toHaveLength(1);
    expect(nodes[0]?.kind).toBe('icon');
    if (nodes[0]?.kind === 'icon') {
      expect(nodes[0].icon).toBe('user');
      expect(nodes[0].size).toBe('20');
      expect(nodes[0].color).toBe('#409eff');
    }
  });

  it('reports fd-icon nested inside fd-col', () => {
    const html = `
      <fd-field type="grid" gutter="16">
        <fd-col span="12">
          <fd-icon icon="lucide:user"></fd-icon>
          <fd-field type="input" field="name" label="姓名" props='{}'></fd-field>
        </fd-col>
      </fd-field>
    `;
    const { errors } = parseScriptTemplateStructure(html);
    expect(errors.some((e) => e.includes('fd-icon 不能嵌套'))).toBe(true);
  });

  it('skips fd-icon node when icon attribute is empty', () => {
    const { nodes, errors } = parseScriptTemplateStructure(
      '<fd-icon class="size-4"></fd-icon>',
    );
    expect(errors.some((e) => e.includes('fd-icon 缺少 icon'))).toBe(true);
    expect(nodes).toHaveLength(0);
  });

  it('parses multiple sibling self-closing fd-field tags', () => {
    const { nodes, errors } = parseScriptTemplateStructure(
      '<fd-field type="input" field="a" /><fd-field type="input" field="b" />',
    );
    expect(errors).toEqual([]);
    expect(nodes).toHaveLength(2);
    expect(nodes.every((n) => n.kind === 'field')).toBe(true);
    if (nodes[0]?.kind === 'field' && nodes[1]?.kind === 'field') {
      expect(nodes[0].schema.field).toBe('a');
      expect(nodes[1].schema.field).toBe('b');
    }
  });

  it('parses boolean html attributes on fd-field', () => {
    const { nodes, errors } = parseScriptTemplateStructure(
      '<fd-field type="input" field="x" is-hidden hide-label="false" />',
    );
    expect(errors).toEqual([]);
    if (nodes[0]?.kind === 'field') {
      expect(nodes[0].schema.isHidden).toBe(true);
      expect(nodes[0].schema.hideLabel).toBe(false);
    }
  });

  it('parses label-position as fd-field attribute', () => {
    const { nodes, errors } = parseScriptTemplateStructure(
      '<fd-field type="date" field="birth_date" label="出生日期" label-position="top" props=\'{"placeholder":"选择日期"}\'></fd-field>',
    );
    expect(errors).toEqual([]);
    if (nodes[0]?.kind === 'field') {
      expect(nodes[0].schema.labelPosition).toBe('top');
      expect(nodes[0].schema.props.labelPosition).toBeUndefined();
    }
  });

  it('hoists labelPosition from props to schema top level', () => {
    const { nodes, errors } = parseScriptTemplateStructure(
      '<fd-field type="date" field="birth_date" label="出生日期" props=\'{"placeholder":"选择日期","labelPosition":"top"}\'></fd-field>',
    );
    expect(errors).toEqual([]);
    if (nodes[0]?.kind === 'field') {
      expect(nodes[0].schema.labelPosition).toBe('top');
      expect(nodes[0].schema.props.placeholder).toBe('选择日期');
      expect(nodes[0].schema.props.labelPosition).toBeUndefined();
    }
  });

  it('parses leaf fd-field', () => {
    const { nodes, errors } = parseScriptTemplateStructure(
      '<fd-field type="input" field="name" label="姓名" props=\'{"clearable":true}\' />',
    );
    expect(errors).toEqual([]);
    expect(nodes).toHaveLength(1);
    expect(nodes[0]?.kind).toBe('field');
    if (nodes[0]?.kind === 'field') {
      expect(nodes[0].schema.type).toBe('input');
      expect(nodes[0].schema.field).toBe('name');
      expect(nodes[0].schema.props.clearable).toBe(true);
    }
  });

  it('parses rules attribute on fd-field', () => {
    const { nodes, errors } = parseScriptTemplateStructure(
      '<fd-field type="input" field="student_no" label="学号" rules=\'[{"required":true,"message":"请输入学号"}]\'></fd-field>',
    );
    expect(errors).toEqual([]);
    if (nodes[0]?.kind === 'field') {
      expect(nodes[0].schema.rules).toEqual([
        { required: true, message: '请输入学号' },
      ]);
    }
  });

  it('parses grid with fd-col children', () => {
    const html = `
      <fd-field type="grid" props='{"gutter":16}'>
        <fd-col span="12">
          <fd-field type="input" field="a" label="A" props='{}' />
        </fd-col>
        <fd-col span="12">
          <fd-field type="input" field="b" label="B" props='{}' />
        </fd-col>
      </fd-field>
    `;
    const { nodes, errors } = parseScriptTemplateStructure(html);
    expect(errors).toEqual([]);
    expect(nodes[0]?.kind).toBe('field');
    if (nodes[0]?.kind === 'field') {
      expect(nodes[0].schema.type).toBe('grid');
      expect(nodes[0].schema.columns).toHaveLength(2);
      expect(nodes[0].schema.columns?.[0]?.span).toBe(12);
      expect(nodes[0].schema.columns?.[0]?.children?.[0]?.field).toBe('a');
    }
  });

  it('parses grid gutter from direct fd-field attribute', () => {
    const html = `
      <fd-field type="grid" gutter="24">
        <fd-col span="8">
          <fd-field type="input" field="a" label="A" props='{}' />
        </fd-col>
        <fd-col span="8">
          <fd-field type="input" field="b" label="B" props='{}' />
        </fd-col>
      </fd-field>
    `;
    const { nodes, errors } = parseScriptTemplateStructure(html);
    expect(errors).toEqual([]);
    if (nodes[0]?.kind === 'field') {
      expect(nodes[0].schema.props.gutter).toBe(24);
    }
  });

  it('normalizes numeric grid gutter for ElRow', () => {
    expect(normalizeGridGutter(24)).toBe(24);
    expect(normalizeGridGutter('[24,16]')).toBe(24);
    expect(normalizeGridRowGap('[24,16]')).toBe(16);
    expect(normalizeGridRowGap(24)).toBeUndefined();
  });

  it('parses sub-table columns', () => {
    const html = `
      <fd-field type="sub-table" field="score" label="成绩" props='{}'>
        <fd-field type="input" field="course_no" label="课程" props='{}' />
        <fd-field type="input-number" field="score" label="分数" props='{}' />
      </fd-field>
    `;
    const { nodes } = parseScriptTemplateStructure(html);
    if (nodes[0]?.kind === 'field') {
      expect(nodes[0].schema.type).toBe('sub-table');
      expect(nodes[0].schema.children).toHaveLength(2);
    }
  });

  it('parses tabs with fd-tab-pane', () => {
    const html = `
      <fd-field type="tabs" props='{}'>
        <fd-tab-pane label="Tab1" name="t1">
          <fd-field type="input" field="x" label="X" props='{}' />
        </fd-tab-pane>
      </fd-field>
    `;
    const { nodes } = parseScriptTemplateStructure(html);
    if (nodes[0]?.kind === 'field') {
      expect(nodes[0].schema.items?.[0]?.label).toBe('Tab1');
      expect(nodes[0].schema.items?.[0]?.children?.[0]?.field).toBe('x');
    }
  });

  it('interpolates mustache in html nodes', () => {
    const { nodes } = parseScriptTemplateStructure(
      '<p>Hello {{ model.name || "Guest" }}</p><fd-field type="input" field="name" props=\'{}\' />',
    );
    const rendered = interpolateScriptTemplateNodes(
      nodes,
      { name: '张三' },
      { name: '张三' },
    );
    expect(rendered[0]?.kind).toBe('html');
    if (rendered[0]?.kind === 'html') {
      expect(rendered[0].html).toContain('张三');
    }
  });

  it('reports invalid props json', () => {
    const doc = new DOMParser().parseFromString(
      '<fd-field type="input" field="a" props="not-json" />',
      'text/html',
    );
    const el = doc.querySelector('fd-field')!;
    const errors: string[] = [];
    buildFormItemSchemaFromFdField(el, errors);
    expect(errors.some((e) => e.includes('props'))).toBe(true);
  });

  it('collects nested schemas', () => {
    const { nodes } = parseScriptTemplate(
      `<fd-field type="grid" props='{}'>
        <fd-col span="24">
          <fd-field type="select" field="g" props='{}' />
        </fd-col>
      </fd-field>`,
    );
    const all = collectSchemasFromTemplateNodes(nodes);
    expect(all.some((s) => s.type === 'grid')).toBe(true);
    expect(all.some((s) => s.type === 'select')).toBe(true);
  });

  it('preserves legacy html-only templates via structure parse', () => {
    const { nodes } = parseScriptTemplateStructure(
      '<button class="el-button">Click</button>',
    );
    expect(nodes).toHaveLength(1);
    expect(nodes[0]?.kind).toBe('html');
  });

  it('normalizes date-picker alias to date', () => {
    const { nodes, errors } = parseScriptTemplateStructure(
      '<fd-field type="date-picker" field="birth_date" label="出生日期"></fd-field>',
    );
    expect(errors).toEqual([]);
    expect(nodes[0]?.kind).toBe('field');
    if (nodes[0]?.kind === 'field') {
      expect(nodes[0].schema.type).toBe('date');
    }
  });

  it('parses fd-field tags wrapped in a div', () => {
    const html = `
      <div>
        <fd-field type="input" field="room_name" label="房间名称" props='{"placeholder":"请输入房间名称","clearable":true}'></fd-field>
        <fd-field type="input" field="user_id" label="入住用户" props='{"placeholder":"请输入入住用户","clearable":true}'></fd-field>
      </div>
    `;
    const { nodes, errors } = parseScriptTemplateStructure(html);
    expect(errors).toEqual([]);
    expect(nodes).toHaveLength(1);
    expect(nodes[0]?.kind).toBe('wrapper');
    if (nodes[0]?.kind === 'wrapper') {
      expect(nodes[0].tag).toBe('div');
      expect(nodes[0].children).toHaveLength(2);
      expect(nodes[0].children.every((n) => n.kind === 'field')).toBe(true);
      if (nodes[0].children[0]?.kind === 'field') {
        expect(nodes[0].children[0].schema.field).toBe('room_name');
      }
      if (nodes[0].children[1]?.kind === 'field') {
        expect(nodes[0].children[1].schema.field).toBe('user_id');
      }
    }
    const all = collectSchemasFromTemplateNodes(nodes);
    expect(all.map((s) => s.field)).toEqual(['room_name', 'user_id']);
  });

  it('parses fd-field wrapped in div inside fd-col', () => {
    const html = `
      <fd-field type="grid" gutter="16">
        <fd-col span="12">
          <div class="col-wrap">
            <fd-field type="input" field="a" label="A" props='{}' />
          </div>
        </fd-col>
      </fd-field>
    `;
    const { nodes, errors } = parseScriptTemplateStructure(html);
    expect(errors).toEqual([]);
    if (nodes[0]?.kind === 'field') {
      expect(nodes[0].schema.columns?.[0]?.children?.[0]?.field).toBe('a');
    }
  });

  it('parses sub-table columns wrapped in div', () => {
    const html = `
      <fd-field type="sub-table" field="lines" label="明细" props='{}'>
        <div>
          <fd-field type="input" field="name" label="名称" props='{}' />
        </div>
      </fd-field>
    `;
    const { nodes } = parseScriptTemplateStructure(html);
    if (nodes[0]?.kind === 'field') {
      expect(nodes[0].schema.children?.[0]?.field).toBe('name');
    }
  });

  it('parses outer div wrapping a grid fd-field (custom block template root)', () => {
    const html = `
<div>
    <fd-field type="grid" gutter="24">
        <fd-col span="12">
          <fd-field type="select" field="equipment_id" label="设备ID" props='{"placeholder":"请选择设备"}'></fd-field>
        </fd-col>
        <fd-col span="12">
          <fd-field type="input" field="equipment_code" label="设备编码" props='{}'></fd-field>
        </fd-col>
    </fd-field>
</div>
    `;
    const { nodes, errors } = parseScriptTemplateStructure(html);
    expect(errors).toEqual([]);
    expect(nodes).toHaveLength(1);
    expect(nodes[0]?.kind).toBe('wrapper');
    if (nodes[0]?.kind === 'wrapper') {
      expect(nodes[0].children).toHaveLength(1);
      expect(nodes[0].children[0]?.kind).toBe('field');
      if (nodes[0].children[0]?.kind === 'field') {
        expect(nodes[0].children[0].schema.type).toBe('grid');
        expect(nodes[0].children[0].schema.columns).toHaveLength(2);
      }
    }
    const fields = collectSchemasFromTemplateNodes(nodes)
      .filter((s) => s.field)
      .map((s) => s.field);
    expect(fields).toEqual(['equipment_id', 'equipment_code']);
  });

  it('parses mixed html and fd-field inside wrapper', () => {
    const html = `
      <div class="box">
        <p>Title</p>
        <fd-field type="input" field="name" label="名称" props='{}'></fd-field>
      </div>
    `;
    const { nodes, errors } = parseScriptTemplateStructure(html);
    expect(errors).toEqual([]);
    expect(nodes[0]?.kind).toBe('wrapper');
    if (nodes[0]?.kind === 'wrapper') {
      expect(nodes[0].attrs.class).toBe('box');
      expect(nodes[0].children).toHaveLength(2);
      expect(nodes[0].children[0]?.kind).toBe('html');
      expect(nodes[0].children[1]?.kind).toBe('field');
    }
  });

  it('accepts daterange as date field alias with props.type', () => {
    const errors: string[] = [];
    const parser = new DOMParser();
    const el = parser
      .parseFromString(
        '<fd-field type="daterange" field="dateRange" label="时间范围"></fd-field>',
        'text/html',
      )
      .querySelector('fd-field')!;
    const schema = buildFormItemSchemaFromFdField(el, errors);
    expect(errors).toEqual([]);
    expect(schema.type).toBe('date');
    expect(schema.props?.type).toBe('daterange');
    expect(schema.field).toBe('dateRange');
  });
});
