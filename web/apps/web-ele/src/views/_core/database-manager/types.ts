export interface TreeNode {
  id: string;
  label: string;
  type:
    | 'connection'
    | 'database'
    | 'schema'
    | 'table'
    | 'tables-folder'
    | 'view'
    | 'views-folder';
  children?: TreeNode[];
  isLeaf?: boolean;
  meta?: {
    database?: string;
    dbName?: string;
    dbType?: string;
    defaultDatabase?: string;
    host?: string;
    isSystem?: boolean;
    port?: number;
    schema?: string;
    table?: string;
    user?: string;
    view?: string;
  };
}
