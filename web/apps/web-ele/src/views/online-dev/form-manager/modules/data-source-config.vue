<script lang="ts" setup>
import type {
  ColumnInfo,
  DatabaseConfig,
} from '#/api/core/database-manager';

import { computed, nextTick, onMounted, ref } from 'vue';

import {
  Copy,
  Database,
  Edit,
  Eye,
  FilePlus,
  Link2,
  Plus,
  RefreshCw,
  Sparkles,
  Trash2,
} from '@vben/icons';
import { $t } from '@vben/locales';

import {
  ElAlert,
  ElButton,
  ElCheckbox,
  ElIcon,
  ElInput,
  ElInputNumber,
  ElMessage,
  ElMessageBox,
  ElOption,
  ElPopconfirm,
  ElScrollbar,
  ElSelect,
  ElSplitter,
  ElSplitterPanel,
  ElTag,
  ElTooltip,
  ElTree,
} from 'element-plus';

import {
  createSchemaApi,
  executeDDLApi,
  getDatabaseConfigsApi,
  getDatabasesApi,
  getSchemasApi,
  getTableColumnsApi,
  getTablesApi,
} from '#/api/core/database-manager';
import { DatabaseTreeNodeIcon } from '#/components/database-tree-node-icon';
import { DatabaseTreeNodeLabel } from '#/components/database-tree-node-label';
import {
  buildDropTableSql,
  quoteIdentifier,
  quoteTable,
} from '#/views/_core/database-manager/utils/sql-identifier';
import {
  hasSchemaLayer,
  isOracleLikeDbType,
  normalizeDbType as normalizeEngineDbType,
} from '#/views/_core/database-manager/utils/db-type-capabilities';
import {
  getDataTypesByDbType,
  normalizeDbType,
  typeHasLength as typeHasLengthUtil,
  typeHasPrecision as typeHasPrecisionUtil,
} from '#/utils/database-types';

import CreateTableModal from '../../../_core/database-manager/modules/create-table-modal.vue';
import TableEditorModal from '../../../_core/database-manager/modules/table-editor-modal.vue';
import FormAISchemaPanel from '#/components/form-ai-assistant/FormAISchemaPanel.vue';
import type { AIFormTableConfig } from '#/api/online-dev/form-manager';

// 树节点类型
interface TreeNode {
  id: string;
  label: string;
  type: 'connection' | 'database' | 'schema' | 'table';
  isLeaf: boolean;
  meta?: {
    database?: string;
    dbName?: string;
    dbType?: string;
    schema?: string;
    table?: string;
    /** 该节点是视图（只读数据源） */
    isView?: boolean;
  };
  children?: TreeNode[];
}

// 表配置类型
export interface TableConfig {
  id: string;
  type: 'main' | 'sub'; // 主表 / 从表
  tableName: string; // 表名
  alias: string; // 别名
  /** 数据源对象类型：table 基表 / view 视图（只读） */
  objectType?: 'table' | 'view';
  foreignKey?: string; // 外键字段（从表需要）
  relatedField?: string; // 关联主表字段（从表需要）
  relationType?: 'one-to-many' | 'one-to-one'; // 关联类型
  /** 主键生成策略：auto_uuid | db_default | form_field */
  pkStrategy?: 'auto_uuid' | 'db_default' | 'form_field';
  fields: TableField[]; // 表字段列表
  meta?: {
    // 数据库元信息
    database?: string;
    dbName?: string;
    dbType?: string;
    schema?: string;
  };
}

export interface TableField {
  name: string; // 字段名
  type: string; // 字段类型
  comment: string; // 字段注释
  nullable: boolean; // 是否可空
  isPrimaryKey: boolean; // 是否主键
  maxLength?: number; // 最大长度 (varchar/char)
  precision?: number; // 数值精度
  scale?: number; // 小数位数
  uniqueCheck?: boolean; // 唯一性检查
}

// 右键菜单项类型
interface ContextMenuItem {
  label: string;
  icon: any;
  action: () => void;
  divided?: boolean;
  danger?: boolean;
}

// Props
interface Props {
  modelValue: TableConfig[];
  workflowMode?: boolean; // 工作流模式：隐藏左侧数据库树，主表/从表可编辑
}

const props = withDefaults(defineProps<Props>(), {
  workflowMode: false,
});

const emit = defineEmits<{
  'update:modelValue': [value: TableConfig[]];
}>();

// 内部数据
const tables = computed({
  get: () => props.modelValue,
  set: (val) => emit('update:modelValue', val),
});

// 树相关
const treeRef = ref();
const treeData = ref<TreeNode[]>([]);
const loading = ref(false);
const defaultExpandedKeys = ref<string[]>([]);

// 树配置
const treeProps = {
  label: 'label',
  children: 'children',
  isLeaf: 'isLeaf',
};

// 当前选中的表节点（用于显示字段预览）
const selectedTableNode = ref<null | TreeNode>(null);
const previewFields = ref<TableField[]>([]);
const previewLoading = ref(false);

// 右键菜单
const contextMenuVisible = ref(false);
const contextMenuStyle = ref({ left: '0px', top: '0px' });
const contextMenuNode = ref<null | TreeNode>(null);

// 创建表Modal
const createTableModalVisible = ref(false);
const createTableData = ref({
  dbName: '',
  database: '',
  schema: '',
  dbType: '',
});
/** 打开建表弹窗时的树节点 id，避免依赖 contextMenuNode 刷新错节点 */
const createTableRefreshNodeId = ref('');
/** 打开表设计器时需刷新的父节点 id（schema 或 database） */
const tableEditorRefreshNodeId = ref('');

// 编辑表Modal
const tableEditorModalVisible = ref(false);
const tableEditorData = ref({
  dbName: '',
  database: '',
  schema: '',
  tableName: '',
  dbType: '',
});

// AI 辅助设计
const aiPanelVisible = ref(false);

// 获取主表
const mainTable = computed(() => tables.value.find((t) => t.type === 'main'));

// 获取从表列表
const subTables = computed(() => tables.value.filter((t) => t.type === 'sub'));

// 主表字段列表（用于从表关联选择）
const mainTableFields = computed(() => {
  if (!mainTable.value) return [];
  return mainTable.value.fields.map((f) => f.name);
});

// 过滤后的主表字段列表（工作流模式下过滤系统字段）
const filteredMainTableFields = computed(() => {
  if (!mainTable.value) return [];
  if (props.workflowMode) {
    // 工作流模式下过滤掉系统字段
    return mainTable.value.fields.filter(
      (f) => !SYSTEM_FIELDS.includes(f.name),
    );
  }
  return mainTable.value.fields;
});

// 过滤从表字段（工作流模式下过滤系统字段）
function getFilteredSubTableFields(subTable: TableConfig): TableField[] {
  if (props.workflowMode) {
    return subTable.fields.filter((f) => !SYSTEM_FIELDS.includes(f.name));
  }
  return subTable.fields;
}

// 根据数据库类型获取数据类型列表
const fieldTypes = computed(() => {
  // 工作流模式下默认使用 PostgreSQL 类型
  const dbType = mainTable.value?.meta?.dbType?.toLowerCase() || 'postgresql';
  return getDataTypesByDbType(dbType);
});

// 判断字段类型是否需要长度
function typeHasLength(type: string): boolean {
  return typeHasLengthUtil(fieldTypes.value, type);
}

// 判断字段类型是否需要精度（小数位）
function typeHasPrecision(type: string): boolean {
  return typeHasPrecisionUtil(fieldTypes.value, type);
}

type PkStrategy = NonNullable<TableConfig['pkStrategy']>;

const PK_STRATEGY_OPTIONS: { value: PkStrategy; labelKey: string }[] = [
  { value: 'auto_uuid', labelKey: 'form-manager.dataSource.pkStrategyAutoUuid' },
  { value: 'db_default', labelKey: 'form-manager.dataSource.pkStrategyDbDefault' },
  { value: 'form_field', labelKey: 'form-manager.dataSource.pkStrategyFormField' },
];

function resolvePkFieldName(fields: TableField[]): string {
  const pks = fields.filter((f) => f.isPrimaryKey).map((f) => f.name).filter(Boolean);
  if (pks.length === 1) return pks[0]!;
  if (pks.includes('id')) return 'id';
  return pks[0] || 'id';
}

function defaultPkStrategy(fields: TableField[], explicit?: PkStrategy): PkStrategy {
  if (explicit) return explicit;
  return resolvePkFieldName(fields) === 'id' ? 'auto_uuid' : 'form_field';
}

function ensureTablePkStrategy(table: TableConfig) {
  if (!table.pkStrategy) {
    table.pkStrategy = defaultPkStrategy(table.fields);
  }
}

/** 主键单列互斥 */
function handlePrimaryKeyChange(table: TableConfig, field: TableField, checked: boolean) {
  if (checked) {
    table.fields.forEach((f) => {
      f.isPrimaryKey = f === field;
    });
    field.nullable = false;
    if (!table.pkStrategy) {
      table.pkStrategy = defaultPkStrategy(table.fields);
    } else if (field.name !== 'id' && table.pkStrategy === 'auto_uuid') {
      // 非 id 主键默认更安全的 form_field；用户可再改
      table.pkStrategy = 'form_field';
    }
    // 主表主键变更时，同步子表 relatedField（关联主表字段）
    if (table.type === 'main' && field.name) {
      tables.value.forEach((t) => {
        if (t.type === 'sub') {
          t.relatedField = field.name;
        }
      });
    }
  } else {
    field.isPrimaryKey = false;
  }
}

function getMainPkFieldName(): string {
  const main = tables.value.find((t) => t.type === 'main');
  if (!main) return 'id';
  return resolvePkFieldName(main.fields);
}

// 添加字段（工作流模式）
function addField(table: TableConfig) {
  table.fields.push({
    name: '',
    type: 'varchar',
    comment: '',
    nullable: true,
    isPrimaryKey: false,
    maxLength: 255,
  });
}

// 删除字段（工作流模式）
function removeField(table: TableConfig, index: number) {
  table.fields.splice(index, 1);
}

// 加载数据库配置（根节点：连接列表）
async function loadDatabaseConfigs() {
  loading.value = true;
  try {
    const configs = await getDatabaseConfigsApi();
    treeData.value = configs.map((config) => ({
      id: `conn-${config.db_name}`,
      label: config.display_name || config.name,
      type: 'connection' as const,
      isLeaf: false,
      meta: {
        dbName: config.db_name,
        dbType: config.db_type,
        database: config.database,
        isSystem: config.is_system,
      },
    }));
    defaultExpandedKeys.value = treeData.value.length === 1
      ? [treeData.value[0]!.id]
      : [];
  } catch (error) {
    console.error('Failed to load database configs:', error);
    ElMessage.error($t('form-manager.dataSource.loadConfigFailed'));
  } finally {
    loading.value = false;
  }
}

async function loadDatabases(dbName: string, dbType?: string) {
  try {
    const databases = await getDatabasesApi(dbName);
    return databases.map((db) => ({
      id: `db-${dbName}-${db.name}`,
      label: db.name,
      type: 'database' as const,
      isLeaf: false,
      meta: {
        dbName,
        dbType,
        database: db.name,
      },
    }));
  } catch (error) {
    console.error('Failed to load databases:', error);
    ElMessage.error($t('form-manager.dataSource.loadDatabaseFailed'));
    return [];
  }
}

// 加载Schema列表
async function loadSchemas(dbName: string, database: string, dbType?: string) {
  try {
    const schemas = await getSchemasApi(dbName, database);
    return schemas.map((schema) => ({
      id: `schema-${dbName}-${database}-${schema.name}`,
      label: schema.name,
      type: 'schema' as const,
      isLeaf: false,
      meta: {
        dbName,
        dbType, // 直接使用传入的 dbType
        database,
        schema: schema.name,
      },
    }));
  } catch (error) {
    console.error('Failed to load schemas:', error);
    ElMessage.error($t('form-manager.dataSource.loadSchemaFailed'));
    return [];
  }
}

// 加载表列表
async function loadTables(
  dbName: string,
  database: string,
  schema?: string,
  dbType?: string,
) {
  try {
    const tableList = await getTablesApi(dbName, database, schema, true);

    return tableList.map((table) => ({
      id: `table-${dbName}-${database}-${schema || ''}-${table.table_name}`,
      label: table.table_name,
      type: 'table' as const,
      isLeaf: true,
      meta: {
        dbName,
        dbType,
        database,
        schema: schema || table.schema_name,
        table: table.table_name,
        isView: (table.table_type || '').toUpperCase() === 'VIEW',
      },
    }));
  } catch (error) {
    console.error('Failed to load tables:', error);
    ElMessage.error($t('form-manager.dataSource.loadTableFailed'));
    return [];
  }
}

// 懒加载子节点
async function loadNode(node: any, resolve: any) {
  if (node.level === 0) {
    resolve(treeData.value);
    return;
  }

  const nodeData = node.data as TreeNode;
  const { type, meta } = nodeData;

  if (!meta) {
    resolve([]);
    return;
  }

  try {
    if (type === 'connection' && meta.dbName) {
      const nodes = await loadDatabases(meta.dbName, meta.dbType);
      resolve(nodes);
      return;
    }

    // 数据库节点：加载 Schema 或直接加载表
    if (type === 'database' && meta.dbName && meta.database) {
      const dbType = meta.dbType?.toLowerCase();
      if (hasSchemaLayer(dbType)) {
        // PostgreSQL / SQL Server / Oracle 支持 Schema，先加载 Schema
        const nodes = await loadSchemas(
          meta.dbName,
          meta.database,
          meta.dbType,
        );
        resolve(nodes);
      } else {
        // MySQL 等直接加载表
        const nodes = await loadTables(
          meta.dbName,
          meta.database,
          undefined,
          meta.dbType,
        );
        resolve(nodes);
      }
      return;
    }

    // Schema 节点：加载表
    if (type === 'schema' && meta.dbName && meta.database) {
      const nodes = await loadTables(
        meta.dbName,
        meta.database,
        meta.schema,
        meta.dbType,
      );
      resolve(nodes);
      return;
    }

    resolve([]);
  } catch (error) {
    console.error('Failed to load node:', error);
    ElMessage.error($t('form-manager.dataSource.loadNodeFailed'));
    resolve([]);
  }
}

// 节点点击 - 预览表字段
async function handleNodeClick(data: TreeNode) {
  if (data.type === 'table' && data.meta) {
    selectedTableNode.value = data;
    previewLoading.value = true;

    try {
      const columns = await getTableColumnsApi(
        data.meta.dbName!,
        data.meta.table!,
        data.meta.database,
        data.meta.schema,
      );
      previewFields.value = columns.map((col: ColumnInfo) => ({
        name: col.column_name,
        type: normalizeDbType(col.data_type),
        comment: col.description || '',
        nullable: col.is_nullable,
        isPrimaryKey: col.is_primary_key,
        uniqueCheck: col.is_unique,
      }));
    } catch (error) {
      console.error('Failed to load columns:', error);
      previewFields.value = [];
    } finally {
      previewLoading.value = false;
    }
  }
}

// 生成唯一ID
function generateId() {
  return `table_${Date.now()}_${Math.random().toString(36).slice(2, 9)}`;
}

// 数据权限所需的系统字段
const SYSTEM_FIELDS = [
  'sys_create_datetime',
  'sys_update_datetime',
  'sys_creator_id',
  'sys_modifier_id',
  'sys_dept_id',
  'sort',
];

// 检查表是否缺少系统字段
function checkMissingSystemFields(fields: TableField[]): string[] {
  const fieldNames = new Set(fields.map((f) => f.name));
  return SYSTEM_FIELDS.filter((sf) => !fieldNames.has(sf));
}

// 系统字段注释映射
const SYSTEM_FIELD_COMMENTS: Record<string, string> = {
  sys_create_datetime: '创建时间',
  sys_update_datetime: '更新时间',
  sys_creator_id: '创建人ID',
  sys_modifier_id: '修改人ID',
  sys_dept_id: '部门ID',
  sort: '排序',
};

// 生成添加系统字段的 SQL
function generateAddSystemFieldsSQL(
  tableName: string,
  missingFields: string[],
  dbType: string,
  database?: string,
  schema?: string,
): string {
  const sqlStatements: string[] = [];
  const dbTypeLower = normalizeEngineDbType(dbType || 'postgresql');
  const effectiveSchema =
    schema || (dbTypeLower === 'sqlserver' ? 'dbo' : undefined);
  const fullTableName =
    dbTypeLower === 'mysql' && database
      ? quoteTable(database, tableName, dbTypeLower)
      : quoteTable(effectiveSchema, tableName, dbTypeLower);

  missingFields.forEach((fieldName) => {
    const qf = quoteIdentifier(fieldName, dbTypeLower);
    let fieldDef = '';
    if (
      fieldName === 'sys_create_datetime' ||
      fieldName === 'sys_update_datetime'
    ) {
      if (dbTypeLower === 'mysql') {
        fieldDef = `${qf} DATETIME`;
      } else if (dbTypeLower === 'sqlserver') {
        fieldDef = `${qf} DATETIME2`;
      } else if (isOracleLikeDbType(dbTypeLower)) {
        fieldDef = `${qf} TIMESTAMP`;
      } else {
        fieldDef = `${qf} TIMESTAMP`;
      }
    } else if (fieldName === 'sort') {
      if (dbTypeLower === 'mysql') {
        fieldDef = `${qf} INT DEFAULT 0`;
      } else if (isOracleLikeDbType(dbTypeLower)) {
        fieldDef = `${qf} NUMBER(10) DEFAULT 0`;
      } else {
        fieldDef = `${qf} INTEGER DEFAULT 0`;
      }
    } else if (isOracleLikeDbType(dbTypeLower)) {
      fieldDef = `${qf} VARCHAR2(36 CHAR)`;
    } else if (dbTypeLower === 'mysql') {
      fieldDef = `${qf} VARCHAR(36)`;
    } else if (dbTypeLower === 'sqlserver') {
      fieldDef = `${qf} NVARCHAR(36)`;
    } else {
      fieldDef = `${qf} VARCHAR(36)`;
    }
    sqlStatements.push(`ALTER TABLE ${fullTableName} ADD ${fieldDef};`);

    if (
      dbTypeLower === 'postgresql' ||
      isOracleLikeDbType(dbTypeLower)
    ) {
      const comment = SYSTEM_FIELD_COMMENTS[fieldName] || fieldName;
      sqlStatements.push(
        `COMMENT ON COLUMN ${fullTableName}.${qf} IS '${comment}';`,
      );
    }
  });

  return sqlStatements.join('\n');
}

// 添加主表
async function addMainTable(node: TreeNode) {
  if (node.type !== 'table' || !node.meta) return;

  const isView = node.meta.isView === true;

  // 获取字段
  let fields: TableField[] = [];
  try {
    const columns = await getTableColumnsApi(
      node.meta.dbName!,
      node.meta.table!,
      node.meta.database,
      node.meta.schema,
    );
    fields = columns.map((col: ColumnInfo) => ({
      name: col.column_name,
      type: normalizeDbType(col.data_type),
      comment: col.description || '',
      nullable: col.is_nullable,
      isPrimaryKey: col.is_primary_key,
      uniqueCheck: col.is_unique,
      maxLength: col.character_maximum_length,
      precision: col.numeric_precision,
      scale: col.numeric_scale,
    }));
  } catch (error) {
    console.error('Failed to load columns:', error);
  }

  // 检查是否缺少系统字段（视图不可 ALTER，跳过）
  const missingFields = node.meta.isView
    ? []
    : checkMissingSystemFields(fields);
  if (missingFields.length > 0) {
    try {
      await ElMessageBox.confirm(
        $t('form-manager.dataSource.missingSystemFieldsMessage', {
          fields: missingFields.join(', '),
        }),
        $t('form-manager.dataSource.missingSystemFieldsTitle'),
        {
          confirmButtonText: $t('form-manager.dataSource.autoAddFields'),
          cancelButtonText: $t('form-manager.dataSource.ignoreAndContinue'),
          type: 'warning',
          dangerouslyUseHTMLString: true,
        },
      );

      // 用户点击确认，自动添加缺少的字段
      const sql = generateAddSystemFieldsSQL(
        node.meta.table!,
        missingFields,
        node.meta.dbType || 'postgresql',
        node.meta.database,
        node.meta.schema,
      );

      try {
        const result = await executeDDLApi(node.meta.dbName!, {
          sql,
          database: node.meta.database,
          schema_name: node.meta.schema,
        });

        if (result.success) {
          ElMessage.success(
            $t('form-manager.dataSource.addSystemFieldsSuccess'),
          );
          // 重新获取字段
          const columns = await getTableColumnsApi(
            node.meta.dbName!,
            node.meta.table!,
            node.meta.database,
            node.meta.schema,
          );
          fields = columns.map((col: ColumnInfo) => ({
            name: col.column_name,
            type: normalizeDbType(col.data_type),
            comment: col.description || '',
            nullable: col.is_nullable,
            isPrimaryKey: col.is_primary_key,
            uniqueCheck: col.is_unique,
            maxLength: col.character_maximum_length,
            precision: col.numeric_precision,
            scale: col.numeric_scale,
          }));
        } else {
          ElMessage.error(
            result.message ||
              $t('form-manager.dataSource.addSystemFieldsFailed'),
          );
        }
      } catch (error: any) {
        ElMessage.error(
          error.message || $t('form-manager.dataSource.addSystemFieldsFailed'),
        );
      }
    } catch {
      // 用户点击取消，忽略继续
    }
  }

  // 如果已有主表，先移除
  const existingMainIndex = tables.value.findIndex((t) => t.type === 'main');
  if (existingMainIndex !== -1) {
    tables.value.splice(existingMainIndex, 1);
  }

  tables.value.unshift({
    id: generateId(),
    type: 'main',
    tableName: node.meta.table!,
    alias: node.meta.table!,
    objectType: isView ? 'view' : 'table',
    fields,
    pkStrategy: defaultPkStrategy(fields),
    meta: {
      dbName: node.meta.dbName,
      dbType: node.meta.dbType,
      database: node.meta.database,
      schema: node.meta.schema,
    },
  });

  ElMessage.success(
    $t('form-manager.dataSource.setMainSuccess', { name: node.meta.table }),
  );
}

// 添加从表
async function addSubTable(node: TreeNode) {
  if (node.type !== 'table' || !node.meta) return;

  // 视图只读、无外键，不能作为从表
  if (node.meta.isView) {
    ElMessage.warning($t('form-manager.dataSource.viewCannotBeSubTable'));
    return;
  }

  // 检查是否已添加
  if (tables.value.find((t) => t.tableName === node.meta?.table)) {
    ElMessage.warning($t('form-manager.dataSource.tableAlreadyAdded'));
    return;
  }

  // 获取字段
  let fields: TableField[] = [];
  try {
    const columns = await getTableColumnsApi(
      node.meta.dbName!,
      node.meta.table!,
      node.meta.database,
      node.meta.schema,
    );
    fields = columns.map((col: ColumnInfo) => ({
      name: col.column_name,
      type: normalizeDbType(col.data_type),
      comment: col.description || '',
      nullable: col.is_nullable,
      isPrimaryKey: col.is_primary_key,
      uniqueCheck: col.is_unique,
      maxLength: col.character_maximum_length,
      precision: col.numeric_precision,
      scale: col.numeric_scale,
    }));
  } catch (error) {
    console.error('Failed to load columns:', error);
  }

  // 检查是否缺少系统字段（视图不可 ALTER，跳过）
  const missingFields = node.meta.isView
    ? []
    : checkMissingSystemFields(fields);
  if (missingFields.length > 0) {
    try {
      await ElMessageBox.confirm(
        $t('form-manager.dataSource.missingSystemFieldsMessage', {
          fields: missingFields.join(', '),
        }),
        $t('form-manager.dataSource.missingSystemFieldsTitle'),
        {
          confirmButtonText: $t('form-manager.dataSource.autoAddFields'),
          cancelButtonText: $t('form-manager.dataSource.ignoreAndContinue'),
          type: 'warning',
          dangerouslyUseHTMLString: true,
        },
      );

      // 用户点击确认，自动添加缺少的字段
      const sql = generateAddSystemFieldsSQL(
        node.meta.table!,
        missingFields,
        node.meta.dbType || 'postgresql',
        node.meta.database,
        node.meta.schema,
      );

      try {
        const result = await executeDDLApi(node.meta.dbName!, {
          sql,
          database: node.meta.database,
          schema_name: node.meta.schema,
        });

        if (result.success) {
          ElMessage.success(
            $t('form-manager.dataSource.addSystemFieldsSuccess'),
          );
          // 重新获取字段
          const columns = await getTableColumnsApi(
            node.meta.dbName!,
            node.meta.table!,
            node.meta.database,
            node.meta.schema,
          );
          fields = columns.map((col: ColumnInfo) => ({
            name: col.column_name,
            type: normalizeDbType(col.data_type),
            comment: col.description || '',
            nullable: col.is_nullable,
            isPrimaryKey: col.is_primary_key,
            uniqueCheck: col.is_unique,
            maxLength: col.character_maximum_length,
            precision: col.numeric_precision,
            scale: col.numeric_scale,
          }));
        } else {
          ElMessage.error(
            result.message ||
              $t('form-manager.dataSource.addSystemFieldsFailed'),
          );
        }
      } catch (error: any) {
        ElMessage.error(
          error.message || $t('form-manager.dataSource.addSystemFieldsFailed'),
        );
      }
    } catch {
      // 用户点击取消，忽略继续
    }
  }

  tables.value.push({
    id: generateId(),
    type: 'sub',
    tableName: node.meta.table!,
    alias: node.meta.table!,
    foreignKey: '',
    relatedField: getMainPkFieldName(),
    relationType: 'one-to-many',
    fields,
    pkStrategy: defaultPkStrategy(fields),
    meta: {
      dbName: node.meta.dbName,
      dbType: node.meta.dbType,
      database: node.meta.database,
      schema: node.meta.schema,
    },
  });

  ElMessage.success(
    $t('form-manager.dataSource.addSubSuccess', { name: node.meta.table }),
  );
}

// 移除表
function removeTable(id: string) {
  const index = tables.value.findIndex((t) => t.id === id);
  if (index !== -1) {
    tables.value.splice(index, 1);
  }
}

// 判断表是否已添加
function isTableAdded(tableName: string) {
  return tables.value.some((t) => t.tableName === tableName);
}

// 刷新树
async function refreshTree() {
  await loadDatabaseConfigs();
  ElMessage.success($t('form-manager.dataSource.refreshSuccess'));
}

/** 重新懒加载指定树节点（建表/改表后刷新表列表） */
async function reloadLazyTreeNode(nodeId: string) {
  if (!treeRef.value) {
    return;
  }

  const treeNode = treeRef.value.getNode(nodeId);
  if (!treeNode) {
    return;
  }

  const wasExpanded = treeNode.expanded;
  treeNode.loaded = false;
  treeNode.childNodes = [];

  if (wasExpanded) {
    treeNode.collapse();
    await nextTick();
    await treeNode.expand();
  }
}

// 右键菜单 - 显示
function handleContextMenu(event: Event, data: TreeNode) {
  const mouseEvent = event as MouseEvent;
  mouseEvent.preventDefault();
  contextMenuNode.value = data;
  contextMenuStyle.value = {
    left: `${mouseEvent.clientX}px`,
    top: `${mouseEvent.clientY}px`,
  };
  contextMenuVisible.value = true;
}

// 右键菜单 - 关闭
function closeContextMenu() {
  contextMenuVisible.value = false;
}

// 右键菜单 - 刷新节点
async function handleRefreshNode() {
  if (!contextMenuNode.value || !treeRef.value) {
    closeContextMenu();
    return;
  }

  const node = contextMenuNode.value;

  try {
    const treeNode = treeRef.value.getNode(node.id);
    if (!treeNode) {
      ElMessage.warning($t('form-manager.dataSource.nodeNotFound'));
      closeContextMenu();
      return;
    }

    if (treeNode.expanded) {
      await reloadLazyTreeNode(node.id);
      ElMessage.success($t('form-manager.dataSource.refreshSuccess'));
    } else {
      treeNode.loaded = false;
      treeNode.childNodes = [];
      ElMessage.success($t('form-manager.dataSource.refreshNodeSuccess'));
    }
  } catch (error) {
    console.error('刷新节点失败:', error);
    ElMessage.error($t('form-manager.dataSource.refreshNodeFailed'));
  }

  closeContextMenu();
}

// 右键菜单 - 复制名称
function handleCopyName() {
  if (contextMenuNode.value) {
    navigator.clipboard.writeText(contextMenuNode.value.label);
    ElMessage.success($t('form-manager.dataSource.copyToClipboard'));
  }
  closeContextMenu();
}

// 右键菜单 - 查看字段
function handleViewFields() {
  if (contextMenuNode.value) {
    handleNodeClick(contextMenuNode.value);
  }
  closeContextMenu();
}

// 右键菜单 - 设为主表
function handleSetMainTable() {
  if (contextMenuNode.value) {
    addMainTable(contextMenuNode.value);
  }
  closeContextMenu();
}

// 右键菜单 - 添加为从表
function handleAddSubTable() {
  if (contextMenuNode.value) {
    addSubTable(contextMenuNode.value);
  }
  closeContextMenu();
}

// 右键菜单 - 创建数据库
function handleCreateDatabase() {
  if (contextMenuNode.value) {
    const { meta } = contextMenuNode.value;
    const dbType = meta?.dbType?.toLowerCase();

    ElMessageBox.prompt(
      $t('form-manager.dataSource.inputDatabaseName'),
      $t('form-manager.dataSource.addDatabase'),
      {
        confirmButtonText: $t('common.confirm'),
        cancelButtonText: $t('common.cancel'),
        inputPattern: /^[a-z_]\w*$/i,
        inputErrorMessage: $t('form-manager.dataSource.databaseNameRule'),
      },
    )
      .then(async ({ value: dbName }) => {
        try {
          let sql = '';
          const engineDbType = normalizeEngineDbType(dbType);
          switch (engineDbType) {
            case 'mysql': {
              sql = `CREATE DATABASE \`${dbName}\` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;`;

              break;
            }
            case 'postgresql': {
              sql = `CREATE DATABASE "${dbName}";`;

              break;
            }
            case 'sqlserver': {
              sql = `CREATE DATABASE [${dbName}];`;

              break;
            }
            // No default
          }

          const result = await executeDDLApi(meta?.dbName || '', {
            sql,
            database: undefined,
            schema_name: undefined,
          });

          if (result.success) {
            ElMessage.success(
              $t('form-manager.dataSource.databaseCreateSuccess', {
                name: dbName,
              }),
            );
            await handleRefreshNode();
          } else {
            ElMessage.error(
              result.message ||
                $t('form-manager.dataSource.databaseCreateFailed'),
            );
          }
        } catch (error: any) {
          console.error('创建数据库失败:', error);
          ElMessage.error(
            error.message || $t('form-manager.dataSource.databaseCreateFailed'),
          );
        }
      })
      .catch(() => {});
  }
  closeContextMenu();
}

// 右键菜单 - 编辑数据库（重命名）
function handleEditDatabase() {
  if (contextMenuNode.value) {
    const { label } = contextMenuNode.value;

    ElMessageBox.prompt(
      $t('form-manager.dataSource.inputNewDatabaseName'),
      $t('form-manager.dataSource.editDatabase'),
      {
        confirmButtonText: $t('common.confirm'),
        cancelButtonText: $t('common.cancel'),
        inputValue: label,
        inputPattern: /^[a-z_]\w*$/i,
        inputErrorMessage: $t('form-manager.dataSource.databaseNameRule'),
      },
    )
      .then(async ({ value: newName }) => {
        if (newName === label) {
          ElMessage.info($t('form-manager.dataSource.nameNotChanged'));
          return;
        }
        // 注意：大多数数据库不支持直接重命名数据库，这里只是提示
        ElMessage.warning($t('form-manager.dataSource.renameNotSupported'));
      })
      .catch(() => {});
  }
  closeContextMenu();
}

// 右键菜单 - 创建Schema
function handleCreateSchema() {
  if (contextMenuNode.value) {
    const { meta } = contextMenuNode.value;
    const dbType = meta?.dbType?.toLowerCase();

    ElMessageBox.prompt(
      $t('form-manager.dataSource.inputSchemaName'),
      $t('form-manager.dataSource.createSchema'),
      {
        confirmButtonText: $t('common.confirm'),
        cancelButtonText: $t('common.cancel'),
        inputPattern: /^[a-z_]\w*$/i,
        inputErrorMessage: $t('form-manager.dataSource.schemaNameRule'),
      },
    )
      .then(async ({ value: schemaName }) => {
        try {
          const dbName = meta?.dbName || '';
          const database = meta?.database;

          if (dbType === 'dameng') {
            const result = await createSchemaApi(dbName, {
              name: schemaName,
              database,
            });
            if (result.success) {
              ElMessage.success(
                $t('form-manager.dataSource.schemaCreateSuccess', {
                  name: schemaName,
                }),
              );
              await handleRefreshNode();
            } else {
              ElMessage.error(
                result.message ||
                  $t('form-manager.dataSource.schemaCreateFailed'),
              );
            }
            return;
          }

          let sql = '';
          const engineDbType = normalizeEngineDbType(dbType);
          if (engineDbType === 'postgresql') {
            sql = `CREATE SCHEMA "${schemaName}";`;
          } else if (engineDbType === 'sqlserver') {
            sql = `CREATE SCHEMA [${schemaName}];`;
          }

          const result = await executeDDLApi(dbName, {
            sql,
            database,
            schema_name: undefined,
          });

          if (result.success) {
            ElMessage.success(
              $t('form-manager.dataSource.schemaCreateSuccess', {
                name: schemaName,
              }),
            );
            await handleRefreshNode();
          } else {
            ElMessage.error(
              result.message ||
                $t('form-manager.dataSource.schemaCreateFailed'),
            );
          }
        } catch (error: any) {
          console.error('创建Schema失败:', error);
          ElMessage.error(
            error.message || $t('form-manager.dataSource.schemaCreateFailed'),
          );
        }
      })
      .catch(() => {});
  }
  closeContextMenu();
}

// 右键菜单 - 编辑Schema（重命名）
function handleEditSchema() {
  if (contextMenuNode.value) {
    const { meta, label } = contextMenuNode.value;
    const dbType = meta?.dbType?.toLowerCase();

    ElMessageBox.prompt(
      $t('form-manager.dataSource.inputNewSchemaName'),
      $t('form-manager.dataSource.editSchema'),
      {
        confirmButtonText: $t('common.confirm'),
        cancelButtonText: $t('common.cancel'),
        inputValue: label,
        inputPattern: /^[a-z_]\w*$/i,
        inputErrorMessage: $t('form-manager.dataSource.schemaNameRule'),
      },
    )
      .then(async ({ value: newName }) => {
        if (newName === label) {
          ElMessage.info($t('form-manager.dataSource.nameNotChanged'));
          return;
        }
        try {
          let sql = '';
          const engineDbType = normalizeEngineDbType(dbType);
          if (engineDbType === 'postgresql') {
            sql = `ALTER SCHEMA "${label}" RENAME TO "${newName}";`;
          } else if (engineDbType === 'sqlserver') {
            // SQL Server 不支持直接重命名 Schema
            ElMessage.warning(
              $t('form-manager.dataSource.sqlServerRenameSchemaNotSupported'),
            );
            return;
          }

          const result = await executeDDLApi(meta?.dbName || '', {
            sql,
            database: meta?.database,
            schema_name: undefined,
          });

          if (result.success) {
            ElMessage.success(
              $t('form-manager.dataSource.schemaRenameSuccess', {
                name: newName,
              }),
            );
            await handleRefreshNode();
          } else {
            ElMessage.error(
              result.message ||
                $t('form-manager.dataSource.schemaRenameFailed'),
            );
          }
        } catch (error: any) {
          console.error('重命名Schema失败:', error);
          ElMessage.error(
            error.message || $t('form-manager.dataSource.schemaRenameFailed'),
          );
        }
      })
      .catch(() => {});
  }
  closeContextMenu();
}

// 右键菜单 - 创建表
function handleCreateTable() {
  if (!contextMenuNode.value) {
    closeContextMenu();
    return;
  }

  const { meta, type } = contextMenuNode.value;

  // PostgreSQL / SQL Server / Oracle / 达梦 必须在 Schema 节点下建表
  if (type === 'database' && hasSchemaLayer(meta?.dbType)) {
    ElMessage.warning($t('form-manager.ai.selectSchema'));
    closeContextMenu();
    return;
  }

  createTableData.value = {
    dbName: meta?.dbName || '',
    database: meta?.database || '',
    schema: meta?.schema || '',
    dbType: meta?.dbType || '',
  };
  createTableRefreshNodeId.value = contextMenuNode.value.id;
  createTableModalVisible.value = true;
  closeContextMenu();
}

// 创建表成功回调
async function handleCreateTableSuccess(tableName?: string) {
  const nodeId = createTableRefreshNodeId.value;
  if (!nodeId) {
    return;
  }

  await reloadLazyTreeNode(nodeId);

  if (!tableName || !treeRef.value) {
    return;
  }

  await nextTick();
  await new Promise((resolve) => setTimeout(resolve, 150));

  const parentNode = treeRef.value.getNode(nodeId);
  const tableNode = parentNode?.childNodes?.find(
    (child: any) => child.data?.label === tableName,
  );

  if (tableNode?.data) {
    treeRef.value.setCurrentKey(tableNode.data.id);
    await handleNodeClick(tableNode.data);
  }
}

// 右键菜单 - 设计表
function openTableEditor(
  config: {
    dbName: string;
    database?: string;
    schema?: string;
    tableName: string;
    dbType?: string;
  },
  sourceNode?: TreeNode,
) {
  tableEditorData.value = {
    dbName: config.dbName,
    database: config.database || '',
    schema: config.schema || '',
    tableName: config.tableName,
    dbType: config.dbType || 'postgresql',
  };

  if (sourceNode && treeRef.value) {
    const treeNode = treeRef.value.getNode(sourceNode.id);
    tableEditorRefreshNodeId.value =
      treeNode?.parent?.data?.id || sourceNode.id;
  } else {
    tableEditorRefreshNodeId.value = '';
  }

  tableEditorModalVisible.value = true;
}

function handleEditTable() {
  if (contextMenuNode.value) {
    const { meta } = contextMenuNode.value;
    openTableEditor(
      {
        dbName: meta?.dbName || '',
        database: meta?.database,
        schema: meta?.schema,
        tableName: meta?.table || '',
        dbType: meta?.dbType,
      },
      contextMenuNode.value,
    );
  }
  closeContextMenu();
}

async function handleDeleteTable() {
  const node = contextMenuNode.value;
  closeContextMenu();

  if (!node || node.type !== 'table' || !node.meta?.dbName || !node.meta?.table) {
    return;
  }

  const { meta, label, id } = node;

  try {
    await ElMessageBox.confirm(
      $t('form-manager.dataSource.confirmDeleteTable', { tableName: label }),
      $t('form-manager.dataSource.deleteTableConfirmTitle'),
      {
        confirmButtonText: $t('common.confirm'),
        cancelButtonText: $t('common.cancel'),
        type: 'warning',
        confirmButtonClass: 'el-button--danger',
      },
    );

    const dropSql = buildDropTableSql(
      meta.schema,
      meta.table!,
      meta.dbType || 'postgresql',
    );

    const result = await executeDDLApi(meta.dbName, {
      sql: dropSql,
      database: meta.database,
      schema_name: meta.schema,
    });

    if (result.success) {
      ElMessage.success($t('form-manager.dataSource.deleteTableSuccess'));

      const addedTable = tables.value.find((t) => t.tableName === meta.table);
      if (addedTable) {
        removeTable(addedTable.id);
      }

      if (selectedTableNode.value?.id === id) {
        selectedTableNode.value = null;
        previewFields.value = [];
      }

      const treeNode = treeRef.value?.getNode(id);
      treeNode?.remove();
    } else {
      ElMessage.error(
        result.message || $t('form-manager.dataSource.deleteTableFailed'),
      );
    }
  } catch (error: any) {
    if (error === 'cancel') {
      return;
    }
    console.error('删除表失败:', error);
    ElMessage.error(
      error.message || $t('form-manager.dataSource.deleteTableFailed'),
    );
  }
}

function handleDesignMainTable() {
  if (!mainTable.value?.meta?.dbName) return;
  openTableEditor({
    dbName: mainTable.value.meta.dbName,
    database: mainTable.value.meta.database,
    schema: mainTable.value.meta.schema,
    tableName: mainTable.value.tableName,
    dbType: mainTable.value.meta.dbType,
  });
}

function handleDesignSubTable(subTable: TableConfig) {
  if (!subTable.meta?.dbName) return;
  openTableEditor({
    dbName: subTable.meta.dbName,
    database: subTable.meta.database,
    schema: subTable.meta.schema,
    tableName: subTable.tableName,
    dbType: subTable.meta.dbType,
  });
}

// 刷新已选择表的字段信息
async function refreshSelectedTableFields(tableName: string, meta: any) {
  try {
    const columns = await getTableColumnsApi(
      meta.dbName!,
      tableName,
      meta.database,
      meta.schema,
    );
    const fields = columns.map((col: ColumnInfo) => ({
      name: col.column_name,
      type: normalizeDbType(col.data_type),
      comment: col.description || '',
      nullable: col.is_nullable,
      isPrimaryKey: col.is_primary_key,
      uniqueCheck: col.is_unique,
      maxLength: col.character_maximum_length,
      precision: col.numeric_precision,
      scale: col.numeric_scale,
    }));
    return fields;
  } catch (error) {
    console.error('Failed to refresh table fields:', error);
    return null;
  }
}

// 表设计器保存成功回调
async function handleTableEditorSuccess() {
  if (tableEditorRefreshNodeId.value) {
    await reloadLazyTreeNode(tableEditorRefreshNodeId.value);
  }

  // 自动刷新已选择的表的字段信息
  const { dbName, database, schema, tableName } = tableEditorData.value;
  if (dbName && tableName) {
    for (const table of tables.value) {
      if (
        table.tableName === tableName &&
        table.meta?.dbName === dbName &&
        table.meta?.database === database &&
        table.meta?.schema === schema
      ) {
        const newFields = await refreshSelectedTableFields(tableName, {
          dbName,
          database,
          schema,
        });
        if (newFields) {
          table.fields = newFields;
          ElMessage.success(
            $t('form-manager.dataSource.tableFieldsRefreshed', {
              name: tableName,
            }),
          );
        }
        break;
      }
    }
  }
}

// 获取右键菜单项
function getContextMenuItems(): ContextMenuItem[] {
  if (!contextMenuNode.value) return [];

  const { type, meta } = contextMenuNode.value;
  const tableName = meta?.table;
  const dbType = meta?.dbType?.toLowerCase();
  const supportsSchema = hasSchemaLayer(dbType);

  // 数据库连接节点菜单
  if (type === 'connection') {
    return [
      {
        label: $t('form-manager.dataSource.refresh'),
        icon: RefreshCw,
        action: handleRefreshNode,
      },
    ];
  }

  // 数据库节点菜单
  if (type === 'database') {
    const items: ContextMenuItem[] = [];

    // 如果支持Schema，添加创建Schema选项（建表需在 Schema 节点右键）
    if (supportsSchema) {
      items.push({
        label: $t('form-manager.dataSource.addSchema'),
        icon: FilePlus,
        action: handleCreateSchema,
      });
    } else {
      items.push({
        label: $t('form-manager.dataSource.addTable'),
        icon: FilePlus,
        action: handleCreateTable,
      });
    }
    items.push({
      label: $t('form-manager.dataSource.refreshDatabase'),
      icon: RefreshCw,
      action: handleRefreshNode,
      divided: true,
    });

    return items;
  }

  // Schema节点菜单
  if (type === 'schema') {
    return [
      {
        label: $t('form-manager.dataSource.addTable'),
        icon: FilePlus,
        action: handleCreateTable,
      },
      {
        label: $t('form-manager.dataSource.editSchema'),
        icon: Edit,
        action: handleEditSchema,
        divided: true,
      },
      {
        label: $t('form-manager.dataSource.refreshSchema'),
        icon: RefreshCw,
        action: handleRefreshNode,
      },
      {
        label: $t('form-manager.dataSource.copySchemaName'),
        icon: Copy,
        action: handleCopyName,
      },
    ];
  }

  // 表节点菜单
  if (type === 'table') {
    const isView = meta?.isView === true;
    const items: ContextMenuItem[] = [
      {
        label: $t('form-manager.dataSource.viewFields'),
        icon: Eye,
        action: handleViewFields,
      },
    ];

    // 视图的结构由数据库定义，不提供设计/删除入口
    if (!isView) {
      items.push({
        label: $t('form-manager.dataSource.designTable'),
        icon: Edit,
        action: handleEditTable,
        divided: true,
      });
    }

    // 如果没有主表，显示"设为主表"
    if (!mainTable.value) {
      items.push({
        label: $t('form-manager.dataSource.setMainTable'),
        icon: Plus,
        action: handleSetMainTable,
      });
    } else if (!isTableAdded(tableName || '')) {
      // 如果有主表但该表未添加，显示"添加为从表"
      items.push({
        label: $t('form-manager.dataSource.addSubTable'),
        icon: Plus,
        action: handleAddSubTable,
      });
    }

    items.push(
      {
        label: $t('form-manager.dataSource.copyTableName'),
        icon: Copy,
        action: handleCopyName,
        divided: true,
      },
      {
        label: $t('form-manager.dataSource.refresh'),
        icon: RefreshCw,
        action: handleRefreshNode,
      },
    );

    if (!isView) {
      items.push({
        label: $t('form-manager.dataSource.deleteTable'),
        icon: Trash2,
        action: handleDeleteTable,
        danger: true,
        divided: true,
      });
    }

    return items;
  }

  return [];
}

const connectionList = ref<DatabaseConfig[]>([]);

const workflowDbName = computed({
  get: () => mainTable.value?.meta?.dbName || 'default',
  set: (code: string) => {
    syncWorkflowConnection(code);
  },
});

function syncWorkflowConnection(code: string) {
  const conn = connectionList.value.find((c) => c.db_name === code);
  const dbType = normalizeEngineDbType(conn?.db_type || 'postgresql');
  if (mainTable.value) {
    if (!mainTable.value.meta) {
      mainTable.value.meta = { dbName: code, dbType };
    } else {
      mainTable.value.meta.dbName = code;
      mainTable.value.meta.dbType = dbType;
    }
  }
  for (const sub of tables.value.filter((t) => t.type === 'sub')) {
    if (!sub.meta) {
      sub.meta = { dbName: code, dbType };
    } else {
      sub.meta.dbName = code;
      sub.meta.dbType = dbType;
    }
  }
}

onMounted(async () => {
  if (!props.workflowMode) {
    loadDatabaseConfigs();
    return;
  }
  try {
    connectionList.value = await getDatabaseConfigsApi();
    if (mainTable.value?.meta?.dbName) {
      syncWorkflowConnection(mainTable.value.meta.dbName);
    }
  } catch (error) {
    console.error('Failed to load database configs:', error);
  }
});

async function loadFieldsFromDatabase(config: TableConfig): Promise<TableField[]> {
  try {
    const columns = await getTableColumnsApi(
      config.meta!.dbName!,
      config.tableName,
      config.meta!.database,
      config.meta!.schema,
    );
    return columns.map((col: ColumnInfo) => ({
      name: col.column_name,
      type: normalizeDbType(col.data_type),
      comment: col.description || '',
      nullable: col.is_nullable,
      isPrimaryKey: col.is_primary_key,
      uniqueCheck: col.is_unique,
      maxLength: col.character_maximum_length,
      precision: col.numeric_precision,
      scale: col.numeric_scale,
    }));
  } catch (error) {
    console.error('Failed to load columns:', error);
    return config.fields.map((field) => ({ ...field }));
  }
}

async function addTableConfigFromAI(
  config: TableConfig,
  asType: 'main' | 'sub',
) {
  const fields = await loadFieldsFromDatabase(config);

  if (asType === 'main') {
    const existingMainIndex = tables.value.findIndex((t) => t.type === 'main');
    if (existingMainIndex !== -1) {
      tables.value.splice(existingMainIndex, 1);
    }

    tables.value.unshift({
      ...config,
      id: generateId(),
      type: 'main',
      fields,
    });
    ElMessage.success(
      $t('form-manager.dataSource.setMainSuccess', { name: config.tableName }),
    );
    return;
  }

  if (tables.value.find((t) => t.tableName === config.tableName)) {
    ElMessage.warning($t('form-manager.dataSource.tableAlreadyAdded'));
    return;
  }

  const currentMain = mainTable.value;
  tables.value.push({
    ...config,
    id: generateId(),
    type: 'sub',
    fields,
    foreignKey: config.foreignKey || `${currentMain?.tableName || ''}_id`,
    relatedField: config.relatedField || getMainPkFieldName(),
    relationType: config.relationType || 'one-to-many',
    pkStrategy: config.pkStrategy || defaultPkStrategy(fields),
  });
  ElMessage.success(
    $t('form-manager.dataSource.addSubSuccess', { name: config.tableName }),
  );
}

function mapAITableToTableConfig(table: AIFormTableConfig): TableConfig {
  const fields = table.fields.map((f) => ({
    name: f.name,
    type: f.type,
    comment: f.comment,
    nullable: f.nullable,
    isPrimaryKey: f.isPrimaryKey,
    maxLength: f.maxLength,
    precision: f.precision,
    scale: f.scale,
    uniqueCheck: f.uniqueCheck,
  }));
  return {
    id: table.id,
    type: table.type,
    tableName: table.tableName,
    alias: table.alias,
    foreignKey: table.foreignKey,
    relatedField: table.relatedField || getMainPkFieldName(),
    relationType: table.relationType || 'one-to-many',
    fields,
    pkStrategy: defaultPkStrategy(fields),
    meta: table.meta,
  };
}

async function handleAITablesCreated(aiTables: AIFormTableConfig[]) {
  if (!props.workflowMode) {
    await refreshTree();
  }

  const configs = aiTables.map(mapAITableToTableConfig);
  const pendingConfigs = configs.filter(
    (config) => !tables.value.some((t) => t.tableName === config.tableName),
  );

  if (!pendingConfigs.length) {
    return;
  }

  if (!mainTable.value) {
    const mainConfig =
      pendingConfigs.find((config) => config.type === 'main') || pendingConfigs[0];
    if (!mainConfig) {
      return;
    }

    try {
      await ElMessageBox.confirm(
        $t('form-manager.ai.addAsMainTableConfirm', {
          name: mainConfig.alias || mainConfig.tableName,
        }),
        $t('common.tips'),
        { type: 'info' },
      );
      await addTableConfigFromAI(mainConfig, 'main');
    } catch {
      return;
    }
  }

  const remainingConfigs = pendingConfigs.filter(
    (config) => !tables.value.some((t) => t.tableName === config.tableName),
  );

  if (!mainTable.value || !remainingConfigs.length) {
    return;
  }

  for (const config of remainingConfigs) {
    try {
      await ElMessageBox.confirm(
        $t('form-manager.ai.addAsSubTableConfirm', {
          name: config.alias || config.tableName,
        }),
        $t('common.tips'),
        { type: 'info' },
      );
      await addTableConfigFromAI(config, 'sub');
    } catch {
      // 用户跳过当前表
    }
  }
}
</script>

<template>
  <div class="data-source-config h-full w-full min-w-0">
    <ElSplitter class="data-source-splitter h-full">
      <!-- 左侧：数据库树形结构（工作流模式下隐藏） -->
      <ElSplitterPanel
        v-if="!workflowMode"
        :size="280"
        :min="220"
        :max="520"
        class="min-h-0"
      >
        <div
          class="bg-card mr-1.5 flex h-full min-h-0 flex-col rounded-lg"
        >
      <div
        class="border-border flex items-center justify-between border-b px-4 py-3"
      >
        <div class="flex items-center gap-2">
          <ElIcon><Database /></ElIcon>
          <span class="font-medium">{{
            $t('form-manager.dataSource.database')
          }}</span>
        </div>
        <div class="flex items-center gap-1">
          <ElTooltip :content="$t('form-manager.ai.openPanel')">
            <ElButton link @click="aiPanelVisible = true">
              <span class="flex items-center gap-1">
                <span class="text-xs font-medium">AI</span>
                <Sparkles class="size-4" />
              </span>
            </ElButton>
          </ElTooltip>
          <ElTooltip :content="$t('form-manager.dataSource.refresh')">
            <ElButton :icon="RefreshCw" link @click="refreshTree" />
          </ElTooltip>
        </div>
      </div>

      <!-- 树形结构 -->
      <ElScrollbar class="flex-1">
        <div v-if="loading" class="flex h-32 items-center justify-center">
          <span class="text-muted-foreground text-sm">{{
            $t('form-manager.dataSource.loading')
          }}</span>
        </div>
        <ElTree
          v-else
          ref="treeRef"
          :data="treeData"
          :props="treeProps"
          :load="loadNode"
          :default-expanded-keys="defaultExpandedKeys"
          node-key="id"
          lazy
          highlight-current
          class="p-2"
          @node-click="handleNodeClick"
          @node-contextmenu="handleContextMenu"
        >
          <template #default="{ data }">
            <div class="group flex w-full items-center justify-between pr-2">
              <div class="flex items-center gap-2">
                <DatabaseTreeNodeIcon
                  :type="data.type"
                  :db-type="data.meta?.dbType"
                  :size="16"
                  class="h-4 w-4"
                />
                <DatabaseTreeNodeLabel
                  :label="data.label"
                  :type="data.type"
                  :is-system="data.meta?.isSystem"
                  :db-name="data.meta?.dbName"
                />
                <ElTag
                  v-if="data.meta?.isView"
                  size="small"
                  type="warning"
                  effect="plain"
                >
                  {{ $t('form-manager.dataSource.viewTag') }}
                </ElTag>
              </div>
              <!-- 表节点显示操作按钮 -->
              <div
                v-if="data.type === 'table'"
                class="flex items-center gap-1 opacity-0 transition-opacity group-hover:opacity-100"
              >
                <ElTooltip
                  v-if="!mainTable"
                  :content="$t('form-manager.dataSource.setMainTable')"
                >
                  <ElButton
                    link
                    size="small"
                    type="primary"
                    @click.stop="addMainTable(data)"
                  >
                    {{ $t('form-manager.dataSource.mainTable') }}
                  </ElButton>
                </ElTooltip>
                <ElTooltip
                  v-else-if="!data.meta?.isView && !isTableAdded(data.meta?.table)"
                  :content="$t('form-manager.dataSource.addSubTable')"
                >
                  <ElButton link size="small" @click.stop="addSubTable(data)">
                    <Plus class="h-4 w-4" />
                  </ElButton>
                </ElTooltip>
                <ElTag
                  v-if="isTableAdded(data.meta?.table)"
                  size="small"
                  type="success"
                >
                  {{ $t('form-manager.dataSource.added') }}
                </ElTag>
              </div>
            </div>
          </template>
        </ElTree>
      </ElScrollbar>

      <!-- 字段预览 -->
      <div v-if="selectedTableNode" class="border-border border-t">
        <div class="bg-muted/50 flex items-center justify-between px-4 py-2">
          <span class="text-muted-foreground text-xs font-medium">
            {{ selectedTableNode.label }}
            {{ $t('form-manager.dataSource.fieldPreview') }}
          </span>
        </div>
        <ElScrollbar height="180px">
          <div
            v-if="previewLoading"
            class="flex h-20 items-center justify-center"
          >
            <span class="text-muted-foreground text-xs">{{
              $t('form-manager.dataSource.loading')
            }}</span>
          </div>
          <div v-else class="p-2">
            <div
              v-for="field in previewFields"
              :key="field.name"
              class="border-border/50 flex items-center justify-between border-b px-2 py-1.5 text-xs last:border-b-0"
            >
              <div class="flex items-center gap-2">
                <span
                  class="font-mono font-medium"
                  :class="{ 'text-primary': field.isPrimaryKey }"
                >
                  {{ field.name }}
                </span>
                <ElTag v-if="field.isPrimaryKey" size="small" type="warning">
                  PK
                </ElTag>
              </div>
              <span class="text-muted-foreground">{{ field.type }}</span>
            </div>
            <div
              v-if="previewFields.length === 0"
              class="text-muted-foreground py-4 text-center text-xs"
            >
              {{ $t('form-manager.dataSource.noFields') }}
            </div>
          </div>
        </ElScrollbar>
      </div>
        </div>
      </ElSplitterPanel>

      <!-- 右侧：已配置的表 -->
      <ElSplitterPanel :min="360" class="min-h-0 min-w-0">
        <div
          class="bg-card flex h-full min-h-0 min-w-0 flex-col rounded-lg"
          :class="{ 'ml-1.5': !workflowMode }"
        >
      <div class="border-border flex items-center gap-2 border-b px-4 py-3">
        <ElIcon><Link2 /></ElIcon>
        <span class="font-medium">{{
          $t('form-manager.dataSource.relationConfig')
        }}</span>
      </div>

      <ElScrollbar class="flex-1">
        <div class="p-4">
          <div v-if="workflowMode" class="mb-4">
            <label class="text-muted-foreground mb-1.5 block text-xs">{{
              $t('form-manager.dataSource.currentConnection')
            }}</label>
            <ElSelect v-model="workflowDbName" size="small" class="w-full">
              <ElOption
                v-for="conn in connectionList"
                :key="conn.db_name"
                :label="conn.display_name || conn.name"
                :value="conn.db_name"
              />
            </ElSelect>
          </div>
          <!-- 提示信息 -->
          <ElAlert
            v-if="!mainTable"
            :title="$t('form-manager.dataSource.selectMainTip')"
            :description="$t('form-manager.dataSource.selectMainDesc')"
            type="info"
            :closable="false"
            show-icon
            class="mb-4"
          />

          <!-- 主表配置 -->
          <div v-if="mainTable" class="mb-6">
            <div class="mb-3 flex items-center gap-2">
              <ElTag type="primary" effect="dark" size="small">
                {{ $t('form-manager.dataSource.mainTable') }}
              </ElTag>
              <span class="text-sm font-medium">{{ mainTable.tableName }}</span>
              <ElTag
                v-if="mainTable.objectType === 'view'"
                type="warning"
                size="small"
              >
                {{ $t('form-manager.dataSource.viewReadonlyTag') }}
              </ElTag>
              <span
                v-if="mainTable.meta?.dbName || mainTable.meta?.database"
                class="text-muted-foreground text-xs"
              >
                ({{ mainTable.meta.dbName || mainTable.meta.database
                }}{{
                  mainTable.meta.schema ? `.${mainTable.meta.schema}` : ''
                }})
              </span>
              <ElButton
                v-if="
                  !workflowMode &&
                  mainTable.meta?.dbName &&
                  mainTable.objectType !== 'view'
                "
                type="primary"
                link
                size="small"
                class="ml-auto"
                :icon="Edit"
                @click="handleDesignMainTable"
              >
                {{ $t('form-manager.dataSource.designTable') }}
              </ElButton>
            </div>

            <ElAlert
              v-if="mainTable.objectType === 'view'"
              type="warning"
              :closable="false"
              show-icon
              class="mb-3"
              :title="$t('form-manager.dataSource.viewReadonlyHint')"
            />

            <div class="border-primary/30 bg-primary/5 rounded-lg border p-4">
              <div class="mb-4 grid grid-cols-3 gap-4">
                <!-- Schema名（工作流模式） -->
                <div v-if="workflowMode">
                  <label class="text-muted-foreground mb-1.5 block text-xs">{{
                    $t('form-manager.dataSource.schemaName')
                  }}</label>
                  <ElInput
                    v-model="mainTable.meta!.schema"
                    size="small"
                    :placeholder="
                      $t('form-manager.dataSource.schemaNamePlaceholder')
                    "
                  />
                </div>
                <div>
                  <label class="text-muted-foreground mb-1.5 block text-xs">{{
                    $t('form-manager.dataSource.tableName')
                  }}</label>
                  <ElInput
                    v-model="mainTable.tableName"
                    size="small"
                    :disabled="!workflowMode"
                    :placeholder="
                      workflowMode
                        ? $t('form-manager.dataSource.tableNamePlaceholder')
                        : ''
                    "
                  />
                </div>
                <div>
                  <label class="text-muted-foreground mb-1.5 block text-xs">{{
                    $t('form-manager.dataSource.alias')
                  }}</label>
                  <ElInput
                    v-model="mainTable.alias"
                    size="small"
                    :placeholder="
                      $t('form-manager.dataSource.aliasPlaceholder')
                    "
                  />
                </div>
                <div>
                  <label class="text-muted-foreground mb-1.5 block text-xs">{{
                    $t('form-manager.dataSource.pkStrategy')
                  }}</label>
                  <ElSelect
                    :model-value="
                      mainTable.pkStrategy ||
                      defaultPkStrategy(mainTable.fields)
                    "
                    size="small"
                    class="w-full"
                    @update:model-value="
                      (v: PkStrategy) => {
                        mainTable.pkStrategy = v;
                      }
                    "
                  >
                    <ElOption
                      v-for="opt in PK_STRATEGY_OPTIONS"
                      :key="opt.value"
                      :label="$t(opt.labelKey)"
                      :value="opt.value"
                    />
                  </ElSelect>
                </div>
              </div>
              <p
                v-if="resolvePkFieldName(mainTable.fields) !== 'id'"
                class="text-muted-foreground mb-3 text-xs"
              >
                {{ $t('form-manager.dataSource.pkExternalTip') }}
              </p>

              <!-- 主表字段列表 -->
              <div>
                <div class="mb-2 flex items-center justify-between">
                  <span class="text-muted-foreground text-xs font-medium">
                    {{
                      $t('form-manager.dataSource.fieldList', {
                        count: filteredMainTableFields.length,
                      })
                    }}
                  </span>
                  <ElButton
                    v-if="workflowMode"
                    type="primary"
                    link
                    size="small"
                    :icon="Plus"
                    @click="addField(mainTable)"
                  >
                    {{ $t('form-manager.dataSource.addField') }}
                  </ElButton>
                </div>
                <div
                  class="border-border bg-background max-h-[300px] overflow-auto rounded border"
                >
                  <table class="w-full text-xs">
                    <thead class="bg-muted/50 sticky top-0">
                      <tr>
                        <th class="px-2 py-2 text-left font-medium">
                          {{ $t('form-manager.dataSource.fieldName') }}
                        </th>
                        <th class="px-2 py-2 text-left font-medium">
                          {{ $t('form-manager.dataSource.fieldType') }}
                        </th>
                        <th
                          v-if="workflowMode"
                          class="w-16 px-2 py-2 text-left font-medium"
                        >
                          {{ $t('form-manager.dataSource.fieldLength') }}
                        </th>
                        <th
                          v-if="workflowMode"
                          class="w-16 px-2 py-2 text-left font-medium"
                        >
                          {{ $t('form-manager.dataSource.fieldScale') }}
                        </th>
                        <th class="px-2 py-2 text-left font-medium">
                          {{ $t('form-manager.dataSource.fieldComment') }}
                        </th>
                        <th class="w-14 px-2 py-2 text-center font-medium">
                          {{ $t('form-manager.dataSource.nullable') }}
                        </th>
                        <th class="w-14 px-2 py-2 text-center font-medium">
                          {{ $t('form-manager.dataSource.isPrimaryKey') }}
                        </th>
                        <th class="w-14 px-2 py-2 text-center font-medium">
                          {{ $t('form-manager.dataSource.uniqueCheck') }}
                        </th>
                        <th
                          v-if="workflowMode"
                          class="w-14 px-2 py-2 text-center font-medium"
                        >
                          {{ $t('common.operation') }}
                        </th>
                      </tr>
                    </thead>
                    <tbody>
                      <tr
                        v-for="(field, index) in filteredMainTableFields"
                        :key="index"
                        class="border-border/50 border-t"
                      >
                        <!-- 字段名 -->
                        <td class="px-2 py-1">
                          <ElInput
                            v-if="workflowMode"
                            v-model="field.name"
                            size="small"
                            class="font-mono"
                            :placeholder="
                              $t('form-manager.dataSource.fieldNamePlaceholder')
                            "
                          />
                          <span v-else class="font-mono">{{ field.name }}</span>
                        </td>
                        <!-- 字段类型 -->
                        <td class="px-2 py-1">
                          <ElSelect
                            v-if="workflowMode"
                            v-model="field.type"
                            size="small"
                            class="w-full"
                            filterable
                            allow-create
                          >
                            <ElOption
                              v-for="t in fieldTypes"
                              :key="t.value"
                              :label="`${t.label} - ${t.desc}`"
                              :value="t.value"
                            />
                          </ElSelect>
                          <span v-else class="text-muted-foreground">{{
                            field.type
                          }}</span>
                        </td>
                        <!-- 长度（工作流模式，根据类型显示） -->
                        <td v-if="workflowMode" class="px-2 py-1">
                          <ElInputNumber
                            v-if="typeHasLength(field.type)"
                            v-model="field.maxLength"
                            size="small"
                            :min="0"
                            :max="65535"
                            controls-position="right"
                            class="w-full"
                          />
                          <span v-else class="text-muted-foreground">-</span>
                        </td>
                        <!-- 小数位（工作流模式，根据类型显示） -->
                        <td v-if="workflowMode" class="px-2 py-1">
                          <ElInputNumber
                            v-if="typeHasPrecision(field.type)"
                            v-model="field.scale"
                            size="small"
                            :min="0"
                            :max="30"
                            controls-position="right"
                            class="w-full"
                          />
                          <span v-else class="text-muted-foreground">-</span>
                        </td>
                        <!-- 注释 -->
                        <td class="px-2 py-1">
                          <ElInput
                            v-if="workflowMode"
                            v-model="field.comment"
                            size="small"
                            :placeholder="
                              $t(
                                'form-manager.dataSource.fieldCommentPlaceholder',
                              )
                            "
                          />
                          <span v-else>{{ field.comment }}</span>
                        </td>
                        <!-- 是否可空 -->
                        <td class="px-2 py-1 text-center">
                          <ElCheckbox
                            v-if="workflowMode"
                            v-model="field.nullable"
                          />
                          <ElTag
                            v-else-if="field.nullable"
                            size="small"
                            type="info"
                          >
                            NULL
                          </ElTag>
                        </td>
                        <!-- 主键 -->
                        <td class="px-2 py-1 text-center">
                          <ElCheckbox
                            :model-value="field.isPrimaryKey"
                            @change="
                              (v: boolean | string | number) =>
                                handlePrimaryKeyChange(
                                  mainTable,
                                  field,
                                  Boolean(v),
                                )
                            "
                          />
                        </td>
                        <!-- 唯一性检查 -->
                        <td class="px-2 py-1 text-center">
                          <ElTag
                            v-if="field.uniqueCheck"
                            size="small"
                            type="success"
                          >
                            UQ
                          </ElTag>
                        </td>
                        <!-- 操作（工作流模式） -->
                        <td v-if="workflowMode" class="px-2 py-1 text-center">
                          <ElButton
                            type="danger"
                            link
                            size="small"
                            :icon="Trash2"
                            @click="removeField(mainTable, index)"
                          />
                        </td>
                      </tr>
                    </tbody>
                  </table>
                </div>
              </div>

              <div class="mt-3 flex justify-end">
                <ElPopconfirm
                  :title="$t('form-manager.dataSource.removeMainConfirm')"
                  @confirm="removeTable(mainTable.id)"
                >
                  <template #reference>
                    <ElButton type="danger" link size="small" :icon="Trash2">
                      {{ $t('form-manager.dataSource.removeMain') }}
                    </ElButton>
                  </template>
                </ElPopconfirm>
              </div>
            </div>
          </div>

          <!-- 从表配置 -->
          <div v-if="mainTable && subTables.length > 0">
            <div class="mb-3 flex items-center gap-2">
              <ElTag type="success" effect="dark" size="small">
                {{ $t('form-manager.dataSource.subTable') }}
              </ElTag>
              <span class="text-muted-foreground text-sm">{{
                $t('form-manager.dataSource.subTableCount', {
                  count: subTables.length,
                })
              }}</span>
            </div>

            <div class="space-y-4">
              <div
                v-for="subTable in subTables"
                :key="subTable.id"
                class="border-border bg-background rounded-lg border p-4"
              >
                <div class="mb-4 flex items-center justify-between">
                  <div class="flex items-center gap-2">
                    <span class="font-medium">{{ subTable.tableName }}</span>
                    <span
                      v-if="subTable.meta?.database"
                      class="text-muted-foreground text-xs"
                    >
                      ({{ subTable.meta.database
                      }}{{
                        subTable.meta.schema ? `.${subTable.meta.schema}` : ''
                      }})
                    </span>
                  </div>
                  <div class="flex items-center gap-1">
                    <ElButton
                      v-if="!workflowMode && subTable.meta?.dbName"
                      type="primary"
                      link
                      size="small"
                      :icon="Edit"
                      @click="handleDesignSubTable(subTable)"
                    />
                    <ElPopconfirm
                      :title="$t('form-manager.dataSource.removeSubConfirm')"
                      @confirm="removeTable(subTable.id)"
                    >
                      <template #reference>
                        <ElButton
                          type="danger"
                          link
                          size="small"
                          :icon="Trash2"
                        />
                      </template>
                    </ElPopconfirm>
                  </div>
                </div>

                <div class="grid grid-cols-2 gap-4">
                  <div>
                    <label class="text-muted-foreground mb-1.5 block text-xs">{{
                      $t('form-manager.dataSource.alias')
                    }}</label>
                    <ElInput
                      v-model="subTable.alias"
                      size="small"
                      :placeholder="
                        $t('form-manager.dataSource.aliasPlaceholder')
                      "
                    />
                  </div>
                  <div>
                    <label class="text-muted-foreground mb-1.5 block text-xs">{{
                      $t('form-manager.dataSource.relationType')
                    }}</label>
                    <ElSelect
                      v-model="subTable.relationType"
                      size="small"
                      class="w-full"
                    >
                      <ElOption
                        :label="$t('form-manager.dataSource.oneToMany')"
                        value="one-to-many"
                      />
                      <ElOption
                        :label="$t('form-manager.dataSource.oneToOne')"
                        value="one-to-one"
                      />
                    </ElSelect>
                  </div>
                  <div>
                    <label class="text-muted-foreground mb-1.5 block text-xs">{{
                      $t('form-manager.dataSource.foreignKeyField')
                    }}</label>
                    <ElSelect
                      v-model="subTable.foreignKey"
                      size="small"
                      class="w-full"
                      :placeholder="
                        $t('form-manager.dataSource.selectForeignKey')
                      "
                    >
                      <ElOption
                        v-for="field in getFilteredSubTableFields(subTable)"
                        :key="field.name"
                        :label="`${field.name} (${field.comment || field.type})`"
                        :value="field.name"
                      />
                    </ElSelect>
                  </div>
                  <div>
                    <label class="text-muted-foreground mb-1.5 block text-xs">{{
                      $t('form-manager.dataSource.relatedFieldMain')
                    }}</label>
                    <ElSelect
                      v-model="subTable.relatedField"
                      size="small"
                      class="w-full"
                      :placeholder="
                        $t('form-manager.dataSource.selectRelatedField')
                      "
                    >
                      <ElOption
                        v-for="fieldName in mainTableFields"
                        :key="fieldName"
                        :label="fieldName"
                        :value="fieldName"
                      />
                    </ElSelect>
                  </div>
                  <div>
                    <label class="text-muted-foreground mb-1.5 block text-xs">{{
                      $t('form-manager.dataSource.pkStrategy')
                    }}</label>
                    <ElSelect
                      :model-value="
                        subTable.pkStrategy ||
                        defaultPkStrategy(subTable.fields)
                      "
                      size="small"
                      class="w-full"
                      @update:model-value="
                        (v: PkStrategy) => {
                          subTable.pkStrategy = v;
                        }
                      "
                    >
                      <ElOption
                        v-for="opt in PK_STRATEGY_OPTIONS"
                        :key="opt.value"
                        :label="$t(opt.labelKey)"
                        :value="opt.value"
                      />
                    </ElSelect>
                  </div>
                </div>

                <!-- 从表字段列表（可折叠） -->
                <details class="mt-4">
                  <summary
                    class="text-muted-foreground hover:text-foreground cursor-pointer text-xs"
                  >
                    {{
                      $t('form-manager.dataSource.viewFieldList', {
                        count: getFilteredSubTableFields(subTable).length,
                      })
                    }}
                  </summary>
                  <div
                    class="border-border mt-2 max-h-[150px] overflow-auto rounded border"
                  >
                    <table class="w-full text-xs">
                      <thead class="bg-muted/50 sticky top-0">
                        <tr>
                          <th class="px-3 py-2 text-left font-medium">
                            {{ $t('form-manager.dataSource.fieldName') }}
                          </th>
                          <th class="px-3 py-2 text-left font-medium">
                            {{ $t('form-manager.dataSource.fieldType') }}
                          </th>
                          <th class="px-3 py-2 text-left font-medium">
                            {{ $t('form-manager.dataSource.fieldComment') }}
                          </th>
                          <th class="w-14 px-3 py-2 text-center font-medium">
                            {{ $t('form-manager.dataSource.isPrimaryKey') }}
                          </th>
                        </tr>
                      </thead>
                      <tbody>
                        <tr
                          v-for="field in getFilteredSubTableFields(subTable)"
                          :key="field.name"
                          class="border-border/50 border-t"
                        >
                          <td class="px-3 py-1.5 font-mono">{{ field.name }}</td>
                          <td class="text-muted-foreground px-3 py-1.5">
                            {{ field.type }}
                          </td>
                          <td class="px-3 py-1.5">{{ field.comment }}</td>
                          <td class="px-3 py-1.5 text-center">
                            <ElCheckbox
                              :model-value="field.isPrimaryKey"
                              @change="
                                (v: boolean | string | number) =>
                                  handlePrimaryKeyChange(
                                    subTable,
                                    field,
                                    Boolean(v),
                                  )
                              "
                            />
                          </td>
                        </tr>
                      </tbody>
                    </table>
                  </div>
                </details>
              </div>
            </div>
          </div>

          <!-- 无从表提示 -->
          <div
            v-if="mainTable && subTables.length === 0"
            class="border-border rounded-lg border border-dashed p-8 text-center"
          >
            <div class="text-muted-foreground mb-2">
              <Link2 class="mx-auto h-10 w-10 opacity-50" />
            </div>
            <p class="text-muted-foreground text-sm">
              {{ $t('form-manager.dataSource.noSubTables') }}
            </p>
            <p class="text-muted-foreground/70 text-xs">
              {{ $t('form-manager.dataSource.addSubTip') }}
            </p>
          </div>
        </div>
      </ElScrollbar>
        </div>
      </ElSplitterPanel>
    </ElSplitter>

    <!-- 右键菜单 -->
    <Teleport to="body">
      <div
        v-if="contextMenuVisible"
        class="border-border bg-card fixed z-[9999] min-w-[160px] rounded-lg border shadow-lg"
        :style="contextMenuStyle"
        @click.stop
      >
        <div class="py-1">
          <template v-for="(item, index) in getContextMenuItems()" :key="index">
            <div v-if="item.divided" class="bg-border my-1 h-px"></div>
            <div
              class="hover:bg-muted flex cursor-pointer items-center gap-2 px-3 py-2 text-sm transition-colors"
              :class="{ 'text-red-600 hover:bg-red-50': item.danger }"
              @click="item.action"
            >
              <component :is="item.icon" class="h-4 w-4" />
              <span>{{ item.label }}</span>
            </div>
          </template>
        </div>
      </div>
    </Teleport>

    <!-- 点击遮罩关闭菜单 -->
    <Teleport to="body">
      <div
        v-if="contextMenuVisible"
        class="fixed inset-0 z-[9998]"
        @click="closeContextMenu"
        @contextmenu.prevent="closeContextMenu"
      ></div>
    </Teleport>

    <!-- 创建表Modal -->
    <CreateTableModal
      v-model:visible="createTableModalVisible"
      :db-name="createTableData.dbName"
      :database="createTableData.database"
      :schema="createTableData.schema"
      :db-type="createTableData.dbType"
      @success="handleCreateTableSuccess"
    />

    <!-- 设计表Modal -->
    <TableEditorModal
      v-model:visible="tableEditorModalVisible"
      :db-name="tableEditorData.dbName"
      :database="tableEditorData.database"
      :schema="tableEditorData.schema"
      :table-name="tableEditorData.tableName"
      :db-type="tableEditorData.dbType"
      @success="handleTableEditorSuccess"
    />

    <FormAISchemaPanel
      v-model="aiPanelVisible"
      @created="handleAITablesCreated"
    />
  </div>
</template>

<style scoped>
/* 调整树节点高度 */
:deep(.el-tree-node__content) {
  display: flex;
  align-items: center;
  height: 32px;
  line-height: 32px;
  border-radius: 4px;
}

/* 懒加载时 loading 替换箭头位置，避免箭头与转圈并排显示 */
:deep(.el-tree-node__content:has(.el-tree-node__loading-icon) > .el-tree-node__expand-icon) {
  display: none;
}

:deep(.el-tree-node__loading-icon) {
  order: -1;
  flex-shrink: 0;
  width: 24px;
  height: 24px;
  margin-right: 0;
}

:deep(.el-tree-node__expand-icon) {
  flex-shrink: 0;
  width: 24px;
  height: 24px;
  padding: 0;
}

/* 选中节点的背景色 */
:deep(.el-tree-node.is-current > .el-tree-node__content) {
  background-color: var(--el-color-primary-light-9);
}

/* 悬停效果 */
:deep(.el-tree-node__content:hover) {
  background-color: var(--el-fill-color-light);
}

.data-source-splitter :deep(.el-splitter__pane) {
  height: 100%;
}

.data-source-splitter :deep(.el-splitter-bar__dragger)::before,
.data-source-splitter :deep(.el-splitter-bar__dragger)::after {
  background-color: transparent !important;
}

.data-source-splitter :deep(.el-splitter-bar__collapse-icon) {
  background: transparent !important;
  opacity: 0 !important;
}
</style>
