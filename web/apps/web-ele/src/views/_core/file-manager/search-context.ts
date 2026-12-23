/** 文件管理全局搜索弹窗上下文 */
export const FILE_GLOBAL_SEARCH_KEY = Symbol('file-global-search');

export interface FileGlobalSearchContext {
  openGlobalSearch: (preset?: string) => void;
}
