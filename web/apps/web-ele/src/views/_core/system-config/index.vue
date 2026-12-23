<script lang="ts" setup>

import { ZqTabs, type ZqTabItem } from '@zq/ui';
import { ZqDialog } from '#/components/zq-dialog';
import type { CardListItem, CardListOptions } from '#/components/card-list';

import { computed, onMounted, ref } from 'vue';

import { Page } from '@vben/common-ui';
import {
  BellRing,
  Bot,
  CircleHelp,
  IconifyIcon,
  Link2,
  RefreshCw,
  Shield,
  ShieldCheck,
  Sparkles,
} from '@vben/icons';
import { $t } from '@vben/locales';

import {
  ElButton,
  ElCard,
  ElMessage,
  ElMessageBox,
  ElScrollbar,
  ElTooltip,
} from 'element-plus';

import {
  deleteGroupConfigApi,
  getAllConfigsApi,
} from '#/api/core/system-config';
import { CardList } from '#/components/card-list';
import AiAssistantConfigForm from './modules/ai-assistant-config-form.vue';
import ConfigForm from './modules/config-form.vue';
import DingtalkSyncForm from './modules/dingtalk-sync-form.vue';
import ModelConfigForm from './modules/model-config-form.vue';
import FeishuSyncForm from './modules/feishu-sync-form.vue';
import WecomSyncForm from './modules/wecom-sync-form.vue';
import LogConfigForm from '../ui-config/modules/log-config-form.vue';
import LoginConfigForm from '../ui-config/modules/login-config-form.vue';
import PasswordConfigForm from '../ui-config/modules/password-config-form.vue';
import McpConnectForm from './modules/mcp-connect-form.vue';
import McpLogsForm from './modules/mcp-logs-form.vue';
import McpServersForm from './modules/mcp-servers-form.vue';
import McpSettingsForm from './modules/mcp-settings-form.vue';
import {
  getCurrentGroupFromUrl,
  MCP_GROUPS,
  MODEL_GROUPS,
  NOTIFY_GROUPS,
  resolveConfigGroupFromRoute,
  SECURITY_GROUPS,
  SSO_GROUPS,
  SYNC_GROUPS,
  updateSystemConfigUrl,
} from './system-config-nav';

defineOptions({ name: 'SystemConfigManager' });

interface ConfigMenuItem extends CardListItem {
  id: string;
  name: string;
  group: string;
  icon: string;
  category: 'mcp' | 'model' | 'notify' | 'oauth' | 'security' | 'sync';
}

const GROUP_ICONS: Record<string, string> = {
  oauth_gitee: 'simple-icons:gitee',
  oauth_github: 'simple-icons:github',
  oauth_qq: 'simple-icons:tencentqq',
  oauth_google: 'simple-icons:google',
  oauth_wechat: 'simple-icons:wechat',
  oauth_microsoft: 'simple-icons:microsoft',
  oauth_dingtalk: 'ri:dingding-line',
  oauth_feishu: 'simple-icons:bytedance',
  oauth_wecom: 'simple-icons:wechat',
  notify_email: 'mdi:email-outline',
  notify_sms: 'mdi:message-text-outline',
  notify_dingtalk: 'ri:dingding-line',
  notify_feishu: 'simple-icons:bytedance',
  notify_wecom: 'simple-icons:wechat',
  notify_wechat_mp: 'simple-icons:wechat',
  sync_dingtalk: 'ri:dingding-line',
  sync_wecom: 'simple-icons:wechat',
  sync_feishu: 'simple-icons:bytedance',
  security_login: 'mdi:login',
  security_log: 'mdi:file-document-outline',
  security_password: 'mdi:form-textbox-password',
  mcp_settings: 'mdi:cog-outline',
  mcp_logs: 'mdi:file-document-outline',
  mcp_connect: 'mdi:code-json',
  mcp_servers: 'mdi:server-network',
  model_providers: 'mdi:server-outline',
  ai_assistant: 'mdi:robot-outline',
};

const activeTab = ref<string>('oauth');
const allConfigs = ref<Record<string, Record<string, any>>>({});
const selectedMenuId = ref<string>('oauth_gitee');
const loading = ref(false);
const saving = ref(false);
const configFormRef = ref<InstanceType<typeof ConfigForm>>();
const syncFormRef = ref<InstanceType<typeof DingtalkSyncForm>>();
const wecomSyncFormRef = ref<InstanceType<typeof WecomSyncForm>>();
const feishuSyncFormRef = ref<InstanceType<typeof FeishuSyncForm>>();
const syncSaving = ref(false);
const securitySaving = ref(false);
const showGuideDialog = ref(false);
const loginConfigFormRef = ref<InstanceType<typeof LoginConfigForm>>();
const logConfigFormRef = ref<InstanceType<typeof LogConfigForm>>();
const passwordConfigFormRef = ref<InstanceType<typeof PasswordConfigForm>>();
const mcpSettingsFormRef = ref<InstanceType<typeof McpSettingsForm>>();
const mcpSaving = ref(false);

const menuItems = computed<ConfigMenuItem[]>(() => {
  const items: ConfigMenuItem[] = [];

  for (const group of SSO_GROUPS) {
    items.push({
      id: group,
      name: $t(`system-config.groups.${group}`),
      group,
      icon: GROUP_ICONS[group] || 'mdi:key',
      category: 'oauth',
    });
  }

  for (const group of NOTIFY_GROUPS) {
    items.push({
      id: group,
      name: $t(`system-config.groups.${group}`),
      group,
      icon: GROUP_ICONS[group] || 'mdi:bell-ring',
      category: 'notify',
    });
  }

  for (const group of SYNC_GROUPS) {
    items.push({
      id: group,
      name: $t(`system-config.groups.${group}`),
      group,
      icon: GROUP_ICONS[group] || 'mdi:sync',
      category: 'sync',
    });
  }

  for (const group of SECURITY_GROUPS) {
    items.push({
      id: group,
      name: $t(`system-config.groups.${group}`),
      group,
      icon: GROUP_ICONS[group] || 'mdi:shield-check',
      category: 'security',
    });
  }

  for (const group of MCP_GROUPS) {
    items.push({
      id: group,
      name: $t(`system-config.groups.${group}`),
      group,
      icon: GROUP_ICONS[group] || 'mdi:connection',
      category: 'mcp',
    });
  }

  for (const group of MODEL_GROUPS) {
    items.push({
      id: group,
      name: $t(`system-config.groups.${group}`),
      group,
      icon: GROUP_ICONS[group] || 'mdi:server-outline',
      category: 'model',
    });
  }

  return items;
});

const currentItems = computed(() =>
  menuItems.value.filter((i) => i.category === activeTab.value),
);

const selectedItem = computed(() =>
  menuItems.value.find((i) => i.id === selectedMenuId.value),
);

const modelConfigFormRef = ref<InstanceType<typeof ModelConfigForm>>();
const aiAssistantConfigFormRef =
  ref<InstanceType<typeof AiAssistantConfigForm>>();
const assistantSaving = ref(false);

const tabItems = computed<ZqTabItem[]>(() => [
  { key: 'oauth', label: $t('system-config.ssoConfig'), icon: Shield },
  { key: 'notify', label: $t('system-config.notifyConfig'), icon: BellRing },
  { key: 'model', label: $t('system-config.modelConfig'), icon: Bot },
  { key: 'sync', label: $t('system-config.syncConfig'), icon: RefreshCw },
  {
    key: 'security',
    label: $t('system-config.securityConfig'),
    icon: ShieldCheck,
  },
  { key: 'mcp', label: $t('system-config.mcpConfig'), icon: Link2 },
]);

const cardListOptions: CardListOptions<ConfigMenuItem> = {
  searchFields: [{ field: 'name' }],
  titleField: 'name',
  displayMode: 'center',
};

async function loadAllConfigs() {
  loading.value = true;
  try {
    allConfigs.value = await getAllConfigsApi();
  } catch {
    // ignore
  } finally {
    loading.value = false;
  }
}

function applySelection(group?: string | null) {
  const target = resolveConfigGroupFromRoute(group);
  const item = menuItems.value.find((entry) => entry.id === target);
  if (!item) {
    return;
  }
  activeTab.value = item.category;
  selectedMenuId.value = item.id;
}

function syncUrlFromState() {
  updateSystemConfigUrl(selectedMenuId.value);
}

function handleMenuSelect(id: string | undefined) {
  if (id) {
    selectedMenuId.value = id;
    syncUrlFromState();
  }
}

function handleTabChange(tab: string) {
  activeTab.value = tab;
  const items = menuItems.value.filter((i) => i.category === tab);
  if (items.length > 0 && !items.some((i) => i.id === selectedMenuId.value)) {
    selectedMenuId.value = items[0]!.id;
  }
  syncUrlFromState();
}

async function handleSave() {
  saving.value = true;
  try {
    await configFormRef.value?.save();
  } finally {
    saving.value = false;
  }
}

async function handleReset() {
  try {
    await ElMessageBox.confirm(
      $t('system-config.resetConfirm'),
      $t('system-config.reset'),
      { type: 'warning' },
    );
    await deleteGroupConfigApi(selectedMenuId.value);
    ElMessage.success($t('system-config.resetSuccess'));
    await loadAllConfigs();
  } catch {
    // cancelled
  }
}

function handleSaved() {
  loadAllConfigs();
}

async function handleSyncSave() {
  syncSaving.value = true;
  try {
    if (selectedMenuId.value === 'sync_wecom') {
      await wecomSyncFormRef.value?.save();
    } else if (selectedMenuId.value === 'sync_feishu') {
      await feishuSyncFormRef.value?.save();
    } else {
      await syncFormRef.value?.save();
    }
  } finally {
    syncSaving.value = false;
  }
}

async function handleSecuritySave() {
  securitySaving.value = true;
  try {
    if (selectedMenuId.value === 'security_login') {
      await loginConfigFormRef.value?.save();
    } else if (selectedMenuId.value === 'security_log') {
      await logConfigFormRef.value?.save();
    } else if (selectedMenuId.value === 'security_password') {
      await passwordConfigFormRef.value?.save();
    }
  } finally {
    securitySaving.value = false;
  }
}

function handleSecurityReset() {
  if (selectedMenuId.value === 'security_login') {
    loginConfigFormRef.value?.reset();
  } else if (selectedMenuId.value === 'security_log') {
    logConfigFormRef.value?.reset();
  } else if (selectedMenuId.value === 'security_password') {
    passwordConfigFormRef.value?.reset();
  }
}

async function handleMcpSave() {
  mcpSaving.value = true;
  try {
    await mcpSettingsFormRef.value?.save();
  } finally {
    mcpSaving.value = false;
  }
}

function handleMcpReset() {
  mcpSettingsFormRef.value?.reset();
}

async function handleAssistantSave() {
  assistantSaving.value = true;
  try {
    await aiAssistantConfigFormRef.value?.save();
  } finally {
    assistantSaving.value = false;
  }
}

async function handleAssistantReset() {
  try {
    await ElMessageBox.confirm(
      $t('system-config.resetConfirm'),
      $t('system-config.reset'),
      { type: 'warning' },
    );
    await aiAssistantConfigFormRef.value?.reset();
  } catch {
    // cancelled
  }
}

onMounted(() => {
  loadAllConfigs();
  const group = getCurrentGroupFromUrl();
  applySelection(group);
  syncUrlFromState();
});
</script>

<template>
  <Page auto-content-height>
    <div class="flex h-full">
      <!-- 左侧竖向 Tab -->
      <div class="bg-card mr-3 flex-shrink-0 rounded-[8px] p-4">
        <ZqTabs
          v-model="activeTab"
          :items="tabItems"
          vertical
          @change="handleTabChange"
        />
      </div>

      <!-- 左侧分组列表 -->
      <div class="mr-3 w-[250px] flex-shrink-0">
        <ElCard shadow="never" class="h-full !border-none">
          <ElScrollbar>
            <CardList
              :items="currentItems"
              :selected-id="selectedMenuId"
              :options="cardListOptions"
              :loading="false"
              class="config-menu"
              @select="handleMenuSelect"
            >
              <template #item="{ item }">
                <div class="flex items-center gap-2 text-sm">
                  <IconifyIcon :icon="item.icon" class="size-4 opacity-60" />
                  {{ item.name }}
                </div>
              </template>
            </CardList>
          </ElScrollbar>
        </ElCard>
      </div>

      <!-- 右侧内容 -->
      <div class="flex-1 overflow-hidden">
        <!-- 模型 / 全局助手 -->
        <template v-if="activeTab === 'model'">
          <ElCard
            v-if="selectedMenuId === 'ai_assistant'"
            shadow="never"
            class="config-card flex h-full flex-col !border-none"
          >
            <template #header>
              <div class="card-header">
                <Sparkles class="mr-2 size-5 opacity-60" />
                <span>{{ selectedItem?.name }}</span>
                <div class="ml-auto flex gap-2">
                  <ElButton @click="handleAssistantReset">
                    {{ $t('system-config.reset') }}
                  </ElButton>
                  <ElButton
                    type="primary"
                    :loading="assistantSaving"
                    @click="handleAssistantSave"
                  >
                    {{ $t('system-config.save') }}
                  </ElButton>
                </div>
              </div>
            </template>
            <ElScrollbar class="flex-1">
              <AiAssistantConfigForm ref="aiAssistantConfigFormRef" />
            </ElScrollbar>
          </ElCard>
          <div v-else class="h-full overflow-hidden">
            <ModelConfigForm ref="modelConfigFormRef" />
          </div>
        </template>

        <!-- 同步配置 -->
        <template v-else-if="activeTab === 'sync'">
            <ElCard
              shadow="never"
              class="config-card flex h-full flex-col !border-none"
            >
              <template #header>
                <div class="card-header">
                  <IconifyIcon
                    :icon="selectedItem?.icon || ''"
                    class="mr-2 size-5 opacity-60"
                  />
                  <span>{{ selectedItem?.name }}</span>
                  <div class="ml-auto flex items-center gap-2">
                    <CircleHelp
                      class="size-5 cursor-pointer opacity-50 transition-opacity hover:opacity-100"
                      @click="showGuideDialog = true"
                    />
                    <ElButton
                      type="primary"
                      :loading="syncSaving"
                      @click="handleSyncSave"
                    >
                      {{ $t('system-config.save') }}
                    </ElButton>
                  </div>
                </div>
              </template>
              <DingtalkSyncForm
                v-if="selectedMenuId === 'sync_dingtalk'"
                ref="syncFormRef"
              />
              <WecomSyncForm
                v-else-if="selectedMenuId === 'sync_wecom'"
                ref="wecomSyncFormRef"
              />
              <FeishuSyncForm
                v-else-if="selectedMenuId === 'sync_feishu'"
                ref="feishuSyncFormRef"
              />
            </ElCard>

            <!-- 配置步骤弹窗 -->
            <ZqDialog
              v-model="showGuideDialog"
              :title="selectedMenuId === 'sync_wecom' ? $t('wecom-sync.guideTitle') : selectedMenuId === 'sync_feishu' ? $t('feishu-sync.guideTitle') : $t('dingtalk-sync.guideTitle')"
              width="680px"
              :show-footer="false"
              max-height="70vh"
            >
              <div class="space-y-5 px-2 py-1">
                <div
                  v-for="(step, idx) in (selectedMenuId === 'sync_wecom' ? 5 : selectedMenuId === 'sync_feishu' ? 5 : 6)"
                  :key="`${selectedMenuId}-${idx}`"
                  class="flex gap-3"
                >
                  <div
                    class="flex size-7 flex-shrink-0 items-center justify-center rounded-full text-sm font-semibold text-white"
                    style="background-color: var(--el-color-primary)"
                  >
                    {{ idx + 1 }}
                  </div>
                  <div class="flex-1">
                    <div
                      class="mb-1 text-sm font-semibold"
                      style="color: var(--el-text-color-primary)"
                    >
                      {{ selectedMenuId === 'sync_wecom'
                        ? $t(`wecom-sync.guideStep${idx + 1}Title`)
                        : selectedMenuId === 'sync_feishu'
                          ? $t(`feishu-sync.guideStep${idx + 1}Title`)
                          : $t(`dingtalk-sync.guideStep${idx + 1}Title`)
                      }}
                    </div>
                    <div
                      class="text-sm leading-relaxed"
                      style="color: var(--el-text-color-secondary)"
                    >
                      {{ selectedMenuId === 'sync_wecom'
                        ? $t(`wecom-sync.guideStep${idx + 1}Desc`)
                        : selectedMenuId === 'sync_feishu'
                          ? $t(`feishu-sync.guideStep${idx + 1}Desc`)
                          : $t(`dingtalk-sync.guideStep${idx + 1}Desc`)
                      }}
                    </div>
                  </div>
                </div>
              </div>
            </ZqDialog>
          </template>

          <!-- 安全配置 -->
          <template v-else-if="activeTab === 'security'">
            <ElCard
              shadow="never"
              class="config-card flex h-full flex-col !border-none"
            >
              <template #header>
                <div class="card-header">
                  <IconifyIcon
                    :icon="selectedItem?.icon || ''"
                    class="mr-2 size-5 opacity-60"
                  />
                  <span>{{ selectedItem?.name }}</span>
                  <div class="ml-auto flex gap-2">
                    <ElTooltip
                      :content="$t('preferences.resetTip')"
                      placement="bottom"
                    >
                      <ElButton @click="handleSecurityReset">
                        {{ $t('preferences.resetTitle') }}
                      </ElButton>
                    </ElTooltip>
                    <ElButton
                      type="primary"
                      :loading="securitySaving"
                      @click="handleSecuritySave"
                    >
                      {{ $t('system-config.save') }}
                    </ElButton>
                  </div>
                </div>
              </template>

              <ElScrollbar class="flex-1">
                <LoginConfigForm
                  v-if="selectedMenuId === 'security_login'"
                  ref="loginConfigFormRef"
                />
                <LogConfigForm
                  v-else-if="selectedMenuId === 'security_log'"
                  ref="logConfigFormRef"
                />
                <PasswordConfigForm
                  v-else-if="selectedMenuId === 'security_password'"
                  ref="passwordConfigFormRef"
                />
              </ElScrollbar>
            </ElCard>
          </template>

          <!-- MCP -->
          <template v-else-if="activeTab === 'mcp'">
            <ElCard
              shadow="never"
              class="config-card flex h-full flex-col !border-none"
            >
              <template #header>
                <div class="card-header">
                  <IconifyIcon
                    :icon="selectedItem?.icon || ''"
                    class="mr-2 size-5 opacity-60"
                  />
                  <span>{{ selectedItem?.name }}</span>
                  <div
                    v-if="selectedMenuId === 'mcp_settings'"
                    class="ml-auto flex gap-2"
                  >
                    <ElTooltip
                      :content="$t('preferences.resetTip')"
                      placement="bottom"
                    >
                      <ElButton @click="handleMcpReset">
                        {{ $t('preferences.resetTitle') }}
                      </ElButton>
                    </ElTooltip>
                    <ElButton
                      type="primary"
                      :loading="mcpSaving"
                      @click="handleMcpSave"
                    >
                      {{ $t('system-config.save') }}
                    </ElButton>
                  </div>
                </div>
              </template>

              <ElScrollbar class="flex-1">
                <McpSettingsForm
                  v-if="selectedMenuId === 'mcp_settings'"
                  ref="mcpSettingsFormRef"
                />
                <McpLogsForm v-else-if="selectedMenuId === 'mcp_logs'" />
                <McpConnectForm v-else-if="selectedMenuId === 'mcp_connect'" />
                <McpServersForm v-else-if="selectedMenuId === 'mcp_servers'" />
              </ElScrollbar>
            </ElCard>
          </template>

          <!-- SSO/通知配置：通用表单 -->
          <template v-else>
            <ElCard
              shadow="never"
              class="config-card flex h-full flex-col !border-none"
            >
              <template #header>
                <div class="card-header">
                  <IconifyIcon
                    :icon="selectedItem?.icon || ''"
                    class="mr-2 size-5 opacity-60"
                  />
                  <span>{{ selectedItem?.name }}</span>
                  <div class="ml-auto flex gap-2">
                    <ElButton @click="handleReset">
                      {{ $t('system-config.reset') }}
                    </ElButton>
                    <ElButton
                      type="primary"
                      :loading="saving"
                      @click="handleSave"
                    >
                      {{ $t('system-config.save') }}
                    </ElButton>
                  </div>
                </div>
              </template>

              <ElScrollbar class="flex-1">
                <ConfigForm
                  ref="configFormRef"
                  :group="selectedMenuId"
                  :config-data="allConfigs[selectedMenuId] || {}"
                  :loading="loading"
                  @saved="handleSaved"
                />
              </ElScrollbar>
            </ElCard>
          </template>
        </div>
    </div>
  </Page>
</template>

<style scoped>
.config-menu :deep(.el-card__body) {
  padding: 3;
}

.config-menu :deep(.mb-4.flex) {
  display: none;
}

.config-card :deep(.el-card__body) {
  flex: 1;
  display: flex;
  flex-direction: column;
  overflow: hidden;
  padding: 0;
}

.card-header {
  display: flex;
  align-items: center;
  font-size: 16px;
  font-weight: 600;
  color: var(--el-text-color-primary);
}
</style>
