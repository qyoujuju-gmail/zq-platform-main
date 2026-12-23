<script lang="ts" setup>
import { ZqDialog } from '#/components/zq-dialog';
import type {
  FormMetaListItem,
  FormPublishedView,
} from '#/api/online-dev/form-manager';

import { onMounted, reactive, ref } from 'vue';
import { useRouter } from 'vue-router';

import { Page } from '@vben/common-ui';
import {
  CheckCircle,
  CheckSquare,
  CirclePlus,
  Code,
  Copy,
  Download,
  Edit,
  ExternalLink,
  Eye,
  FileText,
  IconifyIcon,
  Home,
  MoreVertical,
  Play,
  Settings,
  Square,
  Trash2,
  Upload,
  X,
  XCircle,
} from '@vben/icons';
import { $t } from '@vben/locales';

import {
  ElButton,
  ElCard,
  ElDropdown,
  ElDropdownItem,
  ElDropdownMenu,
  ElEmpty,
  ElForm,
  ElFormItem,
  ElInput,
  ElMessage,
  ElMessageBox,
  ElOption,
  ElPagination,
  ElProgress,
  ElScrollbar,
  ElSelect,
  ElSwitch,
  ElTag,
  ElTooltip,
} from 'element-plus';

import {
  copyFormApi,
  createFormApi,
  deleteFormApi,
  exportFormConfigApi,
  getFormDetailApi,
  getFormListApi,
  unpublishFormApi,
  updateFormApi,
} from '#/api/online-dev/form-manager';
import {
  getPreferencesConfigApi,
  updatePreferencesConfigApi,
} from '#/api/core/ui-config';
import GradientColorPicker from '#/components/dashboard-design/components/GradientColorPicker.vue';

import { ZqIconPicker } from '#/components/zq-form/zq-icon-picker';
import { useAppContextStore } from '#/store/app-context';
import { copyTextToClipboard } from '#/utils/copy-to-clipboard';
import { FORM_VIEW_REGISTRY } from '#/views/online-dev/form-manager/views/registry';
import {
  formViewMenuPath,
  getPublishedViewRecords,
  normalizeViewsConfig,
} from '#/views/online-dev/form-manager/views/views-config';
import { formPublicSharePath } from '#/views/online-dev/form-manager/views/types';
import { WORKFLOW_ICONS } from '#/constants/workflow-icons';

import ApiInfoDialog from './modules/api-info-dialog.vue';
import ImportDialog from './modules/import-dialog.vue';
import PreviewDialog from './modules/preview-dialog.vue';
import PublishDialog from './modules/publish-dialog.vue';

defineOptions({ name: 'FormManager' });

const router = useRouter();
const appContextStore = useAppContextStore();

// 搜索关键词
const searchKeyword = ref('');

// 列表数据
const loading = ref(false);
const formList = ref<FormMetaListItem[]>([]);

// 分页
const pagination = reactive({
  current: 1,
  pageSize: 36,
  total: 0,
});

// 弹窗状态
const dialogVisible = ref(false);
const dialogTitle = ref('');
const isEditMode = ref(false);
const formLoading = ref(false);
const formRef = ref();
const showPublishDialog = ref(false);
const publishingForm = ref<FormMetaListItem | null>(null);
const showPreviewDialog = ref(false);
const previewingFormId = ref<null | string>(null);
const showApiInfoDialog = ref(false);
const apiInfoForm = ref<FormMetaListItem | null>(null);
const showSetHomeDialog = ref(false);
const setHomeForm = ref<FormMetaListItem | null>(null);
const setHomeView = ref<FormPublishedView | null>(null);
const setHomeLoading = ref(false);
const showImportDialog = ref(false);
const selectMode = ref(false);
const selectedIds = ref<Set<string>>(new Set());
const showExportDialog = ref(false);
const exportLoading = ref(false);
const exportResults = ref<Array<{ name: string; code: string; success: boolean; error?: string }>>([]);
const exportTotal = ref(0);

// 预设渐变色选项（与流程管理一致）
const presetGradients = [
  { label: '主题蓝渐变', value: 'linear-gradient(135deg, #007aff 0%, #00d4ff 100%)' },
  { label: '绿色渐变', value: 'linear-gradient(135deg, #11998e 0%, #38ef7d 100%)' },
  { label: '粉紫渐变', value: 'linear-gradient(135deg, #f093fb 0%, #f5576c 100%)' },
  { label: '天蓝渐变', value: 'linear-gradient(135deg, #4facfe 0%, #00f2fe 100%)' },
  { label: '橙黄渐变', value: 'linear-gradient(135deg, #fa709a 0%, #fee140 100%)' },
  { label: '深蓝渐变', value: 'linear-gradient(135deg, #1e3c72 0%, #2a5298 100%)' },
  { label: '金红渐变', value: 'linear-gradient(135deg, #f5af19 0%, #f12711 100%)' },
  { label: '紫粉渐变', value: 'linear-gradient(135deg, #a18cd1 0%, #fbc2eb 100%)' },
];

// 基础信息表单
const basicForm = reactive({
  id: '',
  name: '',
  code: '',
  form_type: 'normal' as 'normal' | 'workflow',
  sort: 0,
  description: '',
  show_in_mobile: false,
  globally_visible: false,
  icon: '',
  icon_bg_color: '',
});

// 获取列表
async function fetchList() {
  loading.value = true;
  try {
    const res = await getFormListApi({
      page: pagination.current,
      pageSize: pagination.pageSize,
      applicationId: appContextStore.currentApp?.id,
      name: searchKeyword.value || undefined,
    });
    formList.value = res.items;
    pagination.total = res.total;
  } catch (error) {
    console.error('获取表单列表失败:', error);
  } finally {
    loading.value = false;
  }
}

// 搜索
function handleSearch() {
  pagination.current = 1;
  fetchList();
}

// 分页变化
function handlePageChange(page: number) {
  pagination.current = page;
  fetchList();
}

// 每页条数变化
function handleSizeChange(size: number) {
  pagination.pageSize = size;
  pagination.current = 1;
  fetchList();
}

// 创建表单 - 只显示基础信息弹窗
function handleCreate() {
  isEditMode.value = false;
  basicForm.id = '';
  basicForm.name = '';
  basicForm.code = '';
  basicForm.form_type = 'normal';
  basicForm.sort = 0;
  basicForm.description = '';
  basicForm.show_in_mobile = false;
  basicForm.globally_visible = false;
  basicForm.icon = '';
  basicForm.icon_bg_color = '';
  dialogTitle.value = $t('form-manager.editor.create');
  dialogVisible.value = true;
}

// 编辑基础信息
async function handleEditInfo(item: FormMetaListItem) {
  isEditMode.value = true;
  basicForm.id = item.id;
  basicForm.name = item.name;
  basicForm.code = item.code;
  basicForm.form_type = item.form_type || 'normal';
  basicForm.sort = item.sort || 0;
  basicForm.description = item.description || '';
  basicForm.show_in_mobile = item.show_in_mobile || false;
  basicForm.globally_visible = item.globally_visible || false;
  basicForm.icon = item.icon || '';
  basicForm.icon_bg_color = item.icon_bg_color || '';
  dialogTitle.value = $t('form-manager.editor.edit');
  dialogVisible.value = true;
}

// 进入设计页面
function handleDesign(item: FormMetaListItem) {
  router.push(
    appContextStore.getContextPath(
      `/online-dev/form-manager/editor/${item.id}`,
    ),
  );
}

// 确认创建/编辑基础信息
async function handleConfirm() {
  if (!formRef.value) return;
  await formRef.value.validate(async (valid: boolean) => {
    if (valid) {
      formLoading.value = true;
      try {
        if (isEditMode.value) {
          await updateFormApi(basicForm.id, {
            name: basicForm.name,
            form_type: basicForm.form_type,
            description: basicForm.description,
            sort: basicForm.sort,
            show_in_mobile: basicForm.show_in_mobile,
            globally_visible: basicForm.globally_visible,
            icon: basicForm.icon,
            icon_bg_color: basicForm.icon_bg_color,
          });
          ElMessage.success($t('form-manager.saveSuccess'));
          dialogVisible.value = false;
          fetchList();
        } else {
          const res = await createFormApi({
            application_id: appContextStore.currentApp?.id,
            name: basicForm.name,
            code: basicForm.code,
            form_type: basicForm.form_type,
            description: basicForm.description,
            sort: basicForm.sort,
            show_in_mobile: basicForm.show_in_mobile,
            globally_visible: basicForm.globally_visible,
            icon: basicForm.icon,
            icon_bg_color: basicForm.icon_bg_color,
            db_config: 'default',
            main_table: '',
          });
          ElMessage.success($t('form-manager.editor.createSuccess'));
          dialogVisible.value = false;
          fetchList();
          // 创建后直接跳转设计页面
          router.push(
            appContextStore.getContextPath(
              `/online-dev/form-manager/editor/${res.id}`,
            ),
          );
        }
      } catch {
        // error handled by request interceptor
      } finally {
        formLoading.value = false;
      }
    }
  });
}

// 预览表单
function handlePreview(item: FormMetaListItem) {
  previewingFormId.value = item.id;
  showPreviewDialog.value = true;
}

// 删除表单
async function handleDelete(item: FormMetaListItem) {
  try {
    await ElMessageBox.confirm(
      $t('form-manager.deleteConfirmMessage', { name: item.name }),
      $t('form-manager.deleteConfirmTitle'),
      { type: 'warning', dangerouslyUseHTMLString: true },
    );
    await deleteFormApi(item.id);
    ElMessage.success($t('form-manager.deleteSuccess', { name: item.name }));
    fetchList();
  } catch {
    // 用户取消
  }
}

// 发布表单
function handlePublish(item: FormMetaListItem) {
  publishingForm.value = item;
  showPublishDialog.value = true;
}

// 发布成功回调
function handlePublished() {
  fetchList();
}

// 停用表单
async function handleUnpublish(item: FormMetaListItem) {
  try {
    const detail = await getFormDetailApi(item.id);
    const viewsConfig = normalizeViewsConfig(
      detail.views_config,
      detail.list_config,
    );
    const publishedRecords = getPublishedViewRecords(
      viewsConfig,
      detail.list_config,
      detail.status,
    );

    let viewsHtml = '';
    if (publishedRecords.length > 0) {
      const rows = publishedRecords
        .map((record) => {
          const view = viewsConfig.views.find((v) => v.id === record.view_id);
          const viewName = view?.name || record.view_id;
          const viewType = view?.type || record.view_type || 'list';
          const typeLabel = $t(
            FORM_VIEW_REGISTRY[viewType as keyof typeof FORM_VIEW_REGISTRY]?.labelKey ||
              FORM_VIEW_REGISTRY.list.labelKey,
          );
          const menuPath =
            record.menu_path || formViewMenuPath(item.code, record.view_id);
          const menuName = view?.publish?.menu_name || viewName;
          return `<li style="margin-bottom:8px;"><strong>${viewName}</strong>（${typeLabel}）<br/><span style="color:var(--el-text-color-secondary);font-size:12px;">${$t('form-manager.publishDialog.menuName')}：${menuName}</span><br/><span style="font-family:monospace;font-size:12px;color:var(--el-text-color-secondary);">${menuPath}</span></li>`;
        })
        .join('');
      viewsHtml = `<ul style="margin:12px 0;padding-left:20px;">${rows}</ul>`;
    } else {
      viewsHtml = `<p style="margin:12px 0;color:var(--el-text-color-secondary);">${$t('form-manager.unpublishNoViews')}</p>`;
    }

    const message = `${$t('form-manager.unpublishConfirmIntro')}<br/><br/>${$t('form-manager.unpublishAllViewsWarning')}${viewsHtml}<br/>${$t('form-manager.unpublishConfirmFooter')}`;

    await ElMessageBox.confirm(message, $t('form-manager.unpublishConfirmTitle'), {
      type: 'warning',
      dangerouslyUseHTMLString: true,
    });
    await unpublishFormApi(item.id);
    ElMessage.success($t('form-manager.unpublishSuccess', { name: item.name }));
    fetchList();
  } catch {
    // 用户取消或请求失败
  }
}

// 复制表单
async function handleCopy(item: FormMetaListItem) {
  try {
    const { value: newCode } = await ElMessageBox.prompt(
      $t('form-manager.copyCodePlaceholder'),
      $t('form-manager.copyTitle'),
      {
        inputPattern: /^[\w-]+$/,
        inputErrorMessage: $t('form-manager.copyCodeRule'),
        inputValue: `${item.code}_copy`,
      },
    );
    await copyFormApi(
      item.id,
      newCode,
      `${item.name} (${$t('form-manager.copy')})`,
    );
    ElMessage.success($t('form-manager.copySuccess'));
    fetchList();
  } catch {
    // 用户取消
  }
}

// 访问表单：解析出目标视图的运行时路径（带应用前缀）
function buildViewVisitPath(
  item: FormMetaListItem,
  view: FormPublishedView,
): string {
  const basePath = view.menu_path || formViewMenuPath(item.code, view.view_id);
  const code = item.application_code || appContextStore.appCode;
  return code ? `/app/${code}${basePath}` : basePath;
}

function openViewInNewTab(item: FormMetaListItem, view: FormPublishedView) {
  const routeData = router.resolve(buildViewVisitPath(item, view));
  window.open(routeData.href, '_blank');
}

// 访问表单（单视图直达；多视图由二级菜单指定视图）
function handleVisit(item: FormMetaListItem) {
  const views = item.published_views || [];
  if (views.length === 0) {
    ElMessage.warning($t('form-manager.noPublishedViews'));
    return;
  }
  openViewInNewTab(item, views[0]);
}

function handleVisitView(item: FormMetaListItem, viewId: string) {
  const view = (item.published_views || []).find((v) => v.view_id === viewId);
  if (view) {
    openViewInNewTab(item, view);
  }
}

function getPublicShareViews(item: FormMetaListItem): FormPublishedView[] {
  const fromPublic = item.public_share_views || [];
  if (fromPublic.length > 0) {
    return fromPublic.filter((view) => !!view.share_token);
  }
  // 兼容旧接口：回退到已发布菜单视图中的公开项
  return (item.published_views || []).filter(
    (view) =>
      view.view_type === 'form' &&
      view.access_mode === 'public' &&
      !!view.share_token,
  );
}

function buildPublicShareUrl(view: FormPublishedView): string {
  if (!view.share_token) return '';
  return `${window.location.origin}${formPublicSharePath(view.share_token)}`;
}

async function copyPublicShareLink(view: FormPublishedView) {
  const url = buildPublicShareUrl(view);
  if (!url) {
    ElMessage.warning($t('form-manager.views.publish.noPublicShare'));
    return;
  }
  if (view.share_expired) {
    ElMessage.warning($t('form-manager.views.formDesigner.shareLinkExpired'));
    return;
  }
  const copied = await copyTextToClipboard(url);
  if (copied) {
    ElMessage.success($t('form-manager.views.formDesigner.shareLinkCopied'));
    return;
  }
  ElMessage.error($t('form-manager.views.formDesigner.shareLinkCopyFailed'));
}

async function handleCopyPublicShare(item: FormMetaListItem) {
  const views = getPublicShareViews(item).filter((view) => !view.share_expired);
  if (views.length === 0) {
    ElMessage.warning($t('form-manager.views.formDesigner.shareLinkExpired'));
    return;
  }
  await copyPublicShareLink(views[0]!);
}

async function handleCopyPublicShareView(
  item: FormMetaListItem,
  viewId: string,
) {
  const view = getPublicShareViews(item).find((v) => v.view_id === viewId);
  if (!view) {
    ElMessage.warning($t('form-manager.views.publish.noPublicShare'));
    return;
  }
  await copyPublicShareLink(view);
}

// 视图类型对应图标（二级菜单展示）
function getPublicShareViewLabel(view: FormPublishedView): string {
  if (view.share_expired) {
    return `${view.name} (${$t('form-manager.views.formDesigner.shareExpiredBadge')})`;
  }
  return view.name;
}

function getViewIcon(viewType?: string): string {
  const key = (viewType || 'list') as keyof typeof FORM_VIEW_REGISTRY;
  return (FORM_VIEW_REGISTRY[key] || FORM_VIEW_REGISTRY.list).icon;
}

// 查看 API 信息
function handleApiInfo(item: FormMetaListItem) {
  apiInfoForm.value = item;
  showApiInfoDialog.value = true;
}

// 设为首页（单视图直接；多视图由二级菜单指定视图）
function handleSetHome(item: FormMetaListItem) {
  const views = item.published_views || [];
  if (views.length === 0) {
    ElMessage.warning($t('form-manager.noPublishedViews'));
    return;
  }
  setHomeForm.value = item;
  setHomeView.value = views[0];
  showSetHomeDialog.value = true;
}

function handleSetHomeView(item: FormMetaListItem, viewId: string) {
  const view = (item.published_views || []).find((v) => v.view_id === viewId);
  if (!view) return;
  setHomeForm.value = item;
  setHomeView.value = view;
  showSetHomeDialog.value = true;
}

function getSetHomePath(item: FormMetaListItem): string {
  const view = setHomeView.value;
  const basePath = view
    ? view.menu_path || formViewMenuPath(item.code, view.view_id)
    : `/form-render/${item.code}`;
  const code = item.application_code || appContextStore.appCode;
  return code ? `/app/${code}${basePath}` : basePath;
}

async function confirmSetHome() {
  if (!setHomeForm.value) return;
  setHomeLoading.value = true;
  try {
    const fullPath = getSetHomePath(setHomeForm.value);
    const applicationId =
      setHomeForm.value.application_id || appContextStore.currentApp?.id;
    const currentConfig =
      (await getPreferencesConfigApi(applicationId)) ?? {};
    const newConfig = {
      ...currentConfig,
      app: {
        ...currentConfig.app,
        defaultHomePath: fullPath,
      },
    };
    await updatePreferencesConfigApi(newConfig, applicationId);
    ElMessage.success($t('form-manager.setHomeSuccess'));
    showSetHomeDialog.value = false;
  } catch {
    ElMessage.error($t('form-manager.setHomeFailed'));
  } finally {
    setHomeLoading.value = false;
  }
}

async function handleExport(item: FormMetaListItem) {
  try {
    const blob = await exportFormConfigApi(item.id);
    downloadBlob(blob, `${item.code}.json`);
    ElMessage.success($t('form-manager.importExport.exportSuccess'));
  } catch {
    ElMessage.error($t('form-manager.importExport.exportFailed'));
  }
}

// 切换选择模式
function toggleSelectMode() {
  selectMode.value = !selectMode.value;
  if (!selectMode.value) {
    selectedIds.value.clear();
  }
}

// 切换选中项
function toggleSelect(id: string) {
  if (selectedIds.value.has(id)) {
    selectedIds.value.delete(id);
  } else {
    selectedIds.value.add(id);
  }
}

function downloadBlob(blob: Blob, filename: string) {
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  document.body.append(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
}

async function handleBatchExport() {
  if (selectedIds.value.size === 0) {
    ElMessage.warning($t('form-manager.importExport.noSelection'));
    return;
  }

  const ids = [...selectedIds.value];
  const selectedForms = formList.value.filter((f) => ids.includes(f.id));
  exportResults.value = [];
  exportTotal.value = selectedForms.length;
  exportLoading.value = true;
  showExportDialog.value = true;

  for (const form of selectedForms) {
    try {
      const blob = await exportFormConfigApi(form.id);
      downloadBlob(blob, `${form.code}.json`);
      exportResults.value.push({ name: form.name, code: form.code, success: true });
    } catch {
      exportResults.value.push({
        name: form.name,
        code: form.code,
        success: false,
        error: $t('form-manager.importExport.exportFailed'),
      });
    }
  }

  exportLoading.value = false;
  selectMode.value = false;
  selectedIds.value.clear();
}

// 处理更多菜单命令
function handleCommand(command: string, form: FormMetaListItem) {
  switch (command) {
    case 'visit': {
      handleVisit(form);
      break;
    }
    case 'copyPublicShare': {
      void handleCopyPublicShare(form);
      break;
    }
    case 'copy': {
      handleCopy(form);
      break;
    }
    case 'edit': {
      handleEditInfo(form);
      break;
    }
    case 'preview': {
      handlePreview(form);
      break;
    }
    case 'publish':
    case 'managePublish': {
      handlePublish(form);
      break;
    }
    case 'unpublish': {
      handleUnpublish(form);
      break;
    }
    case 'api': {
      handleApiInfo(form);
      break;
    }
    case 'export': {
      handleExport(form);
      break;
    }
    case 'setHome': {
      handleSetHome(form);
      break;
    }
  }
}

// 获取状态标签类型
function getStatusType(status: string) {
  return status === 'published' ? 'success' : 'info';
}

// 获取状态文本
function getStatusText(status: string) {
  return status === 'published'
    ? $t('form-manager.statusMap.published')
    : $t('form-manager.statusMap.draft');
}

// 获取类型文本
function getTypeText(formType: string) {
  return formType === 'workflow'
    ? $t('form-manager.typeMap.workflow')
    : $t('form-manager.typeMap.normal');
}

// 获取类型标签类型
function getTypeTagType(formType: string) {
  return formType === 'workflow' ? 'warning' : 'primary';
}

onMounted(() => {
  fetchList();
});
</script>

<template>
  <div class="form-list-page">
    <Page auto-content-height v-loading="loading">
      <template #title>
        <div class="flex items-center justify-between">
          <div class="flex items-center gap-4">
            <ElInput
              v-model="searchKeyword"
              :placeholder="$t('form-manager.placeholder.name')"
              clearable
              class="w-64"
              @keyup.enter="handleSearch"
            />
            <ElButton @click="handleSearch">{{ $t('common.search') }}</ElButton>
          </div>
          <div class="flex items-center gap-2">
            <template v-if="selectMode">
              <ElButton type="primary" :disabled="selectedIds.size === 0" @click="handleBatchExport">
                <Download class="mr-1 h-4 w-4" />
                {{ $t('form-manager.importExport.batchExport') }}
                <span v-if="selectedIds.size > 0" class="ml-1">({{ selectedIds.size }})</span>
              </ElButton>
              <ElButton @click="toggleSelectMode">
                <X class="mr-1 h-4 w-4" />
                {{ $t('common.cancel') }}
              </ElButton>
            </template>
            <template v-else>
              <ElButton @click="toggleSelectMode">
                <CheckSquare class="mr-1 h-4 w-4" />
                {{ $t('form-manager.importExport.batchExport') }}
              </ElButton>
              <ElButton @click="showImportDialog = true">
                <Upload class="mr-1 h-4 w-4" />
                {{ $t('form-manager.importExport.import') }}
              </ElButton>
              <ElButton type="primary" @click="handleCreate">
                <CirclePlus class="mr-1 h-4 w-4" />
                {{ $t('form-manager.create') }}
              </ElButton>
            </template>
          </div>
        </div>
      </template>

      <!-- 表单卡片列表 -->
      <div
        v-if="formList.length > 0"
        class="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 2xl:grid-cols-5"
      >
        <ElCard
          v-for="form in formList"
          :key="form.id"
          class="group form-card cursor-pointer transition-shadow"
          :class="{ 'ring-primary ring-2': selectMode && selectedIds.has(form.id) }"
          shadow="hover"
          :body-style="{ padding: '0' }"
          style="border: none"
          @click="selectMode ? toggleSelect(form.id) : handleDesign(form)"
        >
          <div class="p-4">
            <!-- 头部：图标 + 右侧信息区 -->
            <div class="mb-4 flex gap-3">
              <div
                class="flex h-10 w-10 flex-shrink-0 items-center justify-center rounded-lg"
                :style="{
                  background:
                    form.icon_bg_color ||
                    (form.form_type === 'workflow'
                      ? 'var(--el-color-warning-light-9)'
                      : 'var(--el-color-primary-light-9)'),
                }"
              >
                <IconifyIcon
                  v-if="form.icon"
                  :icon="form.icon"
                  class="h-5 w-5 text-white"
                />
                <FileText
                  v-else
                  class="h-5 w-5"
                  :class="
                    form.form_type === 'workflow'
                      ? 'text-warning'
                      : 'text-primary'
                  "
                />
              </div>
              <div class="min-w-0 flex-1">
                <!-- name + 操作 -->
                <div class="flex items-center justify-between">
                  <div class="min-w-0 flex-1 whitespace-nowrap text-sm font-medium group-hover:truncate">
                    {{ form.name }}
                  </div>
                  <div
                    class="flex flex-shrink-0 items-center -space-x-1 opacity-0 transition-opacity group-hover:opacity-100"
                    @click.stop
                  >
                    <ElTooltip
                      :content="$t('form-manager.design')"
                      placement="top"
                    >
                      <ElButton text size="small" @click="handleDesign(form)">
                        <Settings class="h-3.5 w-3.5" />
                      </ElButton>
                    </ElTooltip>
                    <ElTooltip
                      :content="$t('form-manager.editInfo')"
                      placement="top"
                    >
                      <ElButton text size="small" @click="handleEditInfo(form)">
                        <Edit class="h-3.5 w-3.5" />
                      </ElButton>
                    </ElTooltip>
                    <ElTooltip :content="$t('common.delete')" placement="top">
                      <ElButton text size="small" @click="handleDelete(form)">
                        <Trash2 class="h-3.5 w-3.5" />
                      </ElButton>
                    </ElTooltip>
                    <ElDropdown
                      trigger="click"
                      @command="(cmd: string) => handleCommand(cmd, form)"
                    >
                      <ElButton text size="small">
                        <MoreVertical class="h-3.5 w-3.5" />
                      </ElButton>
                      <template #dropdown>
                        <ElDropdownMenu>
                          <!-- 访问表单：单视图直达 -->
                          <ElDropdownItem
                            v-if="
                              form.status === 'published' &&
                              (form.published_views?.length || 0) <= 1
                            "
                            command="visit"
                          >
                            <ExternalLink class="mr-2 h-4 w-4" />
                            {{ $t('form-manager.visit') }}
                          </ElDropdownItem>
                          <!-- 访问表单：多视图二级菜单 -->
                          <ElDropdownItem
                            v-else-if="form.status === 'published'"
                          >
                            <ElDropdown
                              placement="right-start"
                              trigger="hover"
                              @command="
                                (viewId: string) =>
                                  handleVisitView(form, viewId)
                              "
                            >
                              <span class="flex w-full items-center">
                                <ExternalLink class="mr-2 h-4 w-4" />
                                {{ $t('form-manager.visit') }}
                                <IconifyIcon
                                  icon="lucide:chevron-right"
                                  class="ml-auto h-3.5 w-3.5"
                                />
                              </span>
                              <template #dropdown>
                                <ElDropdownMenu>
                                  <ElDropdownItem
                                    v-for="view in form.published_views"
                                    :key="view.view_id"
                                    :command="view.view_id"
                                  >
                                    <IconifyIcon
                                      :icon="getViewIcon(view.view_type)"
                                      class="mr-2 h-4 w-4"
                                    />
                                    {{ view.name }}
                                  </ElDropdownItem>
                                </ElDropdownMenu>
                              </template>
                            </ElDropdown>
                          </ElDropdownItem>
                          <!-- 复制公开分享链接：单链接直达 -->
                          <ElDropdownItem
                            v-if="
                              form.status === 'published' &&
                              getPublicShareViews(form).length === 1
                            "
                            command="copyPublicShare"
                          >
                            <Copy class="mr-2 h-4 w-4" />
                            {{ $t('form-manager.copyPublicShare') }}
                          </ElDropdownItem>
                          <!-- 复制公开分享链接：多链接二级菜单 -->
                          <ElDropdownItem
                            v-else-if="
                              form.status === 'published' &&
                              getPublicShareViews(form).length > 1
                            "
                          >
                            <ElDropdown
                              placement="right-start"
                              trigger="hover"
                              @command="
                                (viewId: string) =>
                                  handleCopyPublicShareView(form, viewId)
                              "
                            >
                              <span class="flex w-full items-center">
                                <Copy class="mr-2 h-4 w-4" />
                                {{ $t('form-manager.copyPublicShare') }}
                                <IconifyIcon
                                  icon="lucide:chevron-right"
                                  class="ml-auto h-3.5 w-3.5"
                                />
                              </span>
                              <template #dropdown>
                                <ElDropdownMenu>
                                  <ElDropdownItem
                                    v-for="view in getPublicShareViews(form)"
                                    :key="view.view_id"
                                    :command="view.view_id"
                                  >
                                    <IconifyIcon
                                      :icon="getViewIcon(view.view_type)"
                                      class="mr-2 h-4 w-4"
                                    />
                                    {{ getPublicShareViewLabel(view) }}
                                  </ElDropdownItem>
                                </ElDropdownMenu>
                              </template>
                            </ElDropdown>
                          </ElDropdownItem>
                          <ElDropdownItem command="preview">
                            <Eye class="mr-2 h-4 w-4" />
                            {{ $t('form-manager.preview') }}
                          </ElDropdownItem>
                          <ElDropdownItem command="copy">
                            <Copy class="mr-2 h-4 w-4" />
                            {{ $t('form-manager.copy') }}
                          </ElDropdownItem>
                          <ElDropdownItem command="export">
                            <Download class="mr-2 h-4 w-4" />
                            {{ $t('form-manager.importExport.export') }}
                          </ElDropdownItem>
                          <ElDropdownItem command="api">
                            <Code class="mr-2 h-4 w-4" />
                            API
                          </ElDropdownItem>
                          <ElDropdownItem
                            v-if="form.status === 'draft'"
                            command="publish"
                          >
                            <Play class="mr-2 h-4 w-4" />
                            {{ $t('form-manager.publish') }}
                          </ElDropdownItem>
                          <ElDropdownItem
                            v-if="form.status === 'published'"
                            command="managePublish"
                          >
                            <Settings class="mr-2 h-4 w-4" />
                            {{ $t('form-manager.managePublish') }}
                          </ElDropdownItem>
                          <ElDropdownItem
                            v-if="form.status === 'published'"
                            command="unpublish"
                          >
                            <Square class="mr-2 h-4 w-4" />
                            {{ $t('form-manager.unpublish') }}
                          </ElDropdownItem>
                          <!-- 设为首页：单视图直接 -->
                          <ElDropdownItem
                            v-if="
                              form.status === 'published' &&
                              (form.published_views?.length || 0) <= 1
                            "
                            command="setHome"
                          >
                            <Home class="mr-2 h-4 w-4" />
                            {{ $t('form-manager.setAsHome') }}
                          </ElDropdownItem>
                          <!-- 设为首页：多视图二级菜单 -->
                          <ElDropdownItem v-else-if="form.status === 'published'">
                            <ElDropdown
                              placement="right-start"
                              trigger="hover"
                              @command="
                                (viewId: string) =>
                                  handleSetHomeView(form, viewId)
                              "
                            >
                              <span class="flex w-full items-center">
                                <Home class="mr-2 h-4 w-4" />
                                {{ $t('form-manager.setAsHome') }}
                                <IconifyIcon
                                  icon="lucide:chevron-right"
                                  class="ml-auto h-3.5 w-3.5"
                                />
                              </span>
                              <template #dropdown>
                                <ElDropdownMenu>
                                  <ElDropdownItem
                                    v-for="view in form.published_views"
                                    :key="view.view_id"
                                    :command="view.view_id"
                                  >
                                    <IconifyIcon
                                      :icon="getViewIcon(view.view_type)"
                                      class="mr-2 h-4 w-4"
                                    />
                                    {{ view.name }}
                                  </ElDropdownItem>
                                </ElDropdownMenu>
                              </template>
                            </ElDropdown>
                          </ElDropdownItem>
                        </ElDropdownMenu>
                      </template>
                    </ElDropdown>
                  </div>
                </div>
                <!-- code -->
                <div class="text-muted-foreground font-mono text-xs">
                  {{ form.code }}
                </div>
              </div>
            </div>
            <!-- 描述 -->
            <div
              class="text-muted-foreground mb-4 line-clamp-1 min-h-[18px] text-xs"
            >
              {{ form.description }}
            </div>
            <!-- 标签 + 创建时间 -->
            <div class="mb-4 flex items-center justify-between">
              <div class="flex gap-1">
                <ElTag size="small" :type="getStatusType(form.status)">
                  {{ getStatusText(form.status) }}
                </ElTag>
                <ElTag size="small" :type="getTypeTagType(form.form_type)">
                  {{ getTypeText(form.form_type) }}
                </ElTag>
              </div>
            </div>
            <!-- 应用名称 + 创建时间 -->
            <div class="flex items-center justify-between">
              <div class="text-muted-foreground flex gap-1 text-xs">
                <div v-if="form.application_name">
                  {{ form.application_name }}
                </div>
                <div v-else size="small">
                  {{ $t('common.mainApp') }}
                </div>
              </div>
              <span class="text-muted-foreground text-xs">
                {{ form.sys_create_datetime }}
              </span>
            </div>
          </div>
        </ElCard>
      </div>

      <!-- 空状态 -->
      <ElEmpty v-else :description="$t('common.noData')" />

      <!-- 分页 -->
      <template #footer>
        <div class="flex w-full items-center justify-end">
          <ElPagination
            v-model:current-page="pagination.current"
            v-model:page-size="pagination.pageSize"
            :total="pagination.total"
            :page-sizes="[36, 48, 60, 72, 84]"
            :pager-count="7"
            layout="total, sizes, prev, pager, next, jumper"
            background
            size="small"
            @current-change="handlePageChange"
            @size-change="handleSizeChange"
          />
        </div>
      </template>
    </Page>

    <!-- 创建/编辑基础信息弹窗 -->
    <ZqDialog
      v-model="dialogVisible"
      :title="dialogTitle"
      :confirm-loading="formLoading"
      width="580px"
      @confirm="handleConfirm"
    >
      <ElScrollbar max-height="60vh">
        <ElForm
          ref="formRef"
          :model="basicForm"
          label-position="top"
          class="pr-2"
          :rules="{
            name: [
              {
                required: true,
                message: $t('form-manager.placeholder.name'),
                trigger: 'blur',
              },
            ],
            code: [
              {
                required: true,
                message: $t('form-manager.placeholder.code'),
                trigger: 'blur',
              },
              {
                pattern: /^[a-zA-Z][a-zA-Z0-9_]*$/,
                message: $t('form-manager.codeFormatError'),
                trigger: 'blur',
              },
            ],
          }"
        >
          <ElFormItem :label="$t('form-manager.name')" prop="name">
            <ElInput
              v-model="basicForm.name"
              :placeholder="$t('form-manager.placeholder.name')"
            />
          </ElFormItem>
          <ElFormItem :label="$t('form-manager.code')" prop="code">
            <ElInput
              v-model="basicForm.code"
              :placeholder="$t('form-manager.placeholder.code')"
              :disabled="isEditMode"
            />
          </ElFormItem>
          <ElFormItem :label="$t('form-manager.type')" prop="form_type">
            <ElSelect v-model="basicForm.form_type" style="width: 100%">
              <ElOption
                :label="$t('form-manager.typeMap.normal')"
                value="normal"
              />
              <ElOption
                :label="$t('form-manager.typeMap.workflow')"
                value="workflow"
              />
            </ElSelect>
          </ElFormItem>
          <ElFormItem :label="$t('form-manager.icon')">
            <ZqIconPicker
              v-model="basicForm.icon"
              :placeholder="$t('form-manager.iconPlaceholder')"
              :icons="WORKFLOW_ICONS"
              :auto-fetch-api="false"
            />
          </ElFormItem>
          <ElFormItem :label="$t('form-manager.iconBgColor')">
            <div class="flex w-full flex-col gap-3">
              <div class="flex flex-wrap gap-2">
                <div
                  v-for="gradient in presetGradients"
                  :key="gradient.value"
                  class="h-8 w-8 cursor-pointer rounded-md border-2 transition-all hover:scale-110"
                  :class="
                    basicForm.icon_bg_color === gradient.value
                      ? 'border-primary ring-primary/30 ring-2'
                      : 'border-transparent'
                  "
                  :style="{ background: gradient.value }"
                  :title="gradient.label"
                  @click="basicForm.icon_bg_color = gradient.value"
                ></div>
              </div>
              <GradientColorPicker v-model="basicForm.icon_bg_color" />
              <div
                v-if="basicForm.icon_bg_color"
                class="flex items-center gap-2"
              >
                <span class="text-muted-foreground text-xs">
                  {{ $t('form-manager.iconPreview') }}:
                </span>
                <div
                  class="flex h-10 w-10 items-center justify-center rounded-lg"
                  :style="{ background: basicForm.icon_bg_color }"
                >
                  <IconifyIcon
                    v-if="basicForm.icon"
                    :icon="basicForm.icon"
                    class="h-6 w-6 text-white"
                  />
                  <FileText v-else class="h-5 w-5 text-white" />
                </div>
              </div>
            </div>
          </ElFormItem>
          <ElFormItem :label="$t('common.sort')">
            <ElInput
              v-model.number="basicForm.sort"
              type="number"
              placeholder="0"
            />
          </ElFormItem>
          <ElFormItem :label="$t('form-manager.description')">
            <ElInput
              v-model="basicForm.description"
              type="textarea"
              :rows="3"
              :placeholder="$t('form-manager.editor.placeholder.remark')"
            />
          </ElFormItem>
          <ElFormItem :label="$t('form-manager.showInMobile')">
            <div class="flex items-center gap-2">
              <ElSwitch v-model="basicForm.show_in_mobile" />
              <span class="text-xs text-[var(--el-text-color-secondary)]">
                {{ $t('form-manager.showInMobileTip') }}
              </span>
            </div>
          </ElFormItem>
          <ElFormItem :label="$t('form-manager.globallyVisible')">
            <div class="flex items-center gap-2">
              <ElSwitch v-model="basicForm.globally_visible" />
              <span class="text-xs text-[var(--el-text-color-secondary)]">
                {{ $t('form-manager.globallyVisibleTip') }}
              </span>
            </div>
          </ElFormItem>
        </ElForm>
      </ElScrollbar>
    </ZqDialog>

    <!-- 预览弹窗 -->
    <PreviewDialog v-model="showPreviewDialog" :form-id="previewingFormId" />

    <!-- 发布配置弹窗 -->
    <PublishDialog
      v-if="publishingForm"
      v-model="showPublishDialog"
      :form-id="publishingForm.id"
      :form-name="publishingForm.name"
      :form-code="publishingForm.code"
      @published="handlePublished"
    />

    <!-- API 信息弹窗 -->
    <ApiInfoDialog
      v-if="apiInfoForm"
      v-model="showApiInfoDialog"
      :form-id="apiInfoForm.id"
      :form-code="apiInfoForm.code"
      :form-name="apiInfoForm.name"
    />

    <!-- 导入配置弹窗 -->
    <ImportDialog
      v-model="showImportDialog"
      @imported="fetchList"
    />

    <!-- 批量导出进度弹窗 -->
    <ZqDialog
      v-model="showExportDialog"
      :title="$t('form-manager.importExport.batchExport')"
      width="520px"
      :show-footer="!exportLoading"
      :close-on-click-modal="false"
    >
      <template #footer>
        <ElButton type="primary" @click="showExportDialog = false">
          {{ $t('common.close') }}
        </ElButton>
      </template>
      <div class="space-y-3">
        <div class="space-y-1">
          <div class="flex items-center justify-between text-sm">
            <span v-if="exportLoading" class="text-muted-foreground">
              {{ $t('form-manager.importExport.batchExportProgress', { current: Math.min(exportResults.length + 1, exportTotal), total: exportTotal }) }}
            </span>
            <span v-else>
              {{ $t('form-manager.importExport.batchExportDone', { success: exportResults.filter(r => r.success).length, fail: exportResults.filter(r => !r.success).length }) }}
            </span>
          </div>
          <ElProgress
            :percentage="exportTotal > 0 ? Math.round((exportResults.length / exportTotal) * 100) : 0"
            :status="!exportLoading && exportResults.every(r => r.success) ? 'success' : (!exportLoading && exportResults.some(r => !r.success) ? 'warning' : undefined)"
            :stroke-width="10"
          />
        </div>
        <div class="max-h-[300px] space-y-1.5 overflow-y-auto">
          <div
            v-for="(item, idx) in exportResults"
            :key="idx"
            class="bg-secondary flex items-center justify-between rounded px-2.5 py-2 text-sm"
          >
            <div class="flex items-center gap-2">
              <span class="text-muted-foreground text-xs">{{ idx + 1 }}.</span>
              <span>{{ item.name }}</span>
              <span class="text-muted-foreground font-mono text-xs">{{ item.code }}</span>
            </div>
            <component
              :is="item.success ? CheckCircle : XCircle"
              class="h-4 w-4 flex-shrink-0"
              :class="item.success ? 'text-[var(--el-color-success)]' : 'text-[var(--el-color-danger)]'"
            />
          </div>
        </div>
      </div>
    </ZqDialog>

    <!-- 设为首页弹窗 -->
    <ZqDialog
      v-model="showSetHomeDialog"
      :title="$t('form-manager.setAsHomeTitle')"
      :confirm-loading="setHomeLoading"
      width="460px"
      @confirm="confirmSetHome"
    >
      <div class="space-y-3 px-2">
        <p class="text-sm">
          {{ $t('form-manager.setAsHomeConfirm', { name: setHomeForm?.name }) }}
        </p>
        <div
          v-if="setHomeView"
          class="text-muted-foreground flex items-center gap-1.5 text-xs"
        >
          <IconifyIcon :icon="getViewIcon(setHomeView.view_type)" class="h-3.5 w-3.5" />
          {{ $t('form-manager.setAsHomeView', { view: setHomeView.name }) }}
        </div>
        <div class="bg-secondary rounded p-3">
          <div class="text-muted-foreground text-xs">
            {{ $t('form-manager.setAsHomePath') }}
          </div>
          <div class="mt-1 font-mono text-sm">
            {{ setHomeForm ? getSetHomePath(setHomeForm) : '' }}
          </div>
        </div>
        <p
          v-if="setHomeForm?.application_code"
          class="text-muted-foreground text-xs"
        >
          {{ $t('form-manager.setAsHomeAppTip', { app: setHomeForm.application_name || setHomeForm.application_code }) }}
        </p>
        <p class="text-muted-foreground text-xs">
          {{ $t('form-manager.setAsHomeTip') }}
        </p>
      </div>
    </ZqDialog>
  </div>
</template>

<style scoped>
.form-card :deep(.el-card__body) {
  padding: 0;
}
</style>
