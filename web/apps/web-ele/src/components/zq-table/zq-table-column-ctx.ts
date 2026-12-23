import type { InjectionKey, Slots } from 'vue';

import type { Component } from 'vue';

export interface ZqTableColumnContext {
  slots: Slots;
  VNodeRenderer: Component;
  setFilterIconRef: (prop: string, el: any) => void;
  hasActiveFilter: (prop: string) => boolean;
  handleFilterIconClick: (prop: string, col?: any) => void;
  filterPopoverVisible: Record<string, boolean>;
  filterIconRefs: Record<string, any>;
  activeFilterComponentType: null | string;
  isDialogFilterComponent: (componentType: string) => boolean;
  isDateTimeComponent: (componentType: string) => boolean;
  isCascaderComponent: (componentType: string) => boolean;
  tempFilterValues: any[];
  tempDateRangeFilter: [string, string] | null;
  tempDateFilter: null | string;
  tempCascaderFilter: any;
  activeFilterQueryType: 'eq' | 'range';
  activeFilterShowTime: boolean;
  filterOptions: { count?: number; label: string; value: any }[];
  filterLoading: boolean;
  filterHasMore: boolean;
  filterSearch: string;
  dateShortcuts: any[];
  handleSelectorFilterChange: (value: any) => void;
  clearColumnFilter: (prop: string) => void;
  closeFilterPopover: () => void;
  confirmFilter: () => void;
  confirmDateFilter: () => void;
  confirmCascaderFilter: () => void;
  onFilterSearchInput: (value: string) => void;
  toggleSelectAll: (prop: string) => void;
  toggleFilterValue: (value: any) => void;
  loadMoreFilterOptions: () => void;
  renderCellSlot: (name: string, params: Record<string, any>) => any;
}

export const ZQ_TABLE_COLUMN_CTX: InjectionKey<ZqTableColumnContext> = Symbol(
  'zqTableColumnCtx',
);
