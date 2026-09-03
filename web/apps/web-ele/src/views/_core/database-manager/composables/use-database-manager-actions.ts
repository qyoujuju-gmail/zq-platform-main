import type { InjectionKey } from 'vue';

import { inject, provide } from 'vue';

import type { TreeNode } from '../types';

export type DangerousActionType =
  | 'dropDatabase'
  | 'dropSchema'
  | 'dropTable'
  | 'renameDatabase'
  | 'renameSchema';

export interface DatabaseManagerActions {
  canWrite: (node: TreeNode) => boolean;
  copyName: (name: string) => void;
  navigateToObject: (
    meta: Partial<NonNullable<TreeNode['meta']>>,
    type: TreeNode['type'],
    label: string,
  ) => Promise<void>;
  openCreateDatabase: (node: TreeNode) => void;
  openCreateSchema: (node: TreeNode) => void;
  openCreateTable: (node: TreeNode) => void;
  openDesignTable: (node: TreeNode) => void;
  openDangerousAction: (node: TreeNode, action: DangerousActionType) => void;
  refreshNode: (node: TreeNode) => Promise<void>;
  renameDatabase: (node: TreeNode) => void;
  renameSchema: (node: TreeNode) => void;
  switchTab: (tabName: string) => void;
}

export const DATABASE_MANAGER_ACTIONS_KEY: InjectionKey<DatabaseManagerActions> =
  Symbol('databaseManagerActions');

export function provideDatabaseManagerActions(actions: DatabaseManagerActions) {
  provide(DATABASE_MANAGER_ACTIONS_KEY, actions);
}

export function useDatabaseManagerActions(): DatabaseManagerActions {
  const actions = inject(DATABASE_MANAGER_ACTIONS_KEY);
  if (!actions) {
    throw new Error(
      'useDatabaseManagerActions must be used within DatabaseManagerWorkspace',
    );
  }
  return actions;
}
