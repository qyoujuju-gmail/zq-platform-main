import type { FormItemSchema } from '../store/formDesignStore';

import { v4 as uuidv4 } from 'uuid';

import {
  FD_FIELD_AUX_TAGS,
  isFdFieldContainerType,
  isFdFieldSupportedType,
  normalizeFdFieldType,
  resolveFdFieldDateVariant,
} from './fdFieldTypes';
import { renderBlockTemplate } from './renderBlockTemplate';

export interface ScriptTemplateHtmlNode {
  kind: 'html';
  key: string;
  /** 原始 HTML（含 Mustache），渲染时再插值 */
  rawHtml: string;
  html?: string;
}

export interface ScriptTemplateFieldNode {
  kind: 'field';
  key: string;
  schema: FormItemSchema;
  parseError?: string;
}

/** 包裹 fd-field 的普通 HTML 容器（如 div），需递归渲染以保持 DOM 结构 */
export interface ScriptTemplateWrapperNode {
  kind: 'wrapper';
  key: string;
  tag: string;
  attrs: Record<string, string>;
  children: ScriptTemplateNode[];
}

export interface ScriptTemplateIconNode {
  kind: 'icon';
  key: string;
  icon: string;
  className?: string;
  size?: string;
  color?: string;
}

export interface ScriptTemplateWidgetNode {
  kind: 'widget';
  key: string;
  widgetId: string;
}

export type ScriptTemplateNode =
  | ScriptTemplateFieldNode
  | ScriptTemplateHtmlNode
  | ScriptTemplateIconNode
  | ScriptTemplateWrapperNode
  | ScriptTemplateWidgetNode;

export interface ParseScriptTemplateResult {
  nodes: ScriptTemplateNode[];
  errors: string[];
}

/** kebab-case 属性 → FormItemSchema 顶层字段 */
const SCHEMA_ATTR_MAP: Record<string, keyof FormItemSchema> = {
  props: 'props',
  rules: 'rules',
  options: 'options',
  'data-source': 'dataSource',
  'ai-ocr-config': 'aiOcrConfig',
  'table-selector-config': 'tableSelectorConfig',
  'form-selector-config': 'formSelectorConfig',
  'transfer-config': 'transferConfig',
  'show-condition': 'showCondition',
  'hide-condition': 'hideCondition',
  'required-condition': 'requiredCondition',
  'default-value': 'defaultValue',
  'default-value-mode': 'defaultValueMode',
  'reg-list': 'regList',
  'label-position': 'labelPosition',
};

/** 允许非 JSON 字面量的顶层属性（如 label-position="top"） */
const SCHEMA_SCALAR_ATTRS = new Set([
  'label-position',
  'show-condition',
  'hide-condition',
  'required-condition',
  'default-value-mode',
]);

/** 误写在 props 内时提升到 FormItemSchema 顶层的字段 */
const HOIST_FROM_PROPS: Array<keyof FormItemSchema> = [
  'labelPosition',
  'hideLabel',
  'isHidden',
  'showCondition',
  'hideCondition',
  'requiredCondition',
  'defaultValue',
  'defaultValueMode',
];

const MAX_NEST_DEPTH = 3;

/** fd-field 标签上可直接写的 props（未写在 props JSON 时合并进 schema.props） */
const FD_FIELD_DIRECT_PROP_ATTRS: Record<string, string> = {
  gutter: 'gutter',
  justify: 'justify',
  align: 'align',
  accordion: 'accordion',
  'tab-position': 'tabPosition',
  vertical: 'vertical',
  'item-width': 'itemWidth',
  height: 'height',
  'min-height': 'minHeight',
  'content-position': 'contentPosition',
  'border-style': 'borderStyle',
  direction: 'direction',
  text: 'text',
  'font-size': 'fontSize',
  'show-bar': 'showBar',
  theme: 'theme',
  'show-border': 'showBorder',
};

const FD_FIELD_NUMERIC_PROP_KEYS = new Set([
  'gutter',
  'height',
  'minHeight',
  'fontSize',
  'itemWidth',
  'rows',
  'maxlength',
  'span',
]);

function parseDirectPropAttrValue(raw: string, propKey: string): unknown {
  const trimmed = raw.trim();
  if (!trimmed) {
    return FD_FIELD_NUMERIC_PROP_KEYS.has(propKey) ? undefined : true;
  }
  if (trimmed === 'true') return true;
  if (trimmed === 'false') return false;
  if (trimmed.startsWith('[') || trimmed.startsWith('{')) {
    try {
      return JSON.parse(trimmed);
    } catch {
      return trimmed;
    }
  }
  if (FD_FIELD_NUMERIC_PROP_KEYS.has(propKey)) {
    const num = Number(trimmed);
    if (!Number.isNaN(num)) return num;
  }
  return trimmed;
}

function mergeDirectPropAttributes(el: Element, schema: FormItemSchema) {
  if (!schema.props || typeof schema.props !== 'object') {
    schema.props = {};
  }
  for (const attr of el.getAttributeNames()) {
    if (!(attr in FD_FIELD_DIRECT_PROP_ATTRS)) continue;
    const propKey = FD_FIELD_DIRECT_PROP_ATTRS[attr]!;
    if (schema.props[propKey] !== undefined) continue;
    const raw = el.getAttribute(attr);
    if (raw == null) continue;
    const val = parseDirectPropAttrValue(raw, propKey);
    if (val !== undefined) {
      schema.props[propKey] = val;
    }
  }
}

/** 解析 grid gutter，ElRow 仅支持水平 number */
export function normalizeGridGutter(gutter: unknown): number | undefined {
  const parsed = parseGridGutter(gutter);
  return parsed.horizontal;
}

/** 解析 grid 垂直间距（用于 ElRow row-gap） */
export function normalizeGridRowGap(gutter: unknown): number | undefined {
  const parsed = parseGridGutter(gutter);
  if (parsed.vertical == null) return undefined;
  if (parsed.horizontal != null && parsed.vertical === parsed.horizontal) {
    return undefined;
  }
  return parsed.vertical;
}

function parseGridGutter(gutter: unknown): {
  horizontal?: number;
  vertical?: number;
} {
  if (gutter == null || gutter === '') return {};
  if (Array.isArray(gutter)) {
    const horizontal = Number(gutter[0]);
    const vertical = Number(gutter[1] ?? gutter[0]);
    return {
      horizontal: Number.isNaN(horizontal) ? undefined : horizontal,
      vertical: Number.isNaN(vertical) ? undefined : vertical,
    };
  }
  if (typeof gutter === 'number') {
    return { horizontal: gutter, vertical: gutter };
  }
  if (typeof gutter === 'string') {
    const trimmed = gutter.trim();
    if (trimmed.startsWith('[')) {
      try {
        return parseGridGutter(JSON.parse(trimmed));
      } catch {
        return {};
      }
    }
    const num = Number(trimmed);
    if (!Number.isNaN(num)) return { horizontal: num, vertical: num };
  }
  return {};
}

/** HTML DOMParser 会把相邻的 `<fd-field ... />` 解析成嵌套，需先展开为显式闭合标签 */
const FD_SELF_CLOSING_TAG_NAMES = [
  'fd-field',
  'fd-icon',
  'fd-col',
  'fd-tab-pane',
  'fd-collapse-item',
  'fd-step-pane',
  'fd-menu-item',
  'pg-widget',
] as const;

function normalizeSelfClosingFdTags(html: string): string {
  let result = html;
  for (const tag of FD_SELF_CLOSING_TAG_NAMES) {
    const re = new RegExp(`<(${tag})\\b([^>]*?)\\/\\s*>`, 'gi');
    result = result.replace(re, '<$1$2></$1>');
  }
  return result;
}

function parseJsonAttr(raw: string | null, label: string, errors: string[]): any {
  if (raw == null || raw.trim() === '') return undefined;
  try {
    return JSON.parse(raw);
  } catch {
    errors.push(`${label} JSON 格式无效`);
    return undefined;
  }
}

function parseBoolAttr(raw: string | null): boolean | undefined {
  if (raw == null) return undefined;
  if (raw === '' || raw === 'true') return true;
  if (raw === 'false') return false;
  return undefined;
}

/** 解析字符串类 schema 属性，支持 top 或 "top" */
function parseScalarAttr(raw: string | null): string | undefined {
  if (raw == null || raw.trim() === '') return undefined;
  const trimmed = raw.trim();
  try {
    const parsed = JSON.parse(trimmed);
    if (parsed === null) return undefined;
    if (typeof parsed === 'string') return parsed;
    if (typeof parsed === 'number' || typeof parsed === 'boolean') {
      return String(parsed);
    }
  } catch {
    // 非 JSON，按原始字符串
  }
  return trimmed;
}

/** default-value 可为 JSON 或 plain string */
function parseFlexibleValueAttr(raw: string | null): unknown {
  if (raw == null || raw.trim() === '') return undefined;
  try {
    return JSON.parse(raw);
  } catch {
    return raw.trim();
  }
}

function hoistSchemaFieldsFromProps(schema: FormItemSchema) {
  const props = schema.props;
  if (!props || typeof props !== 'object') return;
  for (const key of HOIST_FROM_PROPS) {
    if (!(key in props) || props[key] === undefined) continue;
    if ((schema as any)[key] === undefined) {
      (schema as any)[key] = props[key];
    }
    delete props[key];
  }
}

function getDirectElementChildren(el: Element): Element[] {
  return [...el.children];
}

function elementHasScriptTemplateDescendant(el: Element): boolean {
  const tag = el.tagName.toLowerCase();
  if (tag === 'fd-field' || tag === 'fd-icon' || tag === 'pg-widget') return true;
  for (const child of getDirectElementChildren(el)) {
    if (elementHasScriptTemplateDescendant(child)) return true;
  }
  return false;
}

function elementContainsFdIcon(el: Element): boolean {
  const tag = el.tagName.toLowerCase();
  if (tag === 'fd-icon') return true;
  for (const child of getDirectElementChildren(el)) {
    if (elementContainsFdIcon(child)) return true;
  }
  return false;
}

function parseFdIconNode(el: Element, errors: string[]): ScriptTemplateIconNode | null {
  const icon = (el.getAttribute('icon') || '').trim();
  if (!icon) {
    errors.push('fd-icon 缺少 icon 属性');
    return null;
  }
  return {
    kind: 'icon',
    key: `icon-${uuidv4().slice(0, 8)}`,
    icon,
    className: el.getAttribute('class') || undefined,
    size: el.getAttribute('size') || undefined,
    color: el.getAttribute('color') || undefined,
  };
}

const FD_ICON_NESTED_ERROR =
  'fd-icon 不能嵌套在 fd-field 容器内（如 fd-col、fd-tab-pane），请放在外层 HTML 结构中，或使用 fd-tab-pane 的 icon 属性';

function parseElementAttrs(el: Element): Record<string, string> {
  const attrs: Record<string, string> = {};
  for (const attr of el.attributes) {
    attrs[attr.name] = attr.value;
  }
  return attrs;
}

function parseFdFieldChildren(
  el: Element,
  type: string,
  errors: string[],
  depth: number,
): Partial<FormItemSchema> {
  if (depth > MAX_NEST_DEPTH) {
    errors.push(`嵌套深度超过 ${MAX_NEST_DEPTH} 层`);
    return {};
  }

  const childEls = getDirectElementChildren(el);

  if (type === 'grid') {
    const fdCols = childEls.filter((c) => c.tagName.toLowerCase() === 'fd-col');
    const columns = fdCols.map((col) => {
      const rawSpan = col.getAttribute('span') || '12';
      const span = Number(rawSpan);
      if (Number.isNaN(span) || span <= 0 || span > 24) {
        errors.push(`fd-col span 无效: ${rawSpan}，已使用 12`);
      }
      return {
        span: Number.isNaN(span) || span <= 0 || span > 24 ? 12 : span,
        children: parseChildFdFields(col, errors, depth + 1),
      };
    });
    if (!columns.length) {
      const directFields = parseChildFdFields(el, errors, depth + 1);
      if (directFields.length) {
        errors.push('grid 内应使用 fd-col 包裹列，已自动合并为单列');
        return { columns: [{ span: 24, children: directFields }] };
      }
    }
    return { columns };
  }

  if (type === 'sub-table') {
    return { children: parseChildFdFields(el, errors, depth + 1) };
  }

  if (type === 'tabs' || type === 'zq-tabs') {
    const items = childEls
      .filter((c) => c.tagName.toLowerCase() === 'fd-tab-pane')
      .map((pane) => ({
        label: pane.getAttribute('label') || '',
        name: pane.getAttribute('name') || uuidv4().slice(0, 8),
        icon: pane.getAttribute('icon') || '',
        children: parseChildFdFields(pane, errors, depth + 1),
      }));
    return { items };
  }

  if (type === 'collapse') {
    const items = childEls
      .filter((c) => c.tagName.toLowerCase() === 'fd-collapse-item')
      .map((item) => ({
        title: item.getAttribute('title') || '',
        name: item.getAttribute('name') || uuidv4().slice(0, 8),
        children: parseChildFdFields(item, errors, depth + 1),
      }));
    return { items };
  }

  if (type === 'zq-collapse') {
    return { children: parseChildFdFields(el, errors, depth + 1) };
  }

  if (type === 'steps') {
    const items = childEls
      .filter((c) => c.tagName.toLowerCase() === 'fd-step-pane')
      .map((pane) => ({
        title: pane.getAttribute('title') || '',
        description: pane.getAttribute('description') || '',
        name: pane.getAttribute('name') || uuidv4().slice(0, 8),
        children: parseChildFdFields(pane, errors, depth + 1),
      }));
    return { items };
  }

  if (type === 'button-dropdown') {
    const items = childEls
      .filter((c) => c.tagName.toLowerCase() === 'fd-menu-item')
      .map((menu) => {
        const menuProps = parseJsonAttr(
          menu.getAttribute('props'),
          'fd-menu-item props',
          errors,
        );
        return {
          id: menu.getAttribute('id') || uuidv4(),
          label: menu.getAttribute('label') || '',
          actionType: menu.getAttribute('action-type') || 'script',
          actionScript: menu.getAttribute('action-script') || '',
          ...(menuProps && typeof menuProps === 'object' ? menuProps : {}),
        };
      });
    return { items: items as any };
  }

  if (isFdFieldContainerType(type)) {
    const nested = parseChildFdFields(el, errors, depth + 1);
    if (nested.length) return { children: nested };
  }

  return {};
}

function parseChildFdFields(
  parent: Element,
  errors: string[],
  depth: number,
): FormItemSchema[] {
  if (depth > MAX_NEST_DEPTH) {
    errors.push(`嵌套深度超过 ${MAX_NEST_DEPTH} 层`);
    return [];
  }

  const result: FormItemSchema[] = [];
  for (const child of getDirectElementChildren(parent)) {
    const tag = child.tagName.toLowerCase();
    if (tag === 'fd-icon') {
      errors.push(FD_ICON_NESTED_ERROR);
      continue;
    }
    if (tag === 'fd-field') {
      result.push(buildFormItemSchemaFromFdField(child, errors, depth));
    } else if (FD_FIELD_AUX_TAGS.has(tag) || tag === 'fd-field-error') {
      continue;
    } else if (elementHasScriptTemplateDescendant(child)) {
      if (elementContainsFdIcon(child)) {
        errors.push(FD_ICON_NESTED_ERROR);
      }
      result.push(...parseChildFdFields(child, errors, depth));
    }
  }
  return result;
}

export function buildFormItemSchemaFromFdField(
  el: Element,
  errors: string[] = [],
  depth = 0,
): FormItemSchema {
  const rawType = (el.getAttribute('type') || 'input').trim();
  const dateVariant = resolveFdFieldDateVariant(rawType);
  const type = normalizeFdFieldType(rawType);
  const field = el.getAttribute('field') || '';
  const label = el.getAttribute('label') || field || type;

  if (!isFdFieldSupportedType(type)) {
    errors.push(`未知组件 type: ${rawType}`);
  }

  const schema: FormItemSchema = {
    id: el.getAttribute('id') || uuidv4(),
    type,
    field,
    label,
    props: parseJsonAttr(el.getAttribute('props'), 'props', errors) || {},
  };

  if (dateVariant) {
    schema.props = { ...schema.props, type: dateVariant };
  }

  for (const [attr, key] of Object.entries(SCHEMA_ATTR_MAP)) {
    if (attr === 'props') continue;
    const raw = el.getAttribute(attr);
    let val: unknown;
    if (SCHEMA_SCALAR_ATTRS.has(attr)) {
      val = parseScalarAttr(raw);
    } else if (attr === 'default-value') {
      val = parseFlexibleValueAttr(raw);
    } else {
      val = parseJsonAttr(raw, attr, errors);
    }
    if (val !== undefined) {
      (schema as any)[key] = val;
    }
  }

  const isHidden = parseBoolAttr(el.getAttribute('is-hidden'));
  if (isHidden !== undefined) schema.isHidden = isHidden;
  const hideLabel = parseBoolAttr(el.getAttribute('hide-label'));
  if (hideLabel !== undefined) schema.hideLabel = hideLabel;

  mergeDirectPropAttributes(el, schema);
  hoistSchemaFieldsFromProps(schema);

  if (isFdFieldContainerType(type)) {
    Object.assign(schema, parseFdFieldChildren(el, type, errors, depth));
  }

  return schema;
}

function serializeNonFdElement(el: Element, errors: string[], depth: number): string {
  const tag = el.tagName.toLowerCase();
  if (tag === 'fd-field' || tag === 'fd-icon' || tag === 'pg-widget') {
    return '';
  }
  if (FD_FIELD_AUX_TAGS.has(tag)) {
    return [...el.childNodes]
      .map((n) => nodeToHtml(n, errors, depth))
      .join('');
  }
  const attrs = [...el.attributes]
    .map((a) => `${a.name}="${a.value.replace(/"/g, '&quot;')}"`)
    .join(' ');
  const open = attrs ? `<${tag} ${attrs}>` : `<${tag}>`;
  const inner = [...el.childNodes].map((n) => nodeToHtml(n, errors, depth)).join('');
  return `${open}${inner}</${tag}>`;
}

function nodeToHtml(node: Node, errors: string[], depth: number): string {
  if (node.nodeType === Node.TEXT_NODE) {
    return node.textContent || '';
  }
  if (node.nodeType === Node.ELEMENT_NODE) {
    const el = node as Element;
    const tag = el.tagName.toLowerCase();
    if (tag === 'fd-field' || tag === 'fd-icon' || tag === 'pg-widget') {
      return '';
    }
    return serializeNonFdElement(el, errors, depth);
  }
  return '';
}

function walkBodyChildren(
  body: Element,
  errors: string[],
  depth: number,
): ScriptTemplateNode[] {
  const nodes: ScriptTemplateNode[] = [];
  let htmlBuffer = '';

  const flushHtml = () => {
    const trimmed = htmlBuffer.trim();
    if (trimmed) {
      nodes.push({
        kind: 'html',
        key: `html-${nodes.length}-${uuidv4().slice(0, 6)}`,
        rawHtml: trimmed,
      });
    }
    htmlBuffer = '';
  };

  for (const child of [...body.childNodes]) {
    if (child.nodeType === Node.TEXT_NODE) {
      htmlBuffer += child.textContent || '';
      continue;
    }
    if (child.nodeType !== Node.ELEMENT_NODE) continue;

    const el = child as Element;
    const tag = el.tagName.toLowerCase();

    if (tag === 'fd-field') {
      flushHtml();
      const schema = buildFormItemSchemaFromFdField(el, errors, depth);
      nodes.push({
        kind: 'field',
        key: schema.id,
        schema,
      });
      continue;
    }

    if (tag === 'fd-icon') {
      flushHtml();
      const iconNode = parseFdIconNode(el, errors);
      if (iconNode) {
        nodes.push(iconNode);
      }
      continue;
    }

    if (tag === 'pg-widget') {
      flushHtml();
      const widgetId = (el.getAttribute('widget-id') || el.getAttribute('widgetid') || '').trim();
      if (!widgetId) {
        errors.push('pg-widget 缺少 widget-id 属性');
        continue;
      }
      nodes.push({
        kind: 'widget',
        key: `widget-${widgetId}`,
        widgetId,
      });
      continue;
    }

    if (FD_FIELD_AUX_TAGS.has(tag)) {
      errors.push(`辅助标签 ${tag} 必须位于对应容器 fd-field 内部`);
      continue;
    }

    if (elementHasScriptTemplateDescendant(el)) {
      flushHtml();
      nodes.push({
        kind: 'wrapper',
        key: `wrap-${nodes.length}-${uuidv4().slice(0, 6)}`,
        tag,
        attrs: parseElementAttrs(el),
        children: walkBodyChildren(el, errors, depth),
      });
      continue;
    }

    htmlBuffer += serializeNonFdElement(el, errors, depth);
  }

  flushHtml();
  return nodes;
}

/** 解析模板结构（不插值 Mustache，供 model 变更时复用 field schema） */
export function parseScriptTemplateStructure(
  html: string,
): ParseScriptTemplateResult {
  const errors: string[] = [];
  const trimmed = html?.trim() || '';

  if (!trimmed) {
    return { nodes: [], errors };
  }

  const normalized = normalizeSelfClosingFdTags(trimmed);
  const parser = new DOMParser();
  const doc = parser.parseFromString(
    `<div id="__fd_root__">${normalized}</div>`,
    'text/html',
  );
  const wrapper = doc.getElementById('__fd_root__');
  if (!wrapper) {
    errors.push('模板解析失败');
    return { nodes: [], errors };
  }

  const nodes = walkBodyChildren(wrapper, errors, 0);
  return { nodes, errors };
}

/** 对 html 节点做 Mustache 插值 */
export function interpolateScriptTemplateNodes(
  nodes: ScriptTemplateNode[],
  model: Record<string, any>,
  rootModel?: Record<string, any>,
): ScriptTemplateNode[] {
  const root = rootModel || model;
  return nodes.map((node) => {
    if (node.kind === 'html') {
      return {
        ...node,
        html: renderBlockTemplate(node.rawHtml, model, root),
      };
    }
    if (node.kind === 'wrapper') {
      return {
        ...node,
        children: interpolateScriptTemplateNodes(node.children, model, root),
      };
    }
    return node;
  });
}

export function parseScriptTemplate(
  html: string,
  model: Record<string, any> = {},
  rootModel?: Record<string, any>,
): ParseScriptTemplateResult {
  const result = parseScriptTemplateStructure(html);
  return {
    nodes: interpolateScriptTemplateNodes(result.nodes, model, rootModel),
    errors: result.errors,
  };
}

/** 从解析结果中收集全部 FormItemSchema（含嵌套） */
export function collectSchemasFromTemplateNodes(
  nodes: ScriptTemplateNode[],
): FormItemSchema[] {
  const result: FormItemSchema[] = [];

  const walk = (schema: FormItemSchema) => {
    result.push(schema);
    if (schema.children) schema.children.forEach(walk);
    if (schema.columns) {
      schema.columns.forEach((col) => col.children?.forEach(walk));
    }
    if (schema.items) {
      schema.items.forEach((item) => item.children?.forEach(walk));
    }
  };

  const walkNodes = (nodeList: ScriptTemplateNode[]) => {
    for (const node of nodeList) {
      if (node.kind === 'field') {
        walk(node.schema);
      } else if (node.kind === 'wrapper') {
        walkNodes(node.children);
      }
    }
  };

  walkNodes(nodes);
  return result;
}
