<script lang="ts" setup>
import type { FormDataListResponse } from '#/api/online-dev/form-data-api';
import type { FormPermissions } from '#/api/online-dev/form-data-api';
import type { FormMeta } from '#/api/online-dev/form-manager';
import type {
  FormViewKanbanCardFieldProps,
  FormViewKanbanColumn,
  FormViewKanbanConfig,
  FormViewKanbanSearchField,
} from '#/views/online-dev/form-manager/views/types';

import { computed, ref, watch } from 'vue';
import { getRowPk, resolveFormPkField } from '#/views/online-dev/form-render/utils/form-pk';
import { useRoute, useRouter } from 'vue-router';

import { ChevronDown, ChevronRight, CirclePlus, Plus } from '@vben/icons';
import { $t } from '@vben/locales';
import { useUserStore } from '@vben/stores';

import {
  ElButton,
  ElDatePicker,
  ElEmpty,
  ElInput,
  ElMessage,
  ElOption,
  ElSelect,
  ElTag,
} from 'element-plus';

import {
  getFormDataListApi,
  getFormPermissionsApi,
  updateFormDataApi,
} from '#/api/online-dev/form-data-api';
import { getFormByCodeApi } from '#/api/online-dev/form-manager';
import { DeptSelector } from '#/components/zq-form/dept-selector';
import { FormSelector } from '#/components/zq-form/form-selector';
import { PostSelector } from '#/components/zq-form/post-selector';
import { TableSelector } from '#/components/zq-form/table-selector';
import { UserSelector } from '#/components/zq-form/user-selector';
import { buildFilterQueryParamsFromValues } from '#/views/online-dev/form-manager/utils/list-query-field-design';
import { normalizeDataQuerySettings } from '#/views/online-dev/form-manager/utils/list-data-query-settings';
import {
  createDefaultKanbanViewConfig,
  normalizeKanbanCardBlocks,
  normalizeKanbanCardDisplay,
  normalizeKanbanCardFields,
} from '#/views/online-dev/form-manager/views/types';
import { generateDisplayField } from '#/views/online-dev/form-manager/utils/list-field-display';
import { resolveTagElProps } from '#/views/online-dev/form-manager/utils/list-column-field-props';
import {
  enrichFilterFieldFromFormConfig,
  isQuerySelectFilterable,
  normalizeSwitchQueryField,
} from '#/views/online-dev/form-render/utils/list-filter-fields';
import {
  buildDefaultFormRouteQuery,
} from '#/views/online-dev/form-render/utils/route-default-form-data';
import {
  buildDefaultFiltersQueryParam,
  getDefaultFilterContext,
} from '#/views/online-dev/form-render/utils/default-filter-helpers';
import SharedCardBlocksRenderer from './card-blocks/SharedCardBlocksRenderer.vue';
import CardFileImage from './CardFileImage.vue';
import FormDataDialog from './FormDataDialog.vue';
import UserAvatar from '#/components/user-avatar/index.vue';

const props = defineProps<{
  formCode: string;
  viewId?: string;
  viewConfig?: Record<string, any> | null;
}>();

const route = useRoute();
const router = useRouter();
const userStore = useUserStore();

interface RuntimeFieldMeta {
  field: string;
  label: string;
  component?: string;
  options?: any[];
}

interface KanbanColumnView {
  key: string;
  label: string;
  color?: string;
  cards: Record<string, any>[];
}

const loading = ref(false);
const pkField = computed(() => resolveFormPkField(formMeta.value));
const formMeta = ref<FormMeta | null>(null);
const listItems = ref<Record<string, any>[]>([]);
const fieldMeta = ref<RuntimeFieldMeta[]>([]);
const formPermissions = ref<FormPermissions>({
  add: false,
  delete: false,
  edit: false,
  export: false,
  import: false,
  view: false,
});
const formDialogVisible = ref(false);
const formDialogMode = ref<'add' | 'edit' | 'view'>('add');
const editingId = ref<string | null>(null);
const addDefaultFormData = ref<Record<string, any>>({});
const searchForm = ref<Record<string, any>>({});
const searchFieldDynamicOptions = ref<Record<string, any[]>>({});
const collapsedCols = ref<Set<string>>(new Set());
const draggingRecordId = ref<string | null>(null);
const draggingFromColKey = ref<string | null>(null);
const dragOverColKey = ref<string | null>(null);
const cardDragMoved = ref(false);
const cardMoving = ref(false);

const kanbanConfig = computed<FormViewKanbanConfig>(() => {
  const defaults = createDefaultKanbanViewConfig();
  const value = props.viewConfig || {};
  return {
    ...defaults,
    ...value,
    dialog: { ...defaults.dialog, ...(value.dialog || {}) },
    drawer: { ...defaults.drawer, ...(value.drawer || {}) },
    page: { ...defaults.page, ...(value.page || {}) },
    layout: { ...defaults.layout, ...(value.layout || {}) },
    columns: Array.isArray(value.columns) ? value.columns : [],
    searchFields: Array.isArray(value.searchFields) ? value.searchFields : [],
    cardFields: normalizeKanbanCardFields(value),
    cardBlocks: normalizeKanbanCardBlocks(value),
    cardDisplay: normalizeKanbanCardDisplay(value),
    dataQuery: normalizeDataQuerySettings(value.dataQuery),
    descriptionField:
      normalizeKanbanCardFields(value).descriptionField || value.descriptionField || '',
  };
});

const cardFieldsConfig = computed(() => kanbanConfig.value.cardFields);
const cardDisplayConfig = computed(() => kanbanConfig.value.cardDisplay);
const cardBlocks = computed(() => kanbanConfig.value.cardBlocks);

const canDragCards = computed(
  () => formPermissions.value.edit && !!kanbanConfig.value.groupField,
);

const usesDialogContainer = computed(
  () =>
    kanbanConfig.value.containerType === 'dialog' ||
    kanbanConfig.value.containerType === 'drawer',
);

const dialogContainerType = computed<'dialog' | 'drawer'>(() =>
  kanbanConfig.value.containerType === 'dialog' ? 'dialog' : 'drawer',
);

const fieldMetaByField = computed(() => {
  const map: Record<string, RuntimeFieldMeta> = {};
  for (const item of fieldMeta.value) {
    map[item.field] = item;
  }
  return map;
});

const groupFieldOptions = computed(() => {
  const groupField = kanbanConfig.value.groupField;
  if (!groupField) return [];
  const options = fieldMetaByField.value[groupField]?.options;
  return Array.isArray(options) ? options : [];
});

function normalizeOptionValue(value: any): string {
  if (value === null || value === undefined || value === '') {
    return '__empty__';
  }
  return String(value);
}

function getGroupOptionLabel(value: any): string {
  const normalized = normalizeOptionValue(value);
  if (normalized === '__empty__') {
    return $t('form-manager.views.kanbanRuntime.ungrouped');
  }
  const option = groupFieldOptions.value.find(
    (item: any) => normalizeOptionValue(item?.value ?? item?.key) === normalized,
  );
  return String(option?.label ?? value ?? '');
}

function getGroupFieldValue(columnKey?: string): any {
  if (!columnKey || columnKey === '__empty__') {
    return undefined;
  }
  const option = groupFieldOptions.value.find(
    (item: any) =>
      normalizeOptionValue(item?.value ?? item?.key) === normalizeOptionValue(columnKey),
  );
  return option?.value ?? option?.key ?? columnKey;
}

function collectFieldMeta(form: FormMeta | null): RuntimeFieldMeta[] {
  const items = Array.isArray(form?.form_config?.items) ? form?.form_config?.items : [];
  const result: RuntimeFieldMeta[] = [];

  const walk = (nodes: any[]) => {
    for (const node of nodes || []) {
      if (!node || typeof node !== 'object') continue;
      if (node.field) {
        result.push({
          field: node.field,
          label: node.label || node.field,
          component: node.type || node.component,
          options: Array.isArray(node.options) ? node.options : undefined,
        });
      }
      if (Array.isArray(node.children)) {
        walk(node.children);
      }
      if (Array.isArray(node.columns)) {
        for (const col of node.columns) {
          if (Array.isArray(col?.children)) walk(col.children);
        }
      }
      if (Array.isArray(node.items)) {
        for (const item of node.items) {
          if (Array.isArray(item?.children)) walk(item.children);
        }
      }
    }
  };

  walk(items);

  const map = new Map<string, RuntimeFieldMeta>();
  for (const item of result) {
    if (!map.has(item.field)) {
      map.set(item.field, item);
    }
  }
  return [...map.values()];
}

const hasRequiredConfig = computed(
  () => !!kanbanConfig.value.groupField && !!kanbanConfig.value.titleField,
);

const searchFields = computed<FormViewKanbanSearchField[]>(() =>
  Array.isArray(kanbanConfig.value.searchFields)
    ? kanbanConfig.value.searchFields
    : [],
);

const runtimeSearchFields = computed(() => {
  const items = formMeta.value?.form_config?.items || [];
  return searchFields.value
    .filter((field) => !field.hidden)
    .map((field) => {
      let normalized = enrichFilterFieldFromFormConfig(
        {
          ...field,
          type: field.type || field.queryType || 'like',
        },
        items,
      );
      normalized = normalizeSwitchQueryField(normalized);
      const dynamicOpts = searchFieldDynamicOptions.value[normalized.field];
      if (dynamicOpts?.length) {
        normalized = { ...normalized, options: dynamicOpts };
      }
      return normalized;
    });
});

/** 与 Card 模式一致：顶部最多展示 3 个查询字段 */
const headerSearchFields = computed(() => runtimeSearchFields.value.slice(0, 3));

const columnViews = computed<KanbanColumnView[]>(() => {
  if (!hasRequiredConfig.value) return [];

  const columnsFromConfig = (kanbanConfig.value.columns || [])
    .filter((col) => col?.key && col?.label)
    .map((col: FormViewKanbanColumn) => ({
      key: normalizeOptionValue(col.key),
      label: col.label,
      color: col.color,
      cards: [] as Record<string, any>[],
    }));

  const columnMap: Record<string, KanbanColumnView> = {};
  const orderedColumns: KanbanColumnView[] = [];

  for (const column of columnsFromConfig) {
    columnMap[column.key] = column;
    orderedColumns.push(column);
  }

  for (const row of listItems.value) {
    const key = normalizeOptionValue(row[kanbanConfig.value.groupField]);
    if (!columnMap[key]) {
      const dynamicColumn: KanbanColumnView = {
        key,
        label: getGroupOptionLabel(row[kanbanConfig.value.groupField]),
        cards: [],
      };
      columnMap[key] = dynamicColumn;
      orderedColumns.push(dynamicColumn);
    }
    columnMap[key].cards.push(row);
  }

  return orderedColumns;
});

function getFieldProps(field?: string): FormViewKanbanCardFieldProps {
  if (!field) return {};
  return cardFieldsConfig.value.fieldProps?.[field] || {};
}

/** 仅当 fieldProps 显式开启 showAsTag 时才渲染 ElTag */
function fieldShowsAsTag(field: string): boolean {
  return getFieldProps(field).showAsTag === true;
}

function getTagElProps(field: string) {
  return resolveTagElProps(getFieldProps(field));
}

/** 优先使用看板 fieldProps 中的 options（含 tagType），与列表 buildEffectiveTagOptions 一致 */
function getEffectiveTagOptions(field: string): Array<{
  label: string;
  value: any;
  tagType?: string;
  color?: string;
}> {
  const props = getFieldProps(field);
  if (props.options?.length) {
    return props.options;
  }
  const metaOptions = fieldMetaByField.value[field]?.options;
  return Array.isArray(metaOptions) ? metaOptions : [];
}

function formatCardValue(value: any, formatter?: string): string {
  if (value == null || value === '') return '';
  switch (formatter) {
    case 'date': {
      const date = new Date(value);
      return Number.isNaN(date.getTime())
        ? String(value)
        : date.toLocaleDateString('zh-CN');
    }
    case 'datetime': {
      const date = new Date(value);
      return Number.isNaN(date.getTime())
        ? String(value)
        : date.toLocaleString('zh-CN');
    }
    case 'money': {
      const num = Number(value);
      return Number.isNaN(num)
        ? String(value)
        : `¥${num.toLocaleString('zh-CN', {
            minimumFractionDigits: 2,
            maximumFractionDigits: 2,
          })}`;
    }
    case 'number': {
      const n = Number(value);
      return Number.isNaN(n) ? String(value) : n.toLocaleString('zh-CN');
    }
    case 'percent': {
      const pct = Number(value);
      return Number.isNaN(pct) ? String(value) : `${(pct * 100).toFixed(2)}%`;
    }
    default:
      return String(value);
  }
}

function resolveDisplayName(row: Record<string, any>, field: string): string {
  const props = getFieldProps(field);

  const displayField =
    props.displayField || generateDisplayField(field);
  if (
    row[displayField] !== undefined &&
    row[displayField] !== null &&
    row[displayField] !== ''
  ) {
    return String(row[displayField]);
  }

  const labelField = `${field}_label`;
  if (row[labelField] !== undefined && row[labelField] !== null && row[labelField] !== '') {
    return String(row[labelField]);
  }

  const nameField = generateDisplayField(field);
  if (
    nameField !== displayField &&
    row[nameField] !== undefined &&
    row[nameField] !== null &&
    row[nameField] !== ''
  ) {
    return String(row[nameField]);
  }

  return '';
}

function getOptionColor(field: string, value: any): string | undefined {
  const options = getEffectiveTagOptions(field);
  if (!options.length) return undefined;
  const option = options.find(
    (item: any) => String(item?.value ?? item?.key) === String(value),
  );
  return option?.color;
}

function getOptionTagType(
  field: string,
  value: any,
): 'danger' | 'info' | 'primary' | 'success' | 'warning' | undefined {
  const options = getEffectiveTagOptions(field);
  if (!options.length) return undefined;
  const option = options.find(
    (item: any) => String(item?.value ?? item?.key) === String(value),
  );
  const tagType = option?.tagType;
  if (
    tagType === 'success' ||
    tagType === 'warning' ||
    tagType === 'info' ||
    tagType === 'danger' ||
    tagType === 'primary'
  ) {
    return tagType;
  }
  return undefined;
}

function getFieldOptionLabel(field: string, value: any): string {
  const options = getEffectiveTagOptions(field);
  if (!options.length) return String(value ?? '');
  const option = options.find(
    (item: any) => String(item?.value ?? item?.key) === String(value),
  );
  return String(option?.label ?? value ?? '');
}

function formatSingleValue(field: string, value: any): string {
  if (value === null || value === undefined || value === '') return '';
  const props = getFieldProps(field);
  const hasOptions = getEffectiveTagOptions(field).length > 0;

  let text = '';
  if (hasOptions) {
    text = getFieldOptionLabel(field, value);
  } else if (typeof value === 'boolean') {
    text = value ? $t('common.yes') : $t('common.no');
  } else if (props.formatter && props.formatter !== 'none') {
    text = formatCardValue(value, props.formatter);
  } else {
    text = String(value);
  }
  return text;
}

/** 按字段属性渲染文本：显示名 / 选项 / 格式化 / 前后缀 */
function formatFieldText(row: Record<string, any>, field?: string): string {
  if (!field) return '';
  const props = getFieldProps(field);

  const displayName = resolveDisplayName(row, field);
  if (displayName) {
    return `${props.prefix || ''}${displayName}${props.suffix || ''}`;
  }

  const value = row[field];
  if (value === null || value === undefined || value === '') return '';

  let text = '';
  if (Array.isArray(value)) {
    text = value.map((item) => formatSingleValue(field, item)).filter(Boolean).join('、');
  } else {
    text = formatSingleValue(field, value);
  }

  if (!text) return '';
  return `${props.prefix || ''}${text}${props.suffix || ''}`;
}

function getCardTitle(row: Record<string, any>): string {
  const field = kanbanConfig.value.titleField;
  return formatFieldText(row, field) || $t('form-manager.views.kanbanRuntime.untitled');
}

function getCoverRawValue(row: Record<string, any>, coverField?: string): any {
  if (!coverField) return undefined;
  return row[coverField];
}

function getCardCoverText(row: Record<string, any>, coverField?: string): string {
  if (!coverField) return '';
  return formatFieldText(row, coverField);
}

function isUserComponentField(field?: string): boolean {
  if (!field) return false;
  const component = fieldMetaByField.value[field]?.component || '';
  return ['user-select', 'user-selector', 'UserSelector'].includes(component);
}

/** 与列表一致：用户选择器未显式配置 showAsAvatar 时默认显示头像 */
function coverShowsAvatar(coverField?: string): boolean {
  if (!coverField) return false;
  const showAsAvatar = getFieldProps(coverField).showAsAvatar;
  if (showAsAvatar === undefined) {
    return isUserComponentField(coverField);
  }
  return !!showAsAvatar;
}

function isCoverUserAvatar(row: Record<string, any>, coverField?: string): boolean {
  if (!coverField) return false;
  if (!coverShowsAvatar(coverField)) return false;
  if (!isUserComponentField(coverField)) return false;
  const raw = getCoverRawValue(row, coverField);
  return raw !== null && raw !== undefined && raw !== '';
}

function getCardCoverShowAsAvatar(coverField?: string): boolean {
  return coverShowsAvatar(coverField);
}

function isFileImageComponent(componentType?: string): boolean {
  return ['image-selector', 'signature-pad', 'ai-image-ocr', 'image-compress-upload'].includes(
    componentType || '',
  );
}

function isCardFileImageField(field?: string): boolean {
  if (!field) return false;
  return isFileImageComponent(fieldMetaByField.value[field]?.component);
}

function getCardFileImageRawValue(row: Record<string, any>, field?: string): any {
  if (!field) return null;
  return row[field];
}

interface CardTagView {
  key: string;
  label: string;
  color?: string;
  tagType?: 'danger' | 'info' | 'primary' | 'success' | 'warning';
  asTag: boolean;
  tagEffect: 'dark' | 'light' | 'plain';
  tagRound: boolean;
}

function getCardTags(row: Record<string, any>, tagFields: string[]): CardTagView[] {
  const tags: CardTagView[] = [];
  for (const field of tagFields || []) {
    const props = getFieldProps(field);
    const asTag = fieldShowsAsTag(field);
    const { effect: tagEffect, round: tagRound } = getTagElProps(field);
    const displayName = resolveDisplayName(row, field);
    const raw = row[field];
    if (displayName) {
      // 与列表一致：label 用后端显示名，标签颜色仍按原始值查选项
      const firstValue = Array.isArray(raw) ? raw[0] : raw;
      tags.push({
        key: `${field}-display`,
        label: `${props.prefix || ''}${displayName}${props.suffix || ''}`,
        asTag,
        tagEffect,
        tagRound,
        tagType: asTag ? getOptionTagType(field, firstValue) : undefined,
        color: asTag ? getOptionColor(field, firstValue) : undefined,
      });
      continue;
    }
    if (raw === null || raw === undefined || raw === '') continue;
    const values = Array.isArray(raw) ? raw : [raw];
    for (const value of values.slice(0, 3 - tags.length)) {
      const label = formatSingleValue(field, value);
      if (!label) continue;
      tags.push({
        key: `${field}-${String(value)}`,
        label: `${props.prefix || ''}${label}${props.suffix || ''}`,
        asTag,
        tagEffect,
        tagRound,
        color: asTag ? getOptionColor(field, value) : undefined,
        tagType: asTag ? getOptionTagType(field, value) : undefined,
      });
      if (tags.length >= 3) break;
    }
    if (tags.length >= 3) break;
  }
  return tags;
}

interface CardExtraView {
  field: string;
  label: string;
  value: string;
  asTag: boolean;
  tagType?: 'danger' | 'info' | 'primary' | 'success' | 'warning';
  color?: string;
  tagEffect: 'dark' | 'light' | 'plain';
  tagRound: boolean;
}

function getCardExtraFields(
  row: Record<string, any>,
  extraFields: string[],
): CardExtraView[] {
  return (extraFields || [])
    .map((field) => {
      const value = formatFieldText(row, field);
      if (!value) return null;
      const raw = row[field];
      const firstValue = Array.isArray(raw) ? raw[0] : raw;
      const showsTag = fieldShowsAsTag(field);
      const { effect: tagEffect, round: tagRound } = getTagElProps(field);
      return {
        field,
        label: fieldMetaByField.value[field]?.label || field,
        value,
        asTag: showsTag,
        tagEffect,
        tagRound,
        tagType: showsTag ? getOptionTagType(field, firstValue) : undefined,
        color: showsTag ? getOptionColor(field, firstValue) : undefined,
      };
    })
    .filter(Boolean) as CardExtraView[];
}

const AVATAR_COLORS = [
  '#4e83fd',
  '#36b37e',
  '#ff991f',
  '#f54a45',
  '#8777d9',
  '#00b8d9',
];

function getAvatarColor(name: string): string {
  let hash = 0;
  for (let i = 0; i < name.length; i++) {
    hash = name.charCodeAt(i) + ((hash << 5) - hash);
  }
  return AVATAR_COLORS[Math.abs(hash) % AVATAR_COLORS.length]!;
}

function shouldShowCardCover(row: Record<string, any>, coverField?: string): boolean {
  return (
    cardDisplayConfig.value.showCover !== false &&
    !!getCardCoverText(row, coverField)
  );
}

function getColumnColor(column: KanbanColumnView): string {
  if (column.color) return column.color;
  const option = groupFieldOptions.value.find(
    (item: any) =>
      normalizeOptionValue(item?.value ?? item?.key) === column.key,
  );
  return option?.color || '#bbbfc4';
}

function toggleCollapse(colKey: string) {
  const next = new Set(collapsedCols.value);
  if (next.has(colKey)) next.delete(colKey);
  else next.add(colKey);
  collapsedCols.value = next;
}

function buildFormPath(action: string, id?: string, useLayout = false) {
  const match = route.path.match(/^\/app\/([^/]+)/);
  const devMatch = route.path.match(/^\/app-dev\/([^/]+)/);
  const pathType = useLayout ? 'form-layout' : 'form-render';

  let basePath: string;
  if (match && match[1]) {
    basePath = `/app/${match[1]}/${pathType}/${props.formCode}`;
  } else if (devMatch && devMatch[1]) {
    basePath = `/app-dev/${devMatch[1]}/${pathType}/${props.formCode}`;
  } else {
    basePath = `/${pathType}/${props.formCode}`;
  }
  return id ? `${basePath}/${action}/${id}` : `${basePath}/${action}`;
}

function buildViewReturnPath() {
  if (!props.viewId) return '';
  const match = route.path.match(/^\/app\/([^/]+)/);
  const devMatch = route.path.match(/^\/app-dev\/([^/]+)/);
  if (match?.[1]) {
    return `/app/${match[1]}/form-render/${props.formCode}/v/${props.viewId}`;
  }
  if (devMatch?.[1]) {
    return `/app-dev/${devMatch[1]}/form-render/${props.formCode}/v/${props.viewId}`;
  }
  return `/form-render/${props.formCode}/v/${props.viewId}`;
}

function buildAddNavigationQuery(defaultData: Record<string, any>) {
  const query = buildDefaultFormRouteQuery(defaultData);
  const returnPath = buildViewReturnPath();
  if (returnPath) {
    query.returnPath = returnPath;
  }
  return query;
}

function openAddDialog(column?: KanbanColumnView) {
  const groupField = kanbanConfig.value.groupField;
  const value = getGroupFieldValue(column?.key);
  const defaultData =
    groupField && value !== undefined ? { [groupField]: value } : {};
  const containerType = kanbanConfig.value.containerType;
  const query = buildAddNavigationQuery(defaultData);

  if (containerType === 'page') {
    const path = buildFormPath('add');
    if (kanbanConfig.value.page.openInNewTab) {
      const url = new URL(path, window.location.origin);
      Object.entries(query).forEach(([key, val]) => {
        url.searchParams.set(key, val);
      });
      window.open(url.toString(), '_blank');
    } else {
      void router.push({ path, query });
    }
    return;
  }

  if (containerType === 'layout') {
    // 看板视图无列表 Layout 条件渲染宿主，统一走路由 Layout 页面
    void router.push({
      path: buildFormPath('add', undefined, true),
      query,
    });
    return;
  }

  addDefaultFormData.value = defaultData;
  formDialogMode.value = 'add';
  editingId.value = null;
  formDialogVisible.value = true;
}

function buildRecordNavigationQuery() {
  const returnPath = buildViewReturnPath();
  return returnPath ? { returnPath } : {};
}

function openRecordDialog(row: Record<string, any>, mode: 'edit' | 'view') {
  if (getRowPk(row, pkField.value) == null) return;
  const containerType = kanbanConfig.value.containerType;
  const query = buildRecordNavigationQuery();
  const recordId = String(getRowPk(row, pkField.value));

  if (containerType === 'page') {
    const path = buildFormPath(mode, recordId);
    if (kanbanConfig.value.page.openInNewTab) {
      const url = new URL(path, window.location.origin);
      Object.entries(query).forEach(([key, val]) => {
        url.searchParams.set(key, val);
      });
      window.open(url.toString(), '_blank');
    } else {
      void router.push({ path, query });
    }
    return;
  }

  if (containerType === 'layout') {
    void router.push({
      path: buildFormPath(mode, recordId, true),
      query,
    });
    return;
  }

  addDefaultFormData.value = {};
  formDialogMode.value = mode;
  editingId.value = recordId;
  formDialogVisible.value = true;
}

function handleCardClick(row: Record<string, any>) {
  if (cardDragMoved.value) {
    cardDragMoved.value = false;
    return;
  }
  if (formPermissions.value.edit) {
    openRecordDialog(row, 'edit');
    return;
  }
  if (formPermissions.value.view) {
    openRecordDialog(row, 'view');
  }
}

function handleCardDragStart(
  event: DragEvent,
  row: Record<string, any>,
  columnKey: string,
) {
  if (!canDragCards.value || getRowPk(row, pkField.value) == null) {
    event.preventDefault();
    return;
  }
  cardDragMoved.value = false;
  draggingRecordId.value = String(getRowPk(row, pkField.value));
  draggingFromColKey.value = columnKey;
  if (event.dataTransfer) {
    event.dataTransfer.effectAllowed = 'move';
    event.dataTransfer.setData('text/plain', String(getRowPk(row, pkField.value)));
  }
}

function handleCardDragEnd() {
  draggingRecordId.value = null;
  draggingFromColKey.value = null;
  dragOverColKey.value = null;
}

function handleColDragOver(event: DragEvent, columnKey: string) {
  if (!canDragCards.value || !draggingRecordId.value) return;
  event.preventDefault();
  dragOverColKey.value = columnKey;
}

function handleColDragLeave(event: DragEvent, columnKey: string) {
  if (dragOverColKey.value === columnKey) {
    const currentTarget = event.currentTarget as HTMLElement | null;
    const relatedTarget = event.relatedTarget as Node | null;
    if (currentTarget && relatedTarget && currentTarget.contains(relatedTarget)) {
      return;
    }
    dragOverColKey.value = null;
  }
}

async function moveCardToColumn(
  recordId: string,
  sourceColumnKey: string,
  targetColumnKey: string,
) {
  if (sourceColumnKey === targetColumnKey || cardMoving.value) return;

  const groupField = kanbanConfig.value.groupField;
  const item = listItems.value.find((row) => String(getRowPk(row, pkField.value)) === recordId);
  if (!item) return;

  const previousValue = item[groupField];
  const nextValue = getGroupFieldValue(targetColumnKey);

  item[groupField] = nextValue ?? null;
  cardMoving.value = true;
  try {
    await updateFormDataApi(props.formCode, recordId, {
      main: {
        [groupField]: nextValue ?? null,
      },
    });
    ElMessage.success($t('common.updateSuccess'));
  } catch (error: any) {
    item[groupField] = previousValue;
    ElMessage.error(
      error?.message || $t('form-manager.views.kanbanRuntime.moveFailed'),
    );
    await loadData();
  } finally {
    cardMoving.value = false;
  }
}

function handleColDrop(event: DragEvent, targetColumnKey: string) {
  event.preventDefault();
  const recordId = draggingRecordId.value;
  const sourceColumnKey = draggingFromColKey.value;
  if (!recordId || !sourceColumnKey) {
    handleCardDragEnd();
    return;
  }

  cardDragMoved.value = true;
  void moveCardToColumn(recordId, sourceColumnKey, targetColumnKey);
  handleCardDragEnd();
}

async function handleDataSaved() {
  await loadData();
}

function buildSearchParams() {
  return buildFilterQueryParamsFromValues(searchForm.value, searchFields.value);
}

function buildListQueryParams() {
  const params: Record<string, any> = {
    page: 1,
    pageSize: Number(kanbanConfig.value.pageSize || 200),
    ...buildSearchParams(),
    ...buildDefaultFiltersQueryParam(
      kanbanConfig.value.dataQuery,
      getDefaultFilterContext(userStore),
    ),
  };

  const defaultSort = kanbanConfig.value.dataQuery.defaultSort;
  if (Array.isArray(defaultSort) && defaultSort.length > 0) {
    const validSorts = defaultSort.filter((item) => item.field);
    if (validSorts.length > 0) {
      params.sortFields = validSorts.map((item) => item.field).join(',');
      params.sortOrders = validSorts.map((item) => item.order).join(',');
    }
  }

  return params;
}

function handleSearch() {
  void loadData();
}

function handleResetSearch() {
  searchForm.value = {};
  void loadData();
}

async function loadData() {
  if (!props.formCode) return;
  loading.value = true;
  try {
    const [form, listRes, permissions] = await Promise.all([
      getFormByCodeApi(props.formCode),
      getFormDataListApi(props.formCode, buildListQueryParams()) as Promise<FormDataListResponse>,
      getFormPermissionsApi(props.formCode),
    ]);
    formMeta.value = form;
    fieldMeta.value = collectFieldMeta(form);
    listItems.value = Array.isArray(listRes?.items) ? listRes.items : [];
    formPermissions.value = permissions;
  } finally {
    loading.value = false;
  }
}

watch(
  () => [props.formCode, props.viewConfig],
  () => {
    void loadData();
  },
  { deep: true, immediate: true },
);
</script>

<template>
  <div class="box-border h-full min-w-0 max-w-full overflow-hidden">
    <div
      v-if="!hasRequiredConfig"
      v-loading="loading"
      class="text-muted-foreground flex h-full items-center justify-center text-sm"
    >
      {{ $t('form-manager.views.kanbanRuntime.configRequired') }}
    </div>

    <div
      v-else
      v-loading="loading"
      class="box-border flex h-full min-h-0 min-w-0 max-w-full flex-col overflow-hidden px-3 pt-3"
    >
      <div
        v-if="headerSearchFields.length > 0"
        class="bg-card mb-3 flex shrink-0 items-center justify-between rounded-[8px] px-6 py-3"
      >
        <div class="flex items-center gap-3">
            <template v-for="field in headerSearchFields" :key="field.field">
              <ElInput
                v-if="!field.component || field.component === 'input'"
                v-model="searchForm[field.field]"
                :placeholder="field.label"
                clearable
                class="w-40"
                @keyup.enter="handleSearch"
                @clear="handleSearch"
              />
              <ElSelect
                v-else-if="field.component === 'select'"
                v-model="searchForm[field.field]"
                :placeholder="field.label"
                clearable
                :filterable="isQuerySelectFilterable(field)"
                :multiple="field.multiple"
                collapse-tags
                collapse-tags-tooltip
                class="min-w-56"
                @change="handleSearch"
                @clear="handleSearch"
              >
                <ElOption
                  v-for="opt in field.options"
                  :key="opt.value"
                  :label="opt.label"
                  :value="opt.value"
                />
              </ElSelect>
              <ElDatePicker
                v-else-if="
                  field.component === 'date' ||
                  field.component === 'date-picker'
                "
                v-model="searchForm[field.field]"
                :type="
                  field.type === 'range'
                    ? field.showTime
                      ? 'datetimerange'
                      : 'daterange'
                    : field.showTime
                      ? 'datetime'
                      : 'date'
                "
                :placeholder="field.label"
                :start-placeholder="$t('common.startDate')"
                :end-placeholder="$t('common.endDate')"
                :format="
                  field.showTime ? 'YYYY-MM-DD HH:mm:ss' : 'YYYY-MM-DD'
                "
                :value-format="
                  field.showTime ? 'YYYY-MM-DD HH:mm:ss' : 'YYYY-MM-DD'
                "
                clearable
                class="min-w-56"
                @change="handleSearch"
                @clear="handleSearch"
              />
              <UserSelector
                v-else-if="
                  field.component === 'user-selector' ||
                  field.component === 'user-select'
                "
                v-model="searchForm[field.field]"
                :placeholder="field.label"
                multiple
                clearable
                collapse-tags
                collapse-tags-tooltip
                class="min-w-56"
                @change="handleSearch"
              />
              <DeptSelector
                v-else-if="
                  field.component === 'dept-selector' ||
                  field.component === 'dept-select' ||
                  field.component === 'department-selector'
                "
                v-model="searchForm[field.field]"
                :placeholder="field.label"
                multiple
                clearable
                collapse-tags
                collapse-tags-tooltip
                class="w-48"
                @change="handleSearch"
              />
              <PostSelector
                v-else-if="
                  field.component === 'post-selector' ||
                  field.component === 'post-select' ||
                  field.component === 'position-selector'
                "
                v-model="searchForm[field.field]"
                :placeholder="field.label"
                multiple
                clearable
                collapse-tags
                collapse-tags-tooltip
                class="w-48"
                @change="handleSearch"
              />
              <FormSelector
                v-else-if="
                  field.component === 'form-selector' ||
                  field.originalComponent === 'form-selector'
                "
                v-model="searchForm[field.field]"
                :form-code="field.formCode"
                :value-field="field.valueField || 'id'"
                :label-field="field.labelField || 'name'"
                :placeholder="field.label"
                multiple
                clearable
                class="min-w-56"
                @change="handleSearch"
              />
              <TableSelector
                v-else-if="
                  field.component === 'table-selector' ||
                  field.originalComponent === 'table-selector'
                "
                v-model="searchForm[field.field]"
                :data-source-type="field.dataSourceType || 'static'"
                :form-code="field.formCode"
                :dict-code="field.dictCode"
                :data-source-code="field.dataSourceCode"
                :value-field="field.valueField || 'id'"
                :label-field="field.labelField || 'name'"
                :columns="field.columns"
                :search-fields="field.searchFields"
                :placeholder="field.label"
                multiple
                clearable
                class="min-w-56"
                @change="handleSearch"
              />
              <ElInput
                v-else
                v-model="searchForm[field.field]"
                :placeholder="field.label"
                clearable
                class="w-40"
                @keyup.enter="handleSearch"
                @clear="handleSearch"
              />
          </template>
          </div>
          <div class="flex items-center gap-2">
            <ElButton type="primary" @click="handleSearch">
              {{ $t('common.search') }}
            </ElButton>
            <ElButton @click="handleResetSearch">
              {{ $t('common.reset') }}
            </ElButton>
            <ElButton
              v-if="formPermissions.add"
              type="primary"
              @click="openAddDialog()"
            >
              <template #icon>
                <CirclePlus class="size-4" />
              </template>
              {{ $t('common.add') }}
            </ElButton>
          </div>
      </div>

      <div class="kanban-page-shell min-h-0 min-w-0 flex-1 overflow-hidden rounded-[8px]">
      <ElEmpty
        v-if="!loading && columnViews.length === 0"
        :description="$t('form-manager.views.kanbanRuntime.noLanes')"
      >
        <ElButton
          v-if="formPermissions.add"
          type="primary"
          @click="openAddDialog()"
        >
          <template #icon>
            <CirclePlus class="size-4" />
          </template>
          {{ $t('form-manager.views.kanbanRuntime.addFirstCard') }}
        </ElButton>
      </ElEmpty>

      <div v-else class="kanban-root">
        <div class="kanban-columns-scroll">
          <div class="kanban-columns">
          <div
            v-for="column in columnViews"
            :key="column.key"
            class="kanban-column"
            :class="{
              'is-collapsed': collapsedCols.has(column.key),
              'is-drag-over': dragOverColKey === column.key,
            }"
            @dragover="handleColDragOver($event, column.key)"
            @dragleave="handleColDragLeave($event, column.key)"
            @drop="handleColDrop($event, column.key)"
          >
            <div
              v-if="collapsedCols.has(column.key)"
              class="collapsed-column"
              @click="toggleCollapse(column.key)"
            >
              <ChevronRight class="collapse-icon" />
              <span
                class="collapsed-dot"
                :style="{ background: getColumnColor(column) }"
              />
              <span class="collapsed-label">{{ column.label }}</span>
              <span
                v-if="kanbanConfig.showCount !== false"
                class="collapsed-count"
              >
                {{ column.cards.length }}
              </span>
            </div>

            <template v-else>
              <div class="column-header">
                <div
                  class="collapse-btn"
                  @click.stop="toggleCollapse(column.key)"
                >
                  <ChevronDown class="collapse-icon" />
                </div>
                <span
                  class="column-dot"
                  :style="{ background: getColumnColor(column) }"
                />
                <span class="column-title">{{ column.label }}</span>
                <span
                  v-if="kanbanConfig.showCount !== false"
                  class="column-count"
                >
                  {{ column.cards.length }}
                </span>
              </div>

              <div class="column-body">
                <div v-if="column.cards.length === 0" class="column-empty">
                  {{ $t('common.noData') }}
                </div>

                <template v-else>
                  <div
                    v-for="row in column.cards"
                    :key="String(getRowPk(row, pkField.value) || `${column.key}-${getCardTitle(row)}`)"
                    class="kanban-card"
                    :class="{
                      'is-dragging': draggingRecordId === String(getRowPk(row, pkField.value)),
                      'is-draggable': canDragCards,
                    }"
                    :draggable="canDragCards"
                    @click="handleCardClick(row)"
                    @dragstart="handleCardDragStart($event, row, column.key)"
                    @dragend="handleCardDragEnd"
                  >
                    <div
                      class="card-accent"
                      :style="{ background: getColumnColor(column) }"
                    />
                    <div class="card-content">
                      <SharedCardBlocksRenderer
                        :blocks="cardBlocks"
                        :row="row"
                        :title-field="kanbanConfig.titleField"
                        :show-field-labels="cardDisplayConfig.showFieldLabels"
                        :show-cover="cardDisplayConfig.showCover"
                        :resolve-field-props="getFieldProps"
                        :resolve-field-meta="(field) => fieldMetaByField[field]"
                        :is-user-selector-field="isUserComponentField"
                      >
                        <template #cover="{ field, row: coverRow, isUserAvatar, coverText, rawValue }">
                          <template v-if="field">
                            <UserAvatar
                              v-if="isUserAvatar"
                              :user-id="String(rawValue)"
                              :size="28"
                              :font-size="12"
                              :shadow="false"
                              :show-popover="false"
                              auto-load
                              class="card-avatar-user flex-shrink-0"
                            />
                            <CardFileImage
                              v-else-if="
                                isCardFileImageField(field) &&
                                getCardFileImageRawValue(coverRow, field)
                              "
                              :value="getCardFileImageRawValue(coverRow, field)"
                              :form-code="formCode"
                              :record-pk="getRowPk(coverRow, pkField)"
                              :size="28"
                              class="flex-shrink-0"
                            />
                            <span
                              v-else-if="coverText"
                              class="card-avatar"
                              :class="{ 'is-square': !coverShowsAvatar(field) }"
                              :style="{
                                background: getAvatarColor(String(coverText || '')),
                              }"
                            >
                              {{ String(coverText || '-').charAt(0) }}
                            </span>
                          </template>
                        </template>

                        <template #title="{ text, row: titleRow, field }">
                          <CardFileImage
                            v-if="
                              field &&
                              isCardFileImageField(field) &&
                              getCardFileImageRawValue(titleRow, field)
                            "
                            :value="getCardFileImageRawValue(titleRow, field)"
                            :form-code="formCode"
                            :record-pk="getRowPk(titleRow, pkField)"
                            :size="20"
                          />
                          <template v-else>{{ text }}</template>
                        </template>
                      </SharedCardBlocksRenderer>
                    </div>
                  </div>
                </template>

                <div
                  v-if="formPermissions.add"
                  class="column-add-btn"
                  @click="openAddDialog(column)"
                >
                  <Plus class="add-icon" />
                  <span>{{ $t('form-manager.views.kanbanRuntime.addCard') }}</span>
                </div>
              </div>
            </template>
          </div>
          </div>
        </div>
      </div>
      </div>
    </div>

    <FormDataDialog
      v-if="formMeta && usesDialogContainer"
      v-model="formDialogVisible"
      :mode="formDialogMode"
      :form-code="formCode"
      :form-config="formMeta.form_config"
      :edit-id="editingId"
      :pk-field="pkField"
      :default-form-data="addDefaultFormData"
      :container-type="dialogContainerType"
      :dialog-config="kanbanConfig.dialog"
      :drawer-config="kanbanConfig.drawer"
      :show-confirm-button="kanbanConfig.showConfirmButton"
      :after-save-action="kanbanConfig.afterSaveAction"
      :form-type="formMeta.form_type"
      @saved="handleDataSaved"
    />
  </div>
</template>

<style scoped>
.kanban-page-shell {
  position: relative;
  width: 100%;
  min-width: 0;
}

.kanban-root {
  position: absolute;
  inset: 0;
  min-width: 0;
  min-height: 0;
  overflow: hidden;
}

.kanban-columns-scroll {
  position: absolute;
  inset: 0;
  overflow-x: auto;
  overflow-y: hidden;
  min-width: 0;
}

.kanban-columns {
  display: flex;
  flex-wrap: nowrap;
  align-items: stretch;
  gap: 12px;
  box-sizing: border-box;
  width: max-content;
  min-width: 100%;
  height: 100%;
  padding-bottom: 4px;
}

.kanban-column {
  flex: none;
  box-sizing: border-box;
  width: 280px;
  min-width: 280px;
  max-width: 280px;
  display: flex;
  flex-direction: column;
  height: 100%;
  min-height: 0;
  overflow: hidden;
  border-radius: 8px;
  background: var(--el-fill-color-lighter);
}

.kanban-column.is-collapsed {
  width: 40px;
  min-width: 40px;
  max-width: 40px;
  cursor: pointer;
}

.kanban-column.is-drag-over {
  box-shadow: 0 0 0 2px var(--el-color-primary);
}

.collapsed-column {
  display: flex;
  flex: 1;
  flex-direction: column;
  align-items: center;
  gap: 8px;
  padding: 12px 8px;
  cursor: pointer;
  min-height: 100%;
}

.collapse-icon {
  width: 14px;
  height: 14px;
  color: var(--el-text-color-placeholder);
}

.collapsed-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  flex-shrink: 0;
}

.collapsed-label {
  writing-mode: vertical-rl;
  font-size: 12px;
  font-weight: 500;
  color: var(--el-text-color-primary);
  letter-spacing: 2px;
}

.collapsed-count {
  font-size: 11px;
  color: var(--el-text-color-secondary);
  background: var(--el-fill-color);
  padding: 1px 5px;
  border-radius: 8px;
}

.column-header {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 10px 12px;
  flex-shrink: 0;
}

.collapse-btn {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 20px;
  height: 20px;
  border-radius: 4px;
  cursor: pointer;
  transition: background 0.15s;
  flex-shrink: 0;
}

.collapse-btn:hover {
  background: var(--el-fill-color);
}

.column-dot {
  width: 10px;
  height: 10px;
  border-radius: 50%;
  flex-shrink: 0;
}

.column-title {
  font-size: 13px;
  font-weight: 600;
  color: var(--el-text-color-primary);
  flex: 1;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.column-count {
  font-size: 11px;
  color: var(--el-text-color-secondary);
  background: var(--el-fill-color);
  padding: 1px 6px;
  border-radius: 8px;
  flex-shrink: 0;
}

.column-body {
  flex: 1 1 0;
  min-height: 0;
  overflow-x: hidden;
  overflow-y: auto;
  overscroll-behavior: contain;
  padding: 0 8px 8px;
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.column-empty {
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 24px 0;
  font-size: 12px;
  color: var(--el-text-color-placeholder);
}

.kanban-card {
  display: flex;
  flex-shrink: 0;
  border-radius: 6px;
  overflow: hidden;
  cursor: pointer;
  user-select: none;
  background: var(--el-bg-color);
  box-shadow: 0 1px 2px rgb(0 0 0 / 6%);
  transition: box-shadow 0.15s, transform 0.1s, opacity 0.15s;
}

.kanban-card.is-draggable {
  cursor: grab;
}

.kanban-card.is-draggable:active {
  cursor: grabbing;
}

.kanban-card.is-dragging {
  opacity: 0.45;
}

.kanban-card:hover {
  box-shadow: 0 3px 8px rgb(0 0 0 / 10%);
  transform: translateY(-1px);
}

.card-accent {
  width: 3px;
  flex-shrink: 0;
}

.card-content {
  flex: 1;
  padding: 10px 12px;
  min-width: 0;
}

.card-header-row {
  display: flex;
  align-items: flex-start;
  gap: 8px;
}

.card-avatar {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 28px;
  height: 28px;
  border-radius: 50%;
  flex-shrink: 0;
  color: #fff;
  font-size: 12px;
  font-weight: 600;
}

.card-avatar.is-square {
  border-radius: 6px;
}

.card-header-text {
  min-width: 0;
}

.card-title {
  font-size: 13px;
  font-weight: 600;
  color: var(--el-text-color-primary);
  line-height: 1.4;
  word-break: break-word;
}

.card-subtitle {
  margin-top: 2px;
  font-size: 12px;
  color: var(--el-text-color-secondary);
  line-height: 1.35;
  word-break: break-word;
}

.card-description {
  margin-top: 8px;
  font-size: 12px;
  color: var(--el-text-color-regular);
  line-height: 1.45;
  display: -webkit-box;
  -webkit-line-clamp: 3;
  line-clamp: 3;
  -webkit-box-orient: vertical;
  overflow: hidden;
  word-break: break-word;
}

.card-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
  margin-top: 8px;
}

.card-tag-text {
  font-size: 12px;
  color: var(--el-text-color-regular);
  word-break: break-word;
}

.card-extra-fields {
  margin-top: 8px;
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.card-field-row {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 12px;
  line-height: 1.4;
  min-width: 0;
}

.card-field-label {
  flex-shrink: 0;
  color: var(--el-text-color-secondary);
}

.card-field-label::after {
  content: ':';
}

.card-field-text {
  color: var(--el-text-color-regular);
  word-break: break-word;
}

.card-footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  margin-top: 10px;
  padding-top: 8px;
  /* border-top: 1px solid var(--el-border-color-lighter); */
}

.card-footer-text {
  font-size: 11px;
  color: var(--el-text-color-secondary);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.column-add-btn {
  display: flex;
  align-items: center;
  gap: 4px;
  padding: 8px 12px;
  font-size: 12px;
  color: var(--el-text-color-placeholder);
  cursor: pointer;
  transition: color 0.15s;
  flex-shrink: 0;
}

.column-add-btn:hover {
  color: var(--el-color-primary);
}

.add-icon {
  width: 14px;
  height: 14px;
}
</style>
