import type { Column } from 'element-plus';

import type { VbenFormSchema } from '#/adapter/form';

import { $t } from '@vben/locales';

/**
 * 获取登录状态选项
 */
export function getStatusOptions() {
  return [
    { type: 'danger', label: $t('loginLog.statusFailed'), value: 0 },
    { type: 'success', label: $t('loginLog.statusSuccess'), value: 1 },
  ];
}

/**
 * 获取失败原因选项
 */
export function getFailureReasonOptions() {
  return [
    { label: $t('loginLog.failureReasonUnknown'), value: 0 },
    { label: $t('loginLog.failureReasonUserNotExist'), value: 1 },
    { label: $t('loginLog.failureReasonPasswordError'), value: 2 },
    { label: $t('loginLog.failureReasonUserDisabled'), value: 3 },
    { label: $t('loginLog.failureReasonUserLocked'), value: 4 },
    { label: $t('loginLog.failureReasonUserInactive'), value: 5 },
    { label: $t('loginLog.failureReasonAccountAbnormal'), value: 6 },
    { label: $t('loginLog.failureReasonOther'), value: 7 },
  ];
}

/**
 * 获取设备类型选项
 */
export function getDeviceTypeOptions() {
  return [
    { label: $t('loginLog.deviceTypeDesktop'), value: 'desktop' },
    { label: $t('loginLog.deviceTypeMobile'), value: 'mobile' },
    { label: $t('loginLog.deviceTypeTablet'), value: 'tablet' },
    { label: $t('loginLog.deviceTypeOther'), value: 'other' },
  ];
}

/**
 * 获取登录方式选项
 */
export function getLoginTypeOptions() {
  return [
    { label: $t('loginLog.loginTypePassword'), value: 'password', type: 'info' },
    { label: $t('loginLog.loginTypeSms'), value: 'sms', type: 'info' },
    { label: $t('loginLog.loginTypeCode'), value: 'code', type: 'info' },
    { label: $t('loginLog.loginTypeQrcode'), value: 'qrcode', type: 'info' },
    { label: $t('loginLog.loginTypeGitee'), value: 'gitee', type: 'success' },
    { label: $t('loginLog.loginTypeGithub'), value: 'github', type: 'success' },
    { label: $t('loginLog.loginTypeQq'), value: 'qq', type: 'success' },
    { label: $t('loginLog.loginTypeGoogle'), value: 'google', type: 'success' },
    { label: $t('loginLog.loginTypeWechat'), value: 'wechat', type: 'success' },
    {
      label: $t('loginLog.loginTypeMicrosoft'),
      value: 'microsoft',
      type: 'success',
    },
    {
      label: $t('loginLog.loginTypeDingtalk'),
      value: 'dingtalk',
      type: 'success',
    },
    { label: $t('loginLog.loginTypeFeishu'), value: 'feishu', type: 'success' },
  ];
}

/**
 * 获取搜索表单的字段配置
 */
export function useSearchFormSchema(): VbenFormSchema[] {
  return [
    {
      component: 'Input',
      fieldName: 'username',
      label: $t('loginLog.username'),
      componentProps: {
        placeholder: $t('loginLog.searchPlaceholder', [
          $t('loginLog.username'),
        ]),
      },
    },
    {
      component: 'Select',
      fieldName: 'status',
      label: $t('loginLog.status'),
      componentProps: {
        placeholder: $t('loginLog.selectStatus'),
        options: getStatusOptions(),
        clearable: true,
      },
    },
    {
      component: 'Select',
      fieldName: 'login_type',
      label: $t('loginLog.loginType'),
      componentProps: {
        placeholder: $t('loginLog.selectLoginType'),
        options: getLoginTypeOptions(),
        clearable: true,
      },
    },
  ];
}

/**
 * 获取 ZqTable 表格列配置
 */
export function useZqTableColumns(): Column[] {
  return [
    {
      key: 'username',
      dataKey: 'username',
      title: $t('loginLog.username'),
      width: 120,
      fixed: true,
    },
    {
      key: 'status',
      title: $t('loginLog.status'),
      width: 100,
      align: 'center' as const,
      slots: { default: 'cell-status' },
    },
    {
      key: 'login_type',
      title: $t('loginLog.loginType'),
      width: 120,
      align: 'center' as const,
      slots: { default: 'cell-login_type' },
    },
    {
      key: 'login_ip',
      dataKey: 'login_ip',
      title: $t('loginLog.loginIp'),
      width: 140,
    },
    {
      key: 'ip_location',
      dataKey: 'ip_location',
      title: $t('loginLog.ipLocation'),
      width: 150,
    },
    {
      key: 'failure_reason',
      title: $t('loginLog.failureReason'),
      width: 120,
      align: 'center' as const,
      hidden: true,
      slots: { default: 'cell-failure_reason' },
    },
    {
      key: 'failure_message',
      dataKey: 'failure_message',
      title: $t('loginLog.failureMessage'),
      width: 180,
      hidden: true,
    },
    {
      key: 'browser_type',
      dataKey: 'browser_type',
      title: $t('loginLog.browserType'),
      width: 120,
    },
    {
      key: 'os_type',
      dataKey: 'os_type',
      title: $t('loginLog.osType'),
      width: 120,
    },
    {
      key: 'device_type',
      title: $t('loginLog.deviceType'),
      width: 100,
      align: 'center' as const,
      slots: { default: 'cell-device_type' },
    },
    {
      key: 'duration',
      dataKey: 'duration',
      title: $t('loginLog.durationSeconds'),
      width: 120,
      hidden: true,
    },
    {
      key: 'remark',
      dataKey: 'remark',
      title: $t('loginLog.remark'),
      width: 150,
      hidden: true,
    },
    {
      key: 'sys_create_datetime',
      dataKey: 'sys_create_datetime',
      title: $t('loginLog.loginTime'),
      width: 180,
    },
    {
      key: 'actions',
      title: $t('loginLog.operation'),
      width: 150,
      fixed: 'right',
      align: 'center' as const,
      slots: { default: 'cell-actions' },
    },
  ];
}
