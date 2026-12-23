<script setup lang="ts">
import type { TreeNode } from '../types';

import { onMounted, ref, watch, nextTick } from 'vue';

import {
  Copy,
  Edit,
  Eye,
  FilePlus,
  FileText,
  Pencil,
  Play,
  RefreshCw,
  RotateCw,
  Search,
  Table,
  Trash,
} from '@vben/icons';
import { $t } from '@vben/locales';

import { ElMessage, ElMessageBox, ElTree } from 'element-plus';

import {
  createSchemaApi,
  dropDatabaseApi,
  dropSchemaApi,
  executeDDLApi,
  getDatabaseConfigsApi,
  getDatabasesApi,
  getSchemasApi,
  getTablesApi,
  getViewsApi,
  renameDatabaseApi,
  renameSchemaApi,
} from '#/api/core/database-manager';

import CreateDatabaseModal from './create-database-modal.vue';
import CreateTableModal from './create-table-modal.vue';
import DangerousActionDialog from './dangerous-action-dialog.vue';
import type { DangerousObjectType } from './dangerous-action-dialog.vue';
import TableEditorModal from './table-editor-modal.vue';
import { buildDropTableSql } from '../utils/sql-identifier';
import {
  hasSchemaLayer as checkHasSchemaLayer,
  normalizeDbType,
  supportsDatabaseCreate,
  supportsDatabaseDrop,
  supportsDatabaseRename,
  supportsSchemaDrop,
  supportsSchemaOps,
  supportsSchemaRename,
} from '../utils/db-type-capabilities';
import { DatabaseTreeNodeIcon } from '#/components/database-tree-node-icon';
import { DatabaseTreeNodeLabel } from '#/components/database-tree-node-label';

interface Props {
  selectedNode: null | TreeNode;
  /** 限定只展示单个连接根节点（用于从连接管理页进入） */
  rootConnectionCode?: string;
}

const props = defineProps<Props>();
const emit = defineEmits<{
  select: [node: null | TreeNode];
  'switch-tab': [tabName: string];
}>();

// 树数据
const treeData = ref<TreeNode[]>([]);
const treeRef = ref();
const loading = ref(false);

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

const createDatabaseModalVisible = ref(false);
const createDatabaseData = ref({
  dbName: '',
  dbType: '',
});

const tableEditorModalVisible = ref(false);
const tableEditorData = ref({
  dbName: '',
  database: '',
  dbType: '',
  schema: '',
  tableName: '',
});
const designTableNodeId = ref('');

const dangerousDialogVisible = ref(false);
const dangerousDialogLoading = ref(false);
const dangerousAction = ref<(() => Promise<void>) | null>(null);
const dangerousTarget = ref({
  name: '',
  objectType: 'table' as DangerousObjectType,
});

function resolveWriteMeta(node: TreeNode) {
  if (node.meta?.isSystem !== undefined) {
    return node.meta.isSystem;
  }
  const conn = treeData.value.find((n) => n.meta?.dbName === node.meta?.dbName);
  return conn?.meta?.isSystem ?? node.meta?.dbName === 'default';
}

function canWriteOnNode(node: TreeNode): boolean {
  return !resolveWriteMeta(node);
}

interface ContextMenuItem {
  action: () => void;
  danger?: boolean;
  disabled?: boolean;
  dividerBefore?: boolean;
  icon: typeof RefreshCw;
  label: string;
}

function isMenuItemDisabled(node: TreeNode, requiresWrite = false): boolean {
  return requiresWrite && !canWriteOnNode(node);
}

function handleMenuItemClick(item: ContextMenuItem) {
  if (item.disabled) {
    ElMessage.warning($t('database-manager.systemConnectionForbidden'));
    closeContextMenu();
    return;
  }
  item.action();
}

function buildMenuItem(
  node: TreeNode,
  item: Omit<ContextMenuItem, 'disabled'>,
  requiresWrite = false,
): ContextMenuItem {
  return {
    ...item,
    disabled: isMenuItemDisabled(node, requiresWrite),
  };
}

// 树配置
const treeProps = {
  label: 'label',
  children: 'children',
  isLeaf: 'isLeaf',
};

// 加载数据库配置（根节点）
function buildConnectionNode(
  config: Awaited<ReturnType<typeof getDatabaseConfigsApi>>[number],
): TreeNode {
  return {
    id: `conn-${config.db_name}`,
    label: config.display_name || config.name,
    type: 'connection',
    isLeaf: false,
    meta: {
      dbName: config.db_name,
      dbType: config.db_type,
      isSystem: config.is_system,
      host: config.host,
      port: config.port,
      user: config.user,
      defaultDatabase: config.database,
    },
  };
}

async function loadDatabaseConfigs() {
  loading.value = true;
  try {
    const configs = await getDatabaseConfigsApi();
    const filtered = props.rootConnectionCode
      ? configs.filter((config) => config.db_name === props.rootConnectionCode)
      : configs;

    if (props.rootConnectionCode && filtered.length === 0) {
      treeData.value = [];
      ElMessage.error($t('database-connection.connectionNotFoundForBrowse'));
      return;
    }

    treeData.value = filtered.map((config) => buildConnectionNode(config));

    if (props.rootConnectionCode && treeData.value.length === 1) {
      emit('select', treeData.value[0] ?? null);
      await nextTick();
      const rootNode = treeRef.value?.getNode(treeData.value[0]?.id);
      rootNode?.expand();
    }
  } catch (error) {
    console.error('Failed to load database configs:', error);
    ElMessage.error($t('database-manager.loadDatabaseConfigsFailed'));
  } finally {
    loading.value = false;
  }
}

// 加载数据库列表
async function loadDatabases(dbName: string) {
  try {
    const databases = await getDatabasesApi(dbName);
    const connNode = treeData.value.find((n) => n.meta?.dbName === dbName);
    const isSystem = connNode?.meta?.isSystem;
    const dbType = connNode?.meta?.dbType;
    return databases.map((db) => ({
      id: `db-${dbName}-${db.name}`,
      label: db.name,
      type: 'database' as const,
      isLeaf: false,
      meta: {
        dbName,
        dbType,
        database: db.name,
        isSystem,
      },
    }));
  } catch (error) {
    console.error('Failed to load databases:', error);
    ElMessage.error(
      `${$t('database-manager.loadDatabaseListFailed')}: ${error}`,
    );
    return [];
  }
}

// 加载Schema列表（PostgreSQL/SQL Server）
async function loadSchemas(dbName: string, database: string) {
  try {
    const schemas = await getSchemasApi(dbName, database);
    return schemas.map((schema) => ({
      id: `schema-${dbName}-${database}-${schema.name}`,
      label: schema.name,
      type: 'schema' as const,
      isLeaf: false,
      meta: {
        dbName,
        dbType: treeData.value.find((n) => n.meta?.dbName === dbName)?.meta
          ?.dbType,
        database,
        schema: schema.name,
        isSystem: treeData.value.find((n) => n.meta?.dbName === dbName)?.meta
          ?.isSystem,
      },
    }));
  } catch (error) {
    console.error('Failed to load schemas:', error);
    ElMessage.error(`${$t('database-manager.loadSchemaListFailed')}: ${error}`);
    return [];
  }
}

// 创建Tables和Views文件夹节点
function createFolders(dbName: string, database: string, schema?: string) {
  const dbType = treeData.value.find((n) => n.meta?.dbName === dbName)?.meta
    ?.dbType;

  return [
    // Tables文件夹
    {
      id: `tables-folder-${dbName}-${database}-${schema || ''}`,
      label: $t('database-manager.tablesFolder'),
      type: 'tables-folder' as const,
      isLeaf: false,
      meta: {
        dbName,
        dbType,
        database,
        schema,
      },
    },
    // Views文件夹
    {
      id: `views-folder-${dbName}-${database}-${schema || ''}`,
      label: $t('database-manager.viewsFolder'),
      type: 'views-folder' as const,
      isLeaf: false,
      meta: {
        dbName,
        dbType,
        database,
        schema,
      },
    },
  ];
}

// 加载表列表
async function loadTables(dbName: string, database: string, schema?: string) {
  try {
    const tables = await getTablesApi(dbName, database, schema);
    const dbType = treeData.value.find((n) => n.meta?.dbName === dbName)?.meta
      ?.dbType;

    return tables.map((table) => ({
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
      },
    }));
  } catch (error) {
    console.error('Failed to load tables:', error);
    ElMessage.error(`${$t('database-manager.loadTableListFailed')}: ${error}`);
    return [];
  }
}

// 加载视图列表
async function loadViews(dbName: string, database: string, schema?: string) {
  try {
    const views = await getViewsApi(dbName, database, schema);
    const dbType = treeData.value.find((n) => n.meta?.dbName === dbName)?.meta
      ?.dbType;

    return views.map((view) => ({
      id: `view-${dbName}-${database}-${schema || ''}-${view.view_name}`,
      label: view.view_name,
      type: 'view' as const,
      isLeaf: true,
      meta: {
        dbName,
        dbType,
        database,
        schema: schema || view.schema_name,
        view: view.view_name,
      },
    }));
  } catch (error) {
    console.error('Failed to load views:', error);
    ElMessage.error(`${$t('database-manager.loadViewListFailed')}: ${error}`);
    return [];
  }
}

// 懒加载子节点
async function loadNode(node: any, resolve: any) {
  // 根节点：返回已加载的treeData
  if (node.level === 0) {
    resolve(treeData.value);
    return;
  }

  const nodeData = node.data as TreeNode;
  const { type, meta } = nodeData;

  // 检查meta是否存在
  if (!meta) {
    resolve([]);
    return;
  }

  try {
    // 连接节点：加载数据库列表
    if (type === 'connection' && meta.dbName) {
      const nodes = await loadDatabases(meta.dbName);
      resolve(nodes);
      return;
    }

    // 数据库节点：根据数据库类型决定加载Schema还是文件夹
    if (type === 'database' && meta.dbName && meta.database) {
      const dbType = meta.dbType?.toLowerCase();
      if (checkHasSchemaLayer(dbType)) {
        // PostgreSQL/SQL Server/Oracle：加载Schema列表
        const nodes = await loadSchemas(meta.dbName, meta.database);
        resolve(nodes);
      } else {
        // MySQL：直接加载Tables和Views文件夹
        const nodes = createFolders(meta.dbName, meta.database);
        resolve(nodes);
      }
      return;
    }

    // Schema节点：加载Tables和Views文件夹
    if (type === 'schema' && meta.dbName && meta.database) {
      const nodes = createFolders(meta.dbName, meta.database, meta.schema);
      resolve(nodes);
      return;
    }

    // Tables文件夹节点：加载表列表
    if (type === 'tables-folder' && meta.dbName && meta.database) {
      const nodes = await loadTables(meta.dbName, meta.database, meta.schema);
      resolve(nodes);
      return;
    }

    // Views文件夹节点：加载视图列表
    if (type === 'views-folder' && meta.dbName && meta.database) {
      const nodes = await loadViews(meta.dbName, meta.database, meta.schema);
      resolve(nodes);
      return;
    }

    // 表节点是叶子节点，不应该走到这里
    resolve([]);
  } catch (error) {
    console.error('Failed to load node:', error);
    resolve([]);
  }
}

// 节点点击
function handleNodeClick(data: TreeNode) {
  emit('select', data);
}

// 右键菜单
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

// 关闭右键菜单
function closeContextMenu() {
  contextMenuVisible.value = false;
}

// 刷新节点
async function handleRefreshNode() {
  if (!contextMenuNode.value || !treeRef.value) {
    closeContextMenu();
    return;
  }

  const node = contextMenuNode.value;
  const treeInstance = treeRef.value;

  try {
    // 获取当前节点在ElTree中的Node对象
    const treeNode = treeInstance.getNode(node.id);

    if (!treeNode) {
      ElMessage.warning($t('database-manager.cannotFindNode'));
      closeContextMenu();
      return;
    }

    // 如果节点已展开，先折叠再展开以触发重新加载
    if (treeNode.expanded) {
      // 清除该节点的子节点缓存
      treeNode.loaded = false;
      treeNode.childNodes = [];

      // 折叠节点
      treeNode.collapse();

      // 等待一小段时间后重新展开
      await new Promise((resolve) => setTimeout(resolve, 100));

      // 重新展开，触发懒加载
      treeNode.expand();

      ElMessage.success($t('database-manager.refreshSuccess'));
    } else {
      // 如果节点未展开，清除加载状态即可
      treeNode.loaded = false;
      treeNode.childNodes = [];
      ElMessage.success($t('database-manager.expandNodeToViewLatestData'));
    }
  } catch (error) {
    console.error('刷新节点失败:', error);
    ElMessage.error($t('database-manager.refreshFailed'));
  }

  closeContextMenu();
}

// 查看信息
function handleViewInfo() {
  if (contextMenuNode.value) {
    emit('select', contextMenuNode.value);
  }
  closeContextMenu();
}

// 复制名称
function handleCopyName() {
  if (contextMenuNode.value) {
    navigator.clipboard.writeText(contextMenuNode.value.label);
    ElMessage.success($t('database-manager.copiedToClipboard'));
  }
  closeContextMenu();
}

// 执行SQL
function handleExecuteSQL() {
  if (contextMenuNode.value) {
    emit('select', contextMenuNode.value);
    // 通知父组件切换到SQL执行Tab
    emit('switch-tab', 'sql');
  }
  closeContextMenu();
}

// 导出数据
function handleExport() {
  ElMessage.info('导出功能开发中...');
  closeContextMenu();
}

// 导入数据
function handleImport() {
  ElMessage.info('导入功能开发中...');
  closeContextMenu();
}

// 创建Schema
async function resolveDatabaseForNode(node: TreeNode): Promise<string | undefined> {
  if (node.meta?.database) {
    return node.meta.database;
  }
  if (node.type === 'connection' && node.meta?.dbName) {
    try {
      const databases = await getDatabasesApi(node.meta.dbName);
      return databases[0]?.name || node.meta.defaultDatabase || 'DAMENG';
    } catch {
      return node.meta.defaultDatabase || 'DAMENG';
    }
  }
  return undefined;
}

async function handleCreateSchema() {
  if (!contextMenuNode.value || !canWriteOnNode(contextMenuNode.value)) {
    ElMessage.warning($t('database-manager.systemConnectionForbidden'));
    closeContextMenu();
    return;
  }

  const node = contextMenuNode.value;
  const dbType = normalizeDbType(node.meta?.dbType);
  closeContextMenu();

  try {
    const { value: schemaName } = await ElMessageBox.prompt(
      dbType === 'dameng'
        ? $t('database-manager.enterDamengSchemaName')
        : $t('database-manager.enterSchemaName'),
      $t('database-manager.createSchema'),
      {
        confirmButtonText: $t('database-manager.confirm'),
        cancelButtonText: $t('database-manager.cancel'),
        inputPattern: /^[a-z_]\w*$/i,
        inputErrorMessage: $t('database-manager.schemaNamePattern'),
      },
    );

    const database = await resolveDatabaseForNode(node);
    const result = await createSchemaApi(node.meta?.dbName || '', {
      database,
      name: schemaName,
    });

    if (result.success) {
      ElMessage.success(
        $t('database-manager.schemaCreatedSuccess', { schemaName }),
      );
      await handleRefreshNodeFor(node);
    } else {
      ElMessage.error(
        result.message || $t('database-manager.createSchemaFailed'),
      );
    }
  } catch (error: any) {
    if (error !== 'cancel' && error?.message !== 'cancel') {
      ElMessage.error(
        error.message || $t('database-manager.createSchemaFailed'),
      );
    }
  }
}

// 创建数据库
function handleCreateDatabase() {
  if (!contextMenuNode.value || !canWriteOnNode(contextMenuNode.value)) {
    ElMessage.warning($t('database-manager.systemConnectionForbidden'));
    closeContextMenu();
    return;
  }

  const { meta } = contextMenuNode.value;
  createDatabaseData.value = {
    dbName: meta?.dbName || '',
    dbType: meta?.dbType || '',
  };
  createDatabaseModalVisible.value = true;
  closeContextMenu();
}

async function handleCreateDatabaseSuccess() {
  const connNode = treeData.value.find(
    (n) => n.meta?.dbName === createDatabaseData.value.dbName,
  );
  if (connNode && treeRef.value) {
    const treeNode = treeRef.value.getNode(connNode.id);
    if (treeNode) {
      treeNode.loaded = false;
      treeNode.expand();
    }
  }
}

function openDangerousDialog(
  objectType: DangerousObjectType,
  objectName: string,
  action: () => Promise<void>,
) {
  dangerousTarget.value = { name: objectName, objectType };
  dangerousAction.value = action;
  dangerousDialogVisible.value = true;
}

async function handleDangerousConfirm() {
  if (!dangerousAction.value) {
    return;
  }
  dangerousDialogLoading.value = true;
  try {
    await dangerousAction.value();
    dangerousDialogVisible.value = false;
  } finally {
    dangerousDialogLoading.value = false;
    dangerousAction.value = null;
  }
}

function handleDropDatabase() {
  const node = contextMenuNode.value;
  closeContextMenu();
  if (!node?.meta?.database || !node.meta.dbName) {
    return;
  }
  if (!canWriteOnNode(node)) {
    ElMessage.warning($t('database-manager.systemConnectionForbidden'));
    return;
  }

  const { database, dbName } = node.meta;
  openDangerousDialog('database', database, async () => {
    const result = await dropDatabaseApi(dbName, database);
    if (result.success) {
      ElMessage.success(
        $t('database-manager.databaseDropped', { name: database }),
      );
      if (treeRef.value) {
        const parentNode = treeRef.value.getNode(`conn-${dbName}`);
        if (parentNode) {
          parentNode.loaded = false;
          parentNode.expand();
        }
      }
    } else {
      ElMessage.error(
        result.message || $t('database-manager.dropDatabaseFailed'),
      );
    }
  });
}

function handleRenameDatabase() {
  const node = contextMenuNode.value;
  closeContextMenu();
  if (!node?.meta?.database || !node.meta.dbName) {
    return;
  }
  if (!canWriteOnNode(node)) {
    ElMessage.warning($t('database-manager.systemConnectionForbidden'));
    return;
  }

  const { database, dbName } = node.meta;

  ElMessageBox.prompt(
    $t('database-manager.enterNewDatabaseName'),
    $t('database-manager.renameDatabase'),
    {
      confirmButtonText: $t('database-manager.confirm'),
      cancelButtonText: $t('database-manager.cancel'),
      inputPattern: /^[a-z_]\w*$/i,
      inputErrorMessage: $t('database-manager.databaseNamePattern'),
    },
  )
    .then(async ({ value: newName }) => {
      try {
        const result = await renameDatabaseApi(dbName, database, {
          new_name: newName,
        });
        if (result.success) {
          ElMessage.success(
            $t('database-manager.databaseRenamed', { name: newName }),
          );
          if (treeRef.value) {
            const parentNode = treeRef.value.getNode(`conn-${dbName}`);
            if (parentNode) {
              parentNode.loaded = false;
              parentNode.expand();
            }
          }
        } else {
          ElMessage.error(
            result.message || $t('database-manager.renameDatabaseFailed'),
          );
        }
      } catch (error: any) {
        ElMessage.error(
          error.message || $t('database-manager.renameDatabaseFailed'),
        );
      }
    })
    .catch(() => {});
}

function handleDropSchema() {
  const node = contextMenuNode.value;
  closeContextMenu();
  if (!node?.meta?.schema || !node.meta.dbName || !canWriteOnNode(node)) {
    return;
  }

  const { schema, dbName, database } = node.meta;
  openDangerousDialog('schema', schema, async () => {
    const result = await dropSchemaApi(dbName, schema, database);
    if (result.success) {
      ElMessage.success(
        $t('database-manager.schemaDropped', { name: schema }),
      );
      if (treeRef.value && database) {
        const parentNode = treeRef.value.getNode(`db-${dbName}-${database}`);
        if (parentNode) {
          parentNode.loaded = false;
          parentNode.expand();
        }
      }
    } else {
      ElMessage.error(result.message || $t('database-manager.dropSchemaFailed'));
    }
  });
}

function handleRenameSchema() {
  const node = contextMenuNode.value;
  closeContextMenu();
  if (!node?.meta?.schema || !node.meta.dbName || !canWriteOnNode(node)) {
    return;
  }

  const { schema, dbName, database } = node.meta;

  ElMessageBox.prompt(
    $t('database-manager.enterNewSchemaName'),
    $t('database-manager.renameSchema'),
    {
      confirmButtonText: $t('database-manager.confirm'),
      cancelButtonText: $t('database-manager.cancel'),
      inputPattern: /^[a-z_]\w*$/i,
      inputErrorMessage: $t('database-manager.schemaNamePattern'),
    },
  )
    .then(async ({ value: newName }) => {
      try {
        const result = await renameSchemaApi(dbName, schema, {
          database,
          new_name: newName,
        });
        if (result.success) {
          ElMessage.success(
            $t('database-manager.schemaRenamed', { name: newName }),
          );
          if (treeRef.value && database) {
            const parentNode = treeRef.value.getNode(`db-${dbName}-${database}`);
            if (parentNode) {
              parentNode.loaded = false;
              parentNode.expand();
            }
          }
        } else {
          ElMessage.error(
            result.message || $t('database-manager.renameSchemaFailed'),
          );
        }
      } catch (error: any) {
        ElMessage.error(
          error.message || $t('database-manager.renameSchemaFailed'),
        );
      }
    })
    .catch(() => {});
}

async function handleRefreshNodeFor(node: TreeNode) {
  contextMenuNode.value = node;
  await handleRefreshNode();
}

function handleCreateTable() {
  if (contextMenuNode.value) {
    const { meta } = contextMenuNode.value;

    createTableData.value = {
      dbName: meta?.dbName || '',
      database: meta?.database || '',
      schema: meta?.schema || '',
      dbType: meta?.dbType || '',
    };

    createTableModalVisible.value = true;
  }
  closeContextMenu();
}

// 创建表成功回调
async function handleCreateTableSuccess(tableName?: string) {
  // 不显示消息，create-table-modal已经显示了

  // 刷新Tables文件夹节点
  if (contextMenuNode.value && treeRef.value) {
    const { type, meta } = contextMenuNode.value;

    // 找到tables-folder节点
    let tablesFolderNode = null;

    if (type === 'tables-folder') {
      tablesFolderNode = treeRef.value.getNode(contextMenuNode.value.id);
    } else if (type === 'schema' || type === 'database') {
      // 需要找到该schema/database下的tables-folder
      const parentNode = treeRef.value.getNode(contextMenuNode.value.id);
      if (parentNode && parentNode.childNodes) {
        tablesFolderNode = parentNode.childNodes.find(
          (child: any) => child.data?.type === 'tables-folder',
        );
      }
    }

    // 刷新tables-folder节点
    if (tablesFolderNode) {
      tablesFolderNode.loaded = false;
      tablesFolderNode.childNodes = [];

      // 如果节点已展开，重新加载
      if (tablesFolderNode.expanded) {
        tablesFolderNode.collapse();
        await new Promise((resolve) => setTimeout(resolve, 100));
        await tablesFolderNode.expand();

        // 等待节点加载完成后，选中新创建的表
        if (tableName) {
          await new Promise((resolve) => setTimeout(resolve, 200));

          // 查找新创建的表节点
          const tableNode = tablesFolderNode.childNodes?.find(
            (child: any) =>
              child.data?.label === tableName || child.data?.name === tableName,
          );

          if (tableNode) {
            // 选中该节点
            treeRef.value.setCurrentKey(tableNode.data.id);
            // 触发选择事件
            handleNodeClick(tableNode.data);
          }
        }
      } else {
        // 如果未展开，先展开
        await tablesFolderNode.expand();

        // 等待加载后选中
        if (tableName) {
          await new Promise((resolve) => setTimeout(resolve, 200));
          const tableNode = tablesFolderNode.childNodes?.find(
            (child: any) =>
              child.data?.label === tableName || child.data?.name === tableName,
          );

          if (tableNode) {
            treeRef.value.setCurrentKey(tableNode.data.id);
            handleNodeClick(tableNode.data);
          }
        }
      }
    }
  }
}

// 设计表
function openTableEditor(node: TreeNode) {
  if (!node.meta?.dbName || !node.meta?.table) {
    return;
  }

  designTableNodeId.value = node.id;
  tableEditorData.value = {
    dbName: node.meta.dbName,
    database: node.meta.database || '',
    schema: node.meta.schema || '',
    tableName: node.meta.table,
    dbType: node.meta.dbType || 'postgresql',
  };
  tableEditorModalVisible.value = true;
}

function handleDesignTable() {
  if (contextMenuNode.value) {
    if (isMenuItemDisabled(contextMenuNode.value, true)) {
      ElMessage.warning($t('database-manager.systemConnectionForbidden'));
      closeContextMenu();
      return;
    }
    openTableEditor(contextMenuNode.value);
  }
  closeContextMenu();
}

async function handleTableEditorSuccess() {
  if (!treeRef.value || !designTableNodeId.value) {
    return;
  }

  const treeNode = treeRef.value.getNode(designTableNodeId.value);
  const parentNode = treeNode?.parent;
  if (parentNode) {
    parentNode.loaded = false;
    parentNode.childNodes = [];
    if (parentNode.expanded) {
      parentNode.collapse();
      await new Promise((resolve) => setTimeout(resolve, 100));
      await parentNode.expand();
    }
  }
}

// 删除表
function handleDeleteTable() {
  const node = contextMenuNode.value;
  closeContextMenu();

  if (!node || node.type !== 'table' || !node.meta?.dbName || !node.meta?.table) {
    return;
  }

  const { meta, label, id } = node;

  openDangerousDialog('table', label, async () => {
    const sql = buildDropTableSql(
      meta.schema,
      meta.table,
      meta.dbType || 'postgresql',
    );

    const result = await executeDDLApi(meta.dbName, {
      sql,
      database: meta.database,
      schema_name: meta.schema,
    });

    if (result.success) {
      ElMessage.success($t('database-manager.deleteTableSuccess'));

      const treeNode = treeRef.value?.getNode(id);
      treeNode?.remove();

      if (props.selectedNode?.id === id) {
        treeRef.value?.setCurrentKey(undefined);
        emit('select', null);
      }
    } else {
      ElMessage.error(
        result.message || $t('database-manager.deleteTableFailed'),
      );
    }
  });
}

// 查询数据
function handleQueryData() {
  if (contextMenuNode.value) {
    emit('select', contextMenuNode.value);
    // 通知父组件切换到数据Tab
    emit('switch-tab', 'data');
  }
  closeContextMenu();
}

// 生成DDL
function handleGenerateDDL() {
  if (contextMenuNode.value) {
    const { meta } = contextMenuNode.value;
    if (meta?.dbName && meta?.table) {
      // 通知父组件显示DDL
      emit('generate-ddl', {
        dbName: meta.dbName,
        database: meta.database,
        schema: meta.schema,
        table: meta.table,
      });
    }
  }
  closeContextMenu();
}

// 清空表数据
function handleTruncateTable() {
  if (contextMenuNode.value) {
    ElMessageBox.confirm(
      `确定要清空表 "${contextMenuNode.value.label}" 的所有数据吗？此操作不可恢复！`,
      '警告',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning',
        confirmButtonClass: 'el-button--danger',
      },
    )
      .then(() => {
        ElMessage.info('清空表功能开发中...');
      })
      .catch(() => {
        // 用户取消
      });
  }
  closeContextMenu();
}

// 查看视图定义
function handleViewDefinition() {
  if (contextMenuNode.value) {
    emit('select', contextMenuNode.value);
    // 通知父组件切换到视图定义Tab
    emit('switch-tab', 'definition');
  }
  closeContextMenu();
}

// 刷新物化视图（仅物化视图）
function handleRefreshMaterializedView() {
  if (contextMenuNode.value) {
    const { meta } = contextMenuNode.value;
    // 检查是否是物化视图
    if (meta?.view) {
      ElMessageBox.confirm(
        `确定要刷新物化视图 "${contextMenuNode.value.label}" 吗？`,
        '提示',
        {
          confirmButtonText: '确定',
          cancelButtonText: '取消',
          type: 'info',
        },
      )
        .then(() => {
          ElMessage.info('刷新物化视图功能开发中...');
        })
        .catch(() => {
          // 用户取消
        });
    } else {
      ElMessage.warning('只有物化视图才需要手动刷新');
    }
  }
  closeContextMenu();
}

// 创建新视图
function handleCreateView() {
  ElMessage.info('创建视图功能开发中...');
  closeContextMenu();
}

// 导出所有表
function handleExportAllTables() {
  if (contextMenuNode.value) {
    ElMessageBox.confirm(
      '确定要导出当前Schema/Database下的所有表吗？',
      '提示',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'info',
      },
    )
      .then(() => {
        ElMessage.info('导出所有表功能开发中...');
      })
      .catch(() => {
        // 用户取消
      });
  }
  closeContextMenu();
}

// 导出所有视图
function handleExportAllViews() {
  if (contextMenuNode.value) {
    ElMessageBox.confirm(
      '确定要导出当前Schema/Database下的所有视图吗？',
      '提示',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'info',
      },
    )
      .then(() => {
        ElMessage.info('导出所有视图功能开发中...');
      })
      .catch(() => {
        // 用户取消
      });
  }
  closeContextMenu();
}

// 查看表统计
function handleViewTableStats() {
  if (contextMenuNode.value) {
    emit('select', contextMenuNode.value);
    // 通知父组件切换到统计Tab
    emit('switch-tab', 'stats');
  }
  closeContextMenu();
}

// 刷新所有物化视图
function handleRefreshAllMaterializedViews() {
  if (contextMenuNode.value) {
    ElMessageBox.confirm(
      '确定要刷新当前Schema/Database下的所有物化视图吗？这可能需要一些时间。',
      '提示',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning',
      },
    )
      .then(() => {
        ElMessage.info('刷新所有物化视图功能开发中...');
      })
      .catch(() => {
        // 用户取消
      });
  }
  closeContextMenu();
}

// 获取右键菜单项
function getContextMenuItems(): ContextMenuItem[] {
  if (!contextMenuNode.value) return [];

  const node = contextMenuNode.value;
  const { type } = node;
  const dbType = node.meta?.dbType?.toLowerCase();
  const supportsSchema = supportsSchemaOps(dbType);
  const hasSchemaLayer = checkHasSchemaLayer(dbType);

  // 连接节点菜单
  if (type === 'connection') {
    const items: ContextMenuItem[] = [
      buildMenuItem(node, {
        label: $t('database-manager.refreshConnection'),
        icon: RefreshCw,
        action: handleRefreshNode,
      }),
      buildMenuItem(node, {
        label: $t('database-manager.viewInfo'),
        icon: Eye,
        action: handleViewInfo,
      }),
    ];
    if (supportsDatabaseCreate(dbType)) {
      items.push(
        buildMenuItem(
          node,
          {
            label: $t('database-manager.createDatabase'),
            icon: FilePlus,
            action: handleCreateDatabase,
            dividerBefore: true,
          },
          true,
        ),
      );
    } else if (supportsSchema) {
      items.push(
        buildMenuItem(
          node,
          {
            label: $t('database-manager.createSchema'),
            icon: FilePlus,
            action: handleCreateSchema,
            dividerBefore: true,
          },
          true,
        ),
      );
    }
    items.push(
      buildMenuItem(node, {
        label: $t('database-manager.copyConnectionName'),
        icon: Copy,
        action: handleCopyName,
        dividerBefore: true,
      }),
    );
    return items;
  }

  // 数据库节点菜单
  if (type === 'database') {
    const items: ContextMenuItem[] = [
      buildMenuItem(node, {
        label: $t('database-manager.refreshDatabase'),
        icon: RefreshCw,
        action: handleRefreshNode,
      }),
      buildMenuItem(node, {
        label: $t('database-manager.viewInfo'),
        icon: Eye,
        action: handleViewInfo,
      }),
    ];

    if (supportsSchema) {
      items.push(
        buildMenuItem(
          node,
          {
            label: $t('database-manager.createSchema'),
            icon: FilePlus,
            action: handleCreateSchema,
            dividerBefore: true,
          },
          true,
        ),
      );
    }

    if (!hasSchemaLayer) {
      items.push(
        buildMenuItem(
          node,
          {
            label: $t('database-manager.createNewTable'),
            icon: FilePlus,
            action: handleCreateTable,
            dividerBefore: !supportsSchema,
          },
          true,
        ),
      );
    }

    if (supportsDatabaseRename(dbType)) {
      items.push(
        buildMenuItem(
          node,
          {
            label: $t('database-manager.renameDatabase'),
            icon: Pencil,
            action: handleRenameDatabase,
          },
          true,
        ),
      );
    }

    if (supportsDatabaseDrop(dbType)) {
      items.push(
        buildMenuItem(
          node,
          {
            label: $t('database-manager.dropDatabase'),
            icon: Trash,
            action: handleDropDatabase,
            danger: true,
          },
          true,
        ),
      );
    }

    items.push(
      buildMenuItem(node, {
        label: $t('database-manager.executeSql'),
        icon: Play,
        action: handleExecuteSQL,
        dividerBefore: true,
      }),
      buildMenuItem(node, {
        label: $t('database-manager.copyDatabaseName'),
        icon: Copy,
        action: handleCopyName,
      }),
    );

    return items;
  }

  // Schema节点菜单
  if (type === 'schema') {
    const items: ContextMenuItem[] = [
      buildMenuItem(node, {
        label: $t('database-manager.refreshSchema'),
        icon: RefreshCw,
        action: handleRefreshNode,
      }),
      buildMenuItem(node, {
        label: $t('database-manager.viewInfo'),
        icon: Eye,
        action: handleViewInfo,
      }),
      buildMenuItem(
        node,
        {
          label: $t('database-manager.createNewTable'),
          icon: FilePlus,
          action: handleCreateTable,
          dividerBefore: true,
        },
        true,
      ),
    ];

    if (supportsSchemaRename(dbType)) {
      items.push(
        buildMenuItem(
          node,
          {
            label: $t('database-manager.renameSchema'),
            icon: Pencil,
            action: handleRenameSchema,
          },
          true,
        ),
      );
    }

    if (supportsSchemaDrop(dbType)) {
      items.push(
        buildMenuItem(
          node,
          {
            label: $t('database-manager.dropSchema'),
            icon: Trash,
            action: handleDropSchema,
            danger: true,
          },
          true,
        ),
      );
    }

    items.push(
      buildMenuItem(node, {
        label: $t('database-manager.copySchemaName'),
        icon: Copy,
        action: handleCopyName,
        dividerBefore: true,
      }),
    );

    return items;
  }

  // Tables文件夹菜单
  if (type === 'tables-folder') {
    return [
      buildMenuItem(node, {
        label: $t('database-manager.refreshTableList'),
        icon: RefreshCw,
        action: handleRefreshNode,
      }),
      buildMenuItem(
        node,
        {
          label: $t('database-manager.createNewTable'),
          icon: FilePlus,
          action: handleCreateTable,
          dividerBefore: true,
        },
        true,
      ),
      buildMenuItem(node, {
        label: $t('database-manager.viewStatistics'),
        icon: Eye,
        action: handleViewTableStats,
        dividerBefore: true,
      }),
    ];
  }

  // Views文件夹菜单
  if (type === 'views-folder') {
    return [
      buildMenuItem(node, {
        label: $t('database-manager.refreshViewList'),
        icon: RefreshCw,
        action: handleRefreshNode,
      }),
      buildMenuItem(node, {
        label: $t('database-manager.createNewView'),
        icon: FilePlus,
        action: handleCreateView,
        dividerBefore: true,
      }),
      buildMenuItem(node, {
        label: $t('database-manager.refreshAllMaterializedViews'),
        icon: RotateCw,
        action: handleRefreshAllMaterializedViews,
        dividerBefore: true,
      }),
    ];
  }

  // 表节点菜单
  if (type === 'table') {
    return [
      buildMenuItem(node, {
        label: $t('database-manager.viewTableStructure'),
        icon: Eye,
        action: handleViewInfo,
      }),
      buildMenuItem(node, {
        label: $t('database-manager.queryData'),
        icon: Search,
        action: handleQueryData,
        dividerBefore: true,
      }),
      buildMenuItem(
        node,
        {
          label: $t('database-manager.designTableAction'),
          icon: Edit,
          action: handleDesignTable,
          dividerBefore: true,
        },
        true,
      ),
      buildMenuItem(node, {
        label: $t('database-manager.copyTableName'),
        icon: Copy,
        action: handleCopyName,
        dividerBefore: true,
      }),
      buildMenuItem(node, {
        label: $t('database-manager.refresh'),
        icon: RefreshCw,
        action: handleRefreshNode,
        dividerBefore: true,
      }),
      buildMenuItem(
        node,
        {
          label: $t('database-manager.deleteTable'),
          icon: Trash,
          action: handleDeleteTable,
          danger: true,
        },
        true,
      ),
    ];
  }

  // 视图节点菜单
  if (type === 'view') {
    return [
      buildMenuItem(node, {
        label: $t('database-manager.viewViewStructure'),
        icon: Eye,
        action: handleViewInfo,
      }),
      buildMenuItem(node, {
        label: $t('database-manager.queryData'),
        icon: Search,
        action: handleQueryData,
        dividerBefore: true,
      }),
      buildMenuItem(node, {
        label: $t('database-manager.viewDefinitionSQL'),
        icon: FileText,
        action: handleViewDefinition,
      }),
      buildMenuItem(node, {
        label: $t('database-manager.executeSql'),
        icon: Play,
        action: handleExecuteSQL,
        dividerBefore: true,
      }),
      buildMenuItem(node, {
        label: $t('database-manager.refreshView'),
        icon: RefreshCw,
        action: handleRefreshMaterializedView,
        dividerBefore: true,
      }),
      buildMenuItem(node, {
        label: $t('database-manager.copyViewName'),
        icon: Copy,
        action: handleCopyName,
      }),
    ];
  }

  return [];
}

// 搜索节点
function filterNode(value: string, data: any) {
  if (!value) return true;
  return data.label?.toLowerCase().includes(value.toLowerCase()) || false;
}

// 处理搜索 - 暴露给父组件调用
function handleSearch(keyword: string) {
  if (treeRef.value) {
    treeRef.value.filter(keyword);
  }
}

// 刷新数据 - 暴露给父组件调用
async function handleRefresh() {
  try {
    await loadDatabaseConfigs();
    ElMessage.success($t('database-manager.refreshSuccess'));
  } catch {
    ElMessage.error($t('database-manager.refreshFailed'));
  }
}

async function expandNodeById(nodeId: string) {
  if (!treeRef.value) {
    return;
  }
  const node = treeRef.value.getNode(nodeId);
  if (!node || node.isLeaf) {
    return;
  }
  if (!node.expanded) {
    node.expand();
    await new Promise((resolve) => setTimeout(resolve, 200));
  }
}

async function selectNodeByMeta(
  meta: Partial<NonNullable<TreeNode['meta']>>,
  type: TreeNode['type'],
  label: string,
) {
  if (!meta.dbName || !treeRef.value) {
    return;
  }

  const chain: string[] = [`conn-${meta.dbName}`];

  if (type === 'connection') {
    await expandNodeById(chain[0]!);
    treeRef.value.setCurrentKey(chain[0]);
    const node = treeRef.value.getNode(chain[0]);
    if (node?.data) {
      handleNodeClick(node.data);
    }
    return;
  }

  if (meta.database) {
    chain.push(`db-${meta.dbName}-${meta.database}`);
  }

  if (type === 'database') {
    for (const id of chain) {
      await expandNodeById(id);
    }
    const targetId = chain[chain.length - 1]!;
    treeRef.value.setCurrentKey(targetId);
    const node = treeRef.value.getNode(targetId);
    if (node?.data) {
      handleNodeClick(node.data);
    }
    return;
  }

  const dbType = meta.dbType?.toLowerCase();
  const hasSchemaLayer = checkHasSchemaLayer(dbType);

  if (hasSchemaLayer && meta.schema) {
    chain.push(`schema-${meta.dbName}-${meta.database}-${meta.schema}`);
  }

  if (type === 'schema') {
    for (const id of chain) {
      await expandNodeById(id);
    }
    const targetId = chain[chain.length - 1]!;
    treeRef.value.setCurrentKey(targetId);
    const node = treeRef.value.getNode(targetId);
    if (node?.data) {
      handleNodeClick(node.data);
    }
    return;
  }

  if (type === 'table') {
    chain.push(
      `tables-folder-${meta.dbName}-${meta.database}-${meta.schema || ''}`,
    );
    chain.push(
      `table-${meta.dbName}-${meta.database}-${meta.schema || ''}-${label}`,
    );
  } else if (type === 'view') {
    chain.push(
      `views-folder-${meta.dbName}-${meta.database}-${meta.schema || ''}`,
    );
    chain.push(
      `view-${meta.dbName}-${meta.database}-${meta.schema || ''}-${label}`,
    );
  } else {
    return;
  }

  for (const id of chain) {
    await expandNodeById(id);
  }

  const targetId = chain[chain.length - 1]!;
  const targetNode = treeRef.value.getNode(targetId);
  if (targetNode?.data) {
    treeRef.value.setCurrentKey(targetId);
    handleNodeClick(targetNode.data);
  }
}

function invokeWithNode(node: TreeNode, fn: () => void) {
  contextMenuNode.value = node;
  fn();
}

function invokeDangerousWithNode(
  node: TreeNode,
  action: 'dropDatabase' | 'dropSchema' | 'dropTable',
) {
  contextMenuNode.value = node;
  if (action === 'dropDatabase') {
    handleDropDatabase();
  } else if (action === 'dropSchema') {
    handleDropSchema();
  } else {
    handleDeleteTable();
  }
}

function switchToTableData(node: TreeNode) {
  emit('select', node);
  emit('switch-tab', 'data');
}

// 暴露方法给父组件
defineExpose({
  canWriteOnNode,
  handleSearch,
  handleRefresh,
  invokeDangerousWithNode,
  invokeWithNode,
  openCreateDatabase: (node: TreeNode) =>
    invokeWithNode(node, handleCreateDatabase),
  openCreateSchema: (node: TreeNode) => invokeWithNode(node, handleCreateSchema),
  openCreateTable: (node: TreeNode) => invokeWithNode(node, handleCreateTable),
  openDesignTable: openTableEditor,
  openDropDatabase: (node: TreeNode) => invokeWithNode(node, handleDropDatabase),
  openDropSchema: (node: TreeNode) => invokeWithNode(node, handleDropSchema),
  openDropTable: (node: TreeNode) => invokeWithNode(node, handleDeleteTable),
  refreshNode: handleRefreshNodeFor,
  renameDatabase: (node: TreeNode) =>
    invokeWithNode(node, handleRenameDatabase),
  renameSchema: (node: TreeNode) => invokeWithNode(node, handleRenameSchema),
  selectNodeByMeta,
  switchToTableData,
});

watch(
  () => props.rootConnectionCode,
  () => {
    loadDatabaseConfigs();
  },
);

// 页面加载时初始化根节点
onMounted(() => {
  loadDatabaseConfigs();
});
</script>

<template>
  <div class="h-full">
    <!-- 树形结构 -->
    <div class="h-full">
      <div v-if="loading" class="flex h-64 items-center justify-center">
        <span class="text-muted-foreground">{{ $t('database-manager.loading') }}</span>
      </div>

      <ElTree
        v-else
        ref="treeRef"
        :data="treeData"
        :props="treeProps"
        :load="loadNode"
        :filter-node-method="filterNode"
        node-key="id"
        lazy
        highlight-current
        @node-click="handleNodeClick"
        @node-contextmenu="handleContextMenu"
      >
        <template #default="{ node, data }">
          <div class="flex items-center gap-2">
            <!-- 图标 -->
            <DatabaseTreeNodeIcon
              :type="data.type"
              :db-type="data.meta?.dbType"
              :size="16"
            />
            <!-- 标签 -->
            <DatabaseTreeNodeLabel
              :label="node.label"
              :type="data.type"
              :is-system="data.meta?.isSystem"
              :db-name="data.meta?.dbName"
            />
          </div>
        </template>
      </ElTree>
    </div>

    <!-- 右键菜单 -->
    <Teleport to="body">
      <div
        v-if="contextMenuVisible"
        class="border-border bg-[var(--el-bg-color-overlay)] fixed z-[9999] max-h-[min(70vh,480px)] min-w-[180px] overflow-y-auto rounded-lg border shadow-lg"
        :style="contextMenuStyle"
        @click.stop
      >
        <div class="py-1">
          <template v-for="(item, index) in getContextMenuItems()" :key="index">
            <div
              v-if="item.dividerBefore"
              class="bg-border my-1 h-px"
            ></div>
            <div
              class="flex items-center gap-2 px-3 py-2 text-sm transition-colors"
              :class="
                item.disabled
                  ? 'text-muted-foreground cursor-not-allowed opacity-50'
                  : item.danger
                    ? 'text-[var(--el-color-danger)] hover:bg-[var(--el-color-danger-light-9)] cursor-pointer'
                    : 'hover:bg-[var(--el-fill-color-light)] cursor-pointer'
              "
              @click="handleMenuItemClick(item)"
            >
              <component :is="item.icon" :size="14" />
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

    <CreateDatabaseModal
      v-model="createDatabaseModalVisible"
      :db-name="createDatabaseData.dbName"
      :db-type="createDatabaseData.dbType"
      @success="handleCreateDatabaseSuccess"
    />

    <DangerousActionDialog
      v-model="dangerousDialogVisible"
      :object-type="dangerousTarget.objectType"
      :object-name="dangerousTarget.name"
      :confirm-loading="dangerousDialogLoading"
      @confirm="handleDangerousConfirm"
    />

    <TableEditorModal
      v-model:visible="tableEditorModalVisible"
      :db-name="tableEditorData.dbName"
      :database="tableEditorData.database"
      :schema="tableEditorData.schema"
      :table-name="tableEditorData.tableName"
      :db-type="tableEditorData.dbType"
      @success="handleTableEditorSuccess"
    />
  </div>
</template>

<style scoped>
/* 调整树节点高度 */
:deep(.el-tree-node__content) {
  display: flex;
  align-items: center;
  height: 34px;
  margin-bottom: 4px;
  line-height: 34px;
  border-radius: 6px;
}

/* 懒加载时 loading 替换箭头位置 */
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

/* 调整展开/收起图标的对齐 */
:deep(.el-tree-node__expand-icon) {
  flex-shrink: 0;
  width: 24px;
  height: 24px;
  padding: 0;
}

/* 选中节点的背景色 - 使用primary色 */
:deep(.el-tree-node.is-current > .el-tree-node__content) {
  color: var(--el-color-primary);
  background-color: var(--el-color-primary-light-9);
}

/* 悬停效果 */
:deep(.el-tree-node__content:hover) {
  background-color: var(--el-fill-color-light);
}

/* 选中节点悬停时保持primary色 */
:deep(.el-tree-node.is-current > .el-tree-node__content:hover) {
  background-color: var(--el-color-primary-light-8);
}
</style>
