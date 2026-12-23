<script setup lang="ts">
import type { CSSProperties } from 'vue';

import { computed, ref, watch } from 'vue';
import { useRouter } from 'vue-router';

import { $t } from '@vben/locales';
import { preferences } from '@vben/preferences';
import { useUserStore } from '@vben/stores';

import {
  cloudIcon,
  documentsIcon,
  homeIcon,
  myAudioIcon,
  myFilesIcon,
  myImagesIcon,
  myVideosIcon,
  recentIcon,
  sharedIcon,
  trashIcon,
} from '#/assets/file-icons';
import { getFileUrl } from '#/composables/useFileUrl';
import { generateAvatarGradient, generateAvatarText } from '#/utils/avatar';

import {
  type LayoutViewMode,
  useFileManager,
} from '../composables/useFileManager';

const { navigateToFolder, setLayoutView, layoutView } = useFileManager();
const userStore = useUserStore();
const router = useRouter();

const isTrash = computed(() => layoutView.value === 'trash');
const isShared = computed(() => layoutView.value === 'shared');
const isFiles = computed(() => layoutView.value === 'files');
const isRecent = computed(() => layoutView.value === 'recent');

const userName = computed(
  () =>
    userStore.userInfo?.realName || userStore.userInfo?.username || '',
);

const avatarUrl = ref('');
const avatarInitials = computed(() => generateAvatarText(userName.value));
const fallbackAvatarStyle = computed<CSSProperties>(() => ({
  background: generateAvatarGradient(userName.value),
  color: '#ffffff',
  fontWeight: 600,
}));

watch(
  () => userStore.userInfo?.avatar,
  async (avatarPath) => {
    avatarUrl.value = avatarPath ? await getFileUrl(avatarPath) : '';
  },
  { immediate: true },
);

function handleAvatarError() {
  avatarUrl.value = '';
}

const libraryNavItems: Array<{
  view: LayoutViewMode;
  labelKey: string;
  icon: string;
}> = [
  { view: 'videos', labelKey: 'file-manager.myVideos', icon: myVideosIcon },
  { view: 'images', labelKey: 'file-manager.myImages', icon: myImagesIcon },
  { view: 'audio', labelKey: 'file-manager.myAudio', icon: myAudioIcon },
  {
    view: 'documents',
    labelKey: 'file-manager.myDocuments',
    icon: documentsIcon,
  },
];

const handleOpenTrash = () => {
  setLayoutView('trash');
};

const handleOpenFiles = () => {
  setLayoutView('files');
  navigateToFolder(null, $t('file-manager.myFiles'), [
    { id: null, name: $t('file-manager.myFiles') },
  ]);
};

const handleOpenShared = () => {
  setLayoutView('shared');
  navigateToFolder(null, $t('file-manager.sharedWithMe'), [
    { id: null, name: $t('file-manager.sharedWithMe') },
  ]);
};

const handleOpenRecent = () => {
  setLayoutView('recent');
};

const handleOpenLibrary = (view: LayoutViewMode) => {
  setLayoutView(view);
};

const handleBackHome = () => {
  const homePath =
    userStore.userInfo?.homePath || preferences.app.defaultHomePath || '/';
  router.push(homePath);
};

/** 兼容旧调用：侧栏目录树已隐藏 */
const refreshTree = () => {};

defineExpose({ refreshTree });
</script>

<template>
  <div class="flex h-full flex-col">
    <div
      class="text-foreground flex shrink-0 items-center gap-2.5 px-4 py-4 text-sm font-bold"
    >
      <img :src="cloudIcon" class="file-nav-icon size-9 object-contain" alt="" />
      {{ $t('file-manager.fileManagement') }}
    </div>

    <div class="min-h-0 flex-1 overflow-y-auto">
      <button
        type="button"
        class="file-nav-item mx-2 mb-1.5 flex w-[calc(100%-1rem)] items-center gap-2.5 rounded-lg px-3 py-2.5 text-left text-sm transition-colors"
        :class="
          isFiles
            ? 'bg-primary/10 text-primary'
            : 'text-foreground hover:bg-accent'
        "
        @click="handleOpenFiles"
      >
        <img
          :src="myFilesIcon"
          class="file-nav-icon size-6 shrink-0 object-contain"
          alt=""
        />
        {{ $t('file-manager.myFiles') }}
      </button>

      <button
        type="button"
        class="file-nav-item mx-2 mb-1.5 flex w-[calc(100%-1rem)] items-center gap-2.5 rounded-lg px-3 py-2.5 text-left text-sm transition-colors"
        :class="
          isShared
            ? 'bg-primary/10 text-primary'
            : 'text-foreground hover:bg-accent'
        "
        @click="handleOpenShared"
      >
        <img
          :src="sharedIcon"
          class="file-nav-icon size-6 shrink-0 object-contain"
          alt=""
        />
        {{ $t('file-manager.sharedWithMe') }}
      </button>

      <button
        type="button"
        class="file-nav-item mx-2 mb-1.5 flex w-[calc(100%-1rem)] items-center gap-2.5 rounded-lg px-3 py-2.5 text-left text-sm transition-colors"
        :class="
          isRecent
            ? 'bg-primary/10 text-primary'
            : 'text-foreground hover:bg-accent'
        "
        @click="handleOpenRecent"
      >
        <img
          :src="recentIcon"
          class="file-nav-icon size-6 shrink-0 object-contain"
          alt=""
        />
        {{ $t('file-manager.recentOpened') }}
      </button>

      <div
        class="text-muted-foreground mx-2 mb-1.5 mt-3 px-3 text-xs font-semibold tracking-wide"
      >
        {{ $t('file-manager.libraryCategory') }}
      </div>
      <button
        v-for="item in libraryNavItems"
        :key="item.view"
        type="button"
        class="file-nav-item mx-2 mb-1.5 flex w-[calc(100%-1rem)] items-center gap-2.5 rounded-lg px-3 py-2.5 text-left text-sm transition-colors"
        :class="
          layoutView === item.view
            ? 'bg-primary/10 text-primary'
            : 'text-foreground hover:bg-accent'
        "
        @click="handleOpenLibrary(item.view)"
      >
        <img
          :src="item.icon"
          class="file-nav-icon size-6 shrink-0 object-contain"
          alt=""
        />
        {{ $t(item.labelKey) }}
      </button>
    </div>

    <div class="mx-2 mb-3 mt-2 flex shrink-0 flex-col gap-2">
      <button
        type="button"
        class="file-nav-item border-border flex items-center gap-2.5 rounded-lg border px-3 py-2.5 text-left text-sm transition-colors"
        :class="
          isTrash
            ? 'bg-primary/10 text-primary'
            : 'text-foreground hover:bg-accent'
        "
        @click="handleOpenTrash"
      >
        <img
          :src="trashIcon"
          class="file-nav-icon size-6 shrink-0 object-contain"
          alt=""
        />
        {{ $t('file-manager.trash') }}
      </button>

      <button
        type="button"
        class="file-nav-item border-border text-foreground hover:bg-accent flex items-center gap-2.5 rounded-lg border px-3 py-2.5 text-left text-sm transition-colors"
        @click="handleBackHome"
      >
        <img
          :src="homeIcon"
          class="file-nav-icon size-6 shrink-0 object-contain"
          alt=""
        />
        {{ $t('file-manager.backToHome') }}
      </button>

      <!-- 暂不显示用户信息
      <div
        v-if="userName"
        class="flex items-center gap-2.5 rounded-lg px-3 py-2"
      >
        <div class="relative size-8 shrink-0">
          <img
            v-if="avatarUrl"
            :src="avatarUrl"
            :alt="userName"
            class="size-full rounded-full object-cover"
            @error="handleAvatarError"
          />
          <div
            v-else
            class="flex size-full items-center justify-center rounded-full text-xs"
            :style="fallbackAvatarStyle"
          >
            {{ avatarInitials }}
          </div>
          <span
            class="border-background absolute bottom-0 right-0 size-2.5 rounded-full border-2 bg-green-500"
          />
        </div>
        <span class="text-foreground min-w-0 flex-1 truncate text-sm font-medium">
          {{ userName }}
        </span>
      </div>
      -->
    </div>
  </div>
</template>

<style scoped>
.file-nav-icon {
  filter: drop-shadow(0 1px 1px rgb(0 0 0 / 8%));
}
</style>
