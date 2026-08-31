import type { Column } from 'element-plus';

import type { VbenFormSchema } from '#/adapter/form';

import { $t } from '@vben/locales';

export function getStatusOptions() {
  return [
    { type: 'danger', label: $t('operationLog.statusFailed'), value: 0 },
    { type: 'success', label: $t('operationLog.statusSuccess'), value: 1 },
  ];
}

export function getModuleOptions() {
  return [
    { label: $t('operationLog.moduleCore'), value: 'core' },
    { label: $t('operationLog.moduleOnlineDev'), value: 'online_dev' },
    { label: $t('operationLog.moduleAi'), value: 'ai' },
    { label: $t('operationLog.moduleSmartTable'), value: 'smart-table' },
    { label: $t('operationLog.moduleScheduler'), value: 'scheduler' },
    { label: $t('operationLog.moduleOther'), value: 'other' },
  ];
}

export function getBusinessTypeOptions() {
  return [
    { type: 'info', label: $t('operationLog.businessTypeQuery'), value: 'query' },
    { type: 'success', label: $t('operationLog.businessTypeCreate'), value: 'create' },
    { type: 'warning', label: $t('operationLog.businessTypeUpdate'), value: 'update' },
    { type: 'danger', label: $t('operationLog.businessTypeDelete'), value: 'delete' },
    { type: 'primary', label: $t('operationLog.businessTypeExport'), value: 'export' },
    { type: 'primary', label: $t('operationLog.businessTypeImport'), value: 'import' },
    { type: 'info', label: $t('operationLog.businessTypeOther'), value: 'other' },
  ];
}

export function getMethodOptions() {
  return [
    { label: 'GET', value: 'GET' },
    { label: 'POST', value: 'POST' },
    { label: 'PUT', value: 'PUT' },
    { label: 'PATCH', value: 'PATCH' },
    { label: 'DELETE', value: 'DELETE' },
  ];
}

export function useSearchFormSchema(): VbenFormSchema[] {
  return [
    {
      component: 'Input',
      fieldName: 'operatorName',
      label: $t('operationLog.operatorName'),
      componentProps: {
        placeholder: $t('operationLog.searchPlaceholder', [
          $t('operationLog.operatorName'),
        ]),
      },
    },
    {
      component: 'Select',
      fieldName: 'module',
      label: $t('operationLog.module'),
      componentProps: {
        placeholder: $t('operationLog.selectModule'),
        options: getModuleOptions(),
        clearable: true,
      },
    },
    {
      component: 'Select',
      fieldName: 'businessType',
      label: $t('operationLog.businessType'),
      componentProps: {
        placeholder: $t('operationLog.selectBusinessType'),
        options: getBusinessTypeOptions(),
        clearable: true,
      },
    },
    {
      component: 'Select',
      fieldName: 'status',
      label: $t('operationLog.status'),
      componentProps: {
        placeholder: $t('operationLog.selectStatus'),
        options: getStatusOptions(),
        clearable: true,
      },
    },
    {
      component: 'Select',
      fieldName: 'method',
      label: $t('operationLog.method'),
      componentProps: {
        placeholder: $t('operationLog.selectMethod'),
        options: getMethodOptions(),
        clearable: true,
      },
    },
    {
      component: 'Input',
      fieldName: 'keyword',
      label: $t('operationLog.keyword'),
      componentProps: {
        placeholder: $t('operationLog.searchPlaceholder', [
          $t('operationLog.keyword'),
        ]),
      },
    },
    {
      component: 'Input',
      fieldName: 'clientIp',
      label: $t('operationLog.clientIp'),
      componentProps: {
        placeholder: $t('operationLog.searchPlaceholder', [
          $t('operationLog.clientIp'),
        ]),
      },
    },
  ];
}

export function useZqTableColumns(): Column[] {
  return [
    {
      key: 'operator_name',
      dataKey: 'operator_name',
      title: $t('operationLog.operatorName'),
      width: 120,
      fixed: true,
    },
    {
      key: 'module',
      title: $t('operationLog.module'),
      width: 110,
      align: 'center' as const,
      slots: { default: 'cell-module' },
    },
    {
      key: 'title',
      dataKey: 'title',
      title: $t('operationLog.titleField'),
      width: 160,
    },
    {
      key: 'business_type',
      title: $t('operationLog.businessType'),
      width: 100,
      align: 'center' as const,
      slots: { default: 'cell-business_type' },
    },
    {
      key: 'method',
      dataKey: 'method',
      title: $t('operationLog.method'),
      width: 90,
      align: 'center' as const,
    },
    {
      key: 'status',
      title: $t('operationLog.status'),
      width: 90,
      align: 'center' as const,
      slots: { default: 'cell-status' },
    },
    {
      key: 'cost_time',
      dataKey: 'cost_time',
      title: $t('operationLog.costTimeMs'),
      width: 100,
      align: 'center' as const,
    },
    {
      key: 'client_ip',
      dataKey: 'client_ip',
      title: $t('operationLog.clientIp'),
      width: 140,
    },
    {
      key: 'request_url',
      dataKey: 'request_url',
      title: $t('operationLog.requestUrl'),
      width: 260,
      hidden: true,
    },
    {
      key: 'sys_create_datetime',
      dataKey: 'sys_create_datetime',
      title: $t('operationLog.operationTime'),
      width: 180,
    },
    {
      key: 'actions',
      title: $t('operationLog.operation'),
      width: 150,
      fixed: 'right',
      align: 'center' as const,
      slots: { default: 'cell-actions' },
    },
  ];
}
