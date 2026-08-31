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
    isSystem?: boolean;
    schema?: string;
    table?: string;
    view?: string;
  };
}
