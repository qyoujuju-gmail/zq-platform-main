<script lang="ts" setup>
import type { Component } from 'vue';

import type { User } from '#/api/core';
import type { CardListItem, CardListOptions } from '#/components/card-list';

import { onMounted, ref } from 'vue';

import { Page } from '@vben/common-ui';
import { KeyRound, LockKeyhole, Monitor, UserRound } from '@vben/icons';
import { $t } from '@vben/locales';

import { ElCard, ElMessage } from 'element-plus';

import { getCurrentUserProfileApi } from '#/api/core';
import { CardList } from '#/components/card-list';

import ApiTokenManagement from './api-token-management.vue';
import DeviceManagement from './device-management.vue';
import PasswordForm from './modules/password-form.vue';
import ProfileForm from './modules/profile-form.vue';
import {
  getCurrentSectionFromUrl,
  resolveAccountSettingMenuId,
  updateAccountSettingUrl,
} from './account-settings-nav';

defineOptions({ name: 'AccountSettings' });

// 菜单项类型
interface SettingMenuItem extends CardListItem {
  id: string;
  name: string;
  key: 'apiToken' | 'device' | 'password' | 'profile';
  icon: Component;
}

// 菜单项数据
const menuItems = ref<SettingMenuItem[]>([
  {
    id: 'profile',
    name: $t('user.basicInfo'),
    key: 'profile',
    icon: UserRound,
  },
  {
    id: 'password',
    name: $t('user.changePassword'),
    key: 'password',
    icon: LockKeyhole,
  },
  {
    id: 'device',
    name: $t('apiToken.deviceManagement'),
    key: 'device',
    icon: Monitor,
  },
  {
    id: 'apiToken',
    name: $t('apiToken.title'),
    key: 'apiToken',
    icon: KeyRound,
  },
]);

const loading = ref(false);
const selectedMenuId = ref<string>('profile');
const userProfile = ref<null | User>(null);

// CardList 配置
const cardListOptions: CardListOptions<SettingMenuItem> = {
  searchFields: [{ field: 'name' }],
  titleField: 'name',
  displayMode: 'center',
};

/**
 * 处理菜单选择
 */
function handleMenuSelect(id: string | undefined) {
  selectedMenuId.value = id || 'profile';
  updateAccountSettingUrl(selectedMenuId.value);
}

/**
 * 加载当前用户信息
 */
async function loadUserProfile() {
  loading.value = true;
  try {
    const data = await getCurrentUserProfileApi();
    userProfile.value = data;
  } catch {
    ElMessage.error($t('user.loadProfileError'));
  } finally {
    loading.value = false;
  }
}

/**
 * 处理表单成功回调
 */
async function handleFormSuccess() {
  await loadUserProfile();
}

onMounted(() => {
  const section = getCurrentSectionFromUrl();
  selectedMenuId.value = resolveAccountSettingMenuId(section);
  updateAccountSettingUrl(selectedMenuId.value);
  loadUserProfile();
});
</script>

<template>
  <Page auto-content-height>
    <div class="flex h-full gap-3 overflow-hidden">
      <!-- 左侧菜单 -->
      <div class="h-full w-1/6 shrink-0 overflow-hidden">
        <CardList
          :items="menuItems"
          :selected-id="selectedMenuId"
          :options="cardListOptions"
          :loading="false"
          class="account-settings-menu"
          @select="handleMenuSelect"
        >
          <template #item="{ item }">
            <div class="flex items-center gap-2 text-sm font-medium">
              <component
                :is="item.icon"
                class="size-4 shrink-0 opacity-70"
              />
              <span>{{ item.name }}</span>
            </div>
          </template>
        </CardList>
      </div>

      <!-- 右侧表单 -->
      <div class="h-full min-h-0 flex-1 overflow-hidden">
        <ElCard
          shadow="never"
          class="account-settings-content flex h-full flex-col !border-none"
        >
          <template #header>
            <div class="card-header">
              <span>
                {{
                  selectedMenuId === 'profile'
                    ? $t('user.basicInfo')
                    : selectedMenuId === 'password'
                      ? $t('user.changePassword')
                      : selectedMenuId === 'device'
                        ? $t('apiToken.deviceManagement')
                        : $t('apiToken.title')
                }}
              </span>
            </div>
          </template>
          <div class="min-h-0 flex-1 overflow-y-auto">
            <template v-if="selectedMenuId === 'profile'">
              <ProfileForm
                :user-profile="userProfile"
                @success="handleFormSuccess"
              />
            </template>

            <template v-else-if="selectedMenuId === 'password'">
              <PasswordForm @success="handleFormSuccess" />
            </template>

            <template v-else-if="selectedMenuId === 'device'">
              <DeviceManagement />
            </template>

            <template v-else-if="selectedMenuId === 'apiToken'">
              <ApiTokenManagement />
            </template>
          </div>
        </ElCard>
      </div>
    </div>
  </Page>
</template>

<style scoped>
.account-settings-menu :deep(.el-card__body) {
  padding: 16px;
}

/* 隐藏搜索和添加按钮 */
.account-settings-menu :deep(.mb-4.flex) {
  display: none;
}

.account-settings-menu :deep(.el-form-item__label) {
  font-weight: 500;
}

.account-settings-content :deep(.el-card__body) {
  display: flex;
  flex: 1;
  flex-direction: column;
  min-height: 0;
  overflow: hidden;
}

.card-header {
  display: flex;
  align-items: center;
  font-size: 16px;
  font-weight: 600;
  color: var(--el-text-color-primary);
}
</style>
