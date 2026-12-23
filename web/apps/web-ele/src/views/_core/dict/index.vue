<script lang="ts" setup>
import type { Dict } from '#/api/core/dict';

import { ref } from 'vue';

import { $t } from '@vben/locales';

import { FuPage } from '#/components/fu-page';

import DictItemList from './modules/dict-item-list.vue';
import DictItemToolbar from './modules/dict-item-toolbar.vue';
import DictList from './modules/dict-list.vue';

defineOptions({ name: 'SystemDict' });

const currentDict = ref<Dict>();
const searchKeyword = ref('');
const hasPendingChanges = ref(false);
const savingAll = ref(false);
const dictItemListRef = ref<InstanceType<typeof DictItemList>>();

function onDictSelect(dict: Dict | undefined) {
  currentDict.value = dict;
  searchKeyword.value = '';
}

function handleAddDictItem() {
  dictItemListRef.value?.onAddDictItem();
}

function handleDictItemImported() {
  dictItemListRef.value?.reload();
}

function handleSaveAll() {
  dictItemListRef.value?.saveAll();
}
</script>

<template>
  <FuPage
    auto-content-height
    :left-padding="false"
    :right-padding="false"
    :left-width="250"
    :right-use-scrollbar="false"
  >
    <template #left>
      <div class="h-full px-4 py-4">
        <DictList @select="onDictSelect" />
      </div>
    </template>

    <template #right-header>
      <div class="flex w-full items-center justify-between gap-3">
        <span class="truncate text-sm font-medium">
          {{ $t('dict.itemName') }}
        </span>
        <DictItemToolbar
          v-model:search-keyword="searchKeyword"
          :dict-id="currentDict?.id"
          :dict-code="currentDict?.code"
          :has-pending-changes="hasPendingChanges"
          :saving-all="savingAll"
          @add="handleAddDictItem"
          @imported="handleDictItemImported"
          @save-all="handleSaveAll"
        />
      </div>
    </template>

    <template #right>
      <DictItemList
        ref="dictItemListRef"
        v-model:search-keyword="searchKeyword"
        :dict-id="currentDict?.id"
        @pending-changes="hasPendingChanges = $event"
        @saving-all-changes="savingAll = $event"
      />
    </template>
  </FuPage>
</template>
