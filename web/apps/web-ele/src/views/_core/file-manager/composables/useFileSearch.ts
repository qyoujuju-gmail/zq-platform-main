import type { SystemFileManagerApi } from '#/api/core/file';

import { computed, onUnmounted, ref } from 'vue';

import { searchFiles } from '#/api/core/file';

export type SearchScope = 'all' | 'mine' | 'shared';
export type SearchSort =
  | 'name_asc'
  | 'relevance'
  | 'size_desc'
  | 'updated_desc';
export type SearchFileKind =
  | ''
  | 'archive'
  | 'audio'
  | 'code'
  | 'doc'
  | 'image'
  | 'other'
  | 'video';
export type SearchTypeFilter = '' | 'file' | 'folder';

const LOCATE_STORAGE_KEY = 'zq-file-manager-locate';

const VALID_SCOPES = new Set<SearchScope>(['all', 'mine', 'shared']);
const VALID_SORTS = new Set<SearchSort>([
  'relevance',
  'updated_desc',
  'name_asc',
  'size_desc',
]);
const VALID_KINDS = new Set<SearchFileKind>([
  'archive',
  'audio',
  'code',
  'doc',
  'image',
  'other',
  'video',
]);
const VALID_TYPES = new Set<SearchTypeFilter>(['file', 'folder']);

export interface FileLocateIntent {
  folderId: null | string;
  breadcrumbTrail: Array<{ id: null | string; name: string }>;
  /** mine → 我的文件；shared → 与我共享 */
  layoutView?: 'files' | 'shared';
  highlightId?: string;
}

export function saveLocateIntent(intent: FileLocateIntent) {
  try {
    sessionStorage.setItem(LOCATE_STORAGE_KEY, JSON.stringify(intent));
  } catch {
    // ignore
  }
}

export function consumeLocateIntent(): FileLocateIntent | null {
  try {
    const raw = sessionStorage.getItem(LOCATE_STORAGE_KEY);
    if (!raw) return null;
    sessionStorage.removeItem(LOCATE_STORAGE_KEY);
    return JSON.parse(raw) as FileLocateIntent;
  } catch {
    return null;
  }
}

export function useFileSearch() {
  const keyword = ref('');
  const scope = ref<SearchScope>('all');
  const sort = ref<SearchSort>('relevance');
  const fileKind = ref<SearchFileKind>('');
  const typeFilter = ref<SearchTypeFilter>('');

  const items = ref<SystemFileManagerApi.FileSearchResultItem[]>([]);
  const total = ref(0);
  const loading = ref(false);
  const loadingMore = ref(false);
  const page = ref(1);
  const pageSize = 20;
  let fetchSeq = 0;
  let debounceTimer: null | ReturnType<typeof setTimeout> = null;

  const noMore = computed(
    () => items.value.length >= total.value || total.value === 0,
  );

  const fetchSearch = async (reset = true) => {
    const q = keyword.value.trim();
    if (!q) {
      items.value = [];
      total.value = 0;
      page.value = 1;
      loading.value = false;
      loadingMore.value = false;
      return;
    }

    const seq = ++fetchSeq;
    if (reset) {
      loading.value = true;
      page.value = 1;
    } else {
      loadingMore.value = true;
    }

    try {
      const res = await searchFiles({
        q,
        scope: scope.value,
        sort: sort.value,
        fileKind: fileKind.value || undefined,
        type: typeFilter.value || undefined,
        page: page.value,
        pageSize,
      });
      if (seq !== fetchSeq) return;
      const list = (res as any)?.items ?? res ?? [];
      const count = Number((res as any)?.total ?? list.length) || 0;
      if (reset) {
        items.value = list;
      } else {
        items.value = [...items.value, ...list];
      }
      total.value = count;
    } catch (error) {
      if (seq !== fetchSeq) return;
      console.error(error);
      if (reset) {
        items.value = [];
        total.value = 0;
      } else {
        page.value = Math.max(1, page.value - 1);
      }
    } finally {
      if (seq === fetchSeq) {
        loading.value = false;
        loadingMore.value = false;
      }
    }
  };

  const scheduleSearch = () => {
    if (debounceTimer) clearTimeout(debounceTimer);
    debounceTimer = setTimeout(() => {
      void fetchSearch(true);
    }, 300);
  };

  const loadMore = async () => {
    if (noMore.value || loading.value || loadingMore.value) return;
    const prevLen = items.value.length;
    page.value += 1;
    await fetchSearch(false);
    if (items.value.length === prevLen) {
      total.value = prevLen;
    }
  };

  const setKeyword = (value: string) => {
    keyword.value = value;
    scheduleSearch();
  };

  const setScope = (value: SearchScope) => {
    scope.value = VALID_SCOPES.has(value) ? value : 'all';
    scheduleSearch();
  };

  const setSort = (value: SearchSort) => {
    sort.value = VALID_SORTS.has(value) ? value : 'relevance';
    scheduleSearch();
  };

  const setFileKind = (value: SearchFileKind) => {
    fileKind.value = value && VALID_KINDS.has(value) ? value : '';
    scheduleSearch();
  };

  const setTypeFilter = (value: SearchTypeFilter) => {
    typeFilter.value = value && VALID_TYPES.has(value) ? value : '';
    scheduleSearch();
  };

  const reset = (initialKeyword = '') => {
    if (debounceTimer) clearTimeout(debounceTimer);
    keyword.value = initialKeyword;
    scope.value = 'all';
    sort.value = 'relevance';
    fileKind.value = '';
    typeFilter.value = '';
    items.value = [];
    total.value = 0;
    page.value = 1;
    loading.value = false;
    loadingMore.value = false;
    if (initialKeyword.trim()) {
      void fetchSearch(true);
    }
  };

  onUnmounted(() => {
    if (debounceTimer) clearTimeout(debounceTimer);
  });

  return {
    keyword,
    scope,
    sort,
    fileKind,
    typeFilter,
    items,
    total,
    loading,
    loadingMore,
    noMore,
    setKeyword,
    setScope,
    setSort,
    setFileKind,
    setTypeFilter,
    fetchSearch,
    loadMore,
    reset,
  };
}
