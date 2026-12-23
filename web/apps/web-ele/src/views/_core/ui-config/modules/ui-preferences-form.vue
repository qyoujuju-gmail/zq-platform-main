<script lang="ts" setup>
import type {
  BreadcrumbStyleType,
  BuiltinThemeType,
  ContentCompactType,
  LayoutHeaderMenuAlignType,
  LayoutHeaderModeType,
  LayoutType,
  LightBackgroundType,
  NavigationStyleType,
  PreferencesButtonPositionType,
  ThemeModeType,
} from '@vben/types';

import type { PreferencesConfig } from '#/api/core/ui-config';

import { onMounted, ref, watch } from 'vue';

import {
  Animation,
  Block,
  Breadcrumb,
  BuiltinTheme,
  ColorMode,
  Content,
  Header,
  Layout,
  LightBackground,
  Navigation,
  Radius,
  Sidebar,
  Tabbar,
  Theme,
  Widget,
} from '@vben/layouts/preferences-blocks';
import { $t } from '@vben/locales';
import {
  preferences,
  updatePreferences,
  usePreferences,
} from '@vben/preferences';

import { useDebounceFn } from '@vueuse/core';
import { ElMessage } from 'element-plus';

import {
  getPreferencesConfigApi,
  mergePreferencesConfig,
  updatePreferencesConfigApi,
} from '#/api/core/ui-config';
import { overridesPreferences } from '#/preferences';
import { useAppContextStore } from '#/store/app-context';

defineOptions({ name: 'UIPreferencesForm' });

const appContextStore = useAppContextStore();

// 获取当前应用ID（子应用模式下返回应用ID，主应用模式下返回 undefined）
function getCurrentApplicationId(): string | undefined {
  return appContextStore.currentApp?.id;
}

const loading = ref(false);

const { isDark, isFullContent, isHeaderNav, isMixedNav, isSideMode } =
  usePreferences();

const appLayout = ref<LayoutType>('sidebar-nav');
const appColorGrayMode = ref(false);
const appColorWeakMode = ref(false);
const appContentCompact = ref<ContentCompactType>('wide');
const appPreferencesButtonPosition = ref<PreferencesButtonPositionType>('auto');

const transitionProgress = ref(true);
const transitionName = ref('fade-slide');
const transitionLoading = ref(true);
const transitionEnable = ref(true);

const themeColorPrimary = ref('hsl(212 100% 45%)');
const themeBuiltinType = ref<BuiltinThemeType>('default');
const themeMode = ref<ThemeModeType>('light');
const themeRadius = ref('0.5');
const themeSemiDarkSidebar = ref(false);
const themeSemiDarkHeader = ref(false);
const themeGlassLayout = ref(false);
const themeGlassBlur = ref(16);
const themeGlassOpacity = ref(55);
const themeGlassSidebarOpacity = ref(38);
const themeGlassCard = ref(false);
const themeGlassCardBlur = ref(16);
const themeGlassElBgOpacity = ref(72);
const themeGlassElBgPageOpacity = ref(72);
const themeGlassElFillBlankOpacity = ref(72);
const themeGlassCardOpacity = ref(72);
const themeGlassBgOpacity = ref(72);
const themeGlassOverlay = ref(false);
const themeGlassOverlayBlur = ref(16);
const themeGlassOverlayOpacity = ref(100);
const themeGlassPopperOpacity = ref(100);
const themeGlassMessageOpacity = ref(100);
const themeGlassNotificationOpacity = ref(100);
const themeGlassLoadingOpacity = ref(100);
const themeLayoutShadow = ref(false);
const themeLayoutShadowIntensity = ref(24);
const themeLayoutShadowBlur = ref(16);
const themeLightBackgroundType = ref<LightBackgroundType>('soft-blue');
const themeLightBackgroundFrom = ref('hsla(210, 42%, 96%, 0.72)');
const themeLightBackgroundTo = ref('hsla(210, 32%, 91%, 0.56)');
const themeLightBackgroundAngle = ref(135);
const themeDarkBackgroundType = ref<LightBackgroundType>('default');
const themeDarkBackgroundFrom = ref('hsla(210, 30%, 22%, 0.48)');
const themeDarkBackgroundTo = ref('hsla(210, 25%, 16%, 0.4)');
const themeDarkBackgroundAngle = ref(135);

const sidebarEnable = ref(true);
const sidebarWidth = ref(230);
const sidebarCollapsed = ref(false);
const sidebarCollapsedShowTitle = ref(false);
const sidebarAutoActivateChild = ref(false);
const sidebarExpandOnHover = ref(true);
const sidebarCollapsedButton = ref(true);
const sidebarFixedButton = ref(true);

const headerEnable = ref(true);
const headerMode = ref<LayoutHeaderModeType>('fixed');
const headerMenuAlign = ref<LayoutHeaderMenuAlignType>('start');

const breadcrumbEnable = ref(true);
const breadcrumbShowIcon = ref(true);
const breadcrumbShowHome = ref(true);
const breadcrumbStyleType = ref<BreadcrumbStyleType>('normal');
const breadcrumbHideOnlyOne = ref(false);

const tabbarEnable = ref(true);
const tabbarShowIcon = ref(true);
const tabbarShowMore = ref(true);
const tabbarShowMaximize = ref(true);
const tabbarPersist = ref(true);
const tabbarDraggable = ref(true);
const tabbarWheelable = ref(true);
const tabbarStyleType = ref('chrome');
const tabbarMaxCount = ref(0);
const tabbarMiddleClickToClose = ref(true);

const navigationStyleType = ref<NavigationStyleType>('rounded');
const navigationSplit = ref(true);
const navigationAccordion = ref(true);

const widgetGlobalSearch = ref(true);
const widgetFullscreen = ref(true);
const widgetLanguageToggle = ref(true);
const widgetNotification = ref(true);
const widgetThemeToggle = ref(true);
const widgetSidebarToggle = ref(true);
const widgetLockScreen = ref(true);
const widgetRefresh = ref(true);

function getDefaultConfig() {
  const overrides = overridesPreferences as Record<string, any>;
  return {
    app: {
      layout: overrides.app?.layout || preferences.app.layout || 'sidebar-nav',
      colorGrayMode:
        overrides.app?.colorGrayMode ?? preferences.app.colorGrayMode ?? false,
      colorWeakMode:
        overrides.app?.colorWeakMode ?? preferences.app.colorWeakMode ?? false,
      contentCompact:
        overrides.app?.contentCompact ||
        preferences.app.contentCompact ||
        'wide',
      preferencesButtonPosition:
        overrides.app?.preferencesButtonPosition ||
        preferences.app.preferencesButtonPosition ||
        'auto',
    },
    transition: {
      progress:
        overrides.transition?.progress ??
        preferences.transition.progress ??
        true,
      name:
        overrides.transition?.name ||
        preferences.transition.name ||
        'fade-slide',
      loading:
        overrides.transition?.loading ?? preferences.transition.loading ?? true,
      enable:
        overrides.transition?.enable ?? preferences.transition.enable ?? true,
    },
    theme: {
      colorPrimary:
        overrides.theme?.colorPrimary ||
        preferences.theme.colorPrimary ||
        'hsl(212 100% 45%)',
      builtinType:
        overrides.theme?.builtinType ||
        preferences.theme.builtinType ||
        'default',
      mode: overrides.theme?.mode || preferences.theme.mode || 'light',
      radius: String(
        overrides.theme?.radius || preferences.theme.radius || '0.5',
      ),
      semiDarkSidebar:
        overrides.theme?.semiDarkSidebar ??
        preferences.theme.semiDarkSidebar ??
        false,
      semiDarkHeader:
        overrides.theme?.semiDarkHeader ??
        preferences.theme.semiDarkHeader ??
        false,
      glassLayout:
        overrides.theme?.glassLayout ?? preferences.theme.glassLayout ?? false,
      glassBlur:
        overrides.theme?.glassBlur ?? preferences.theme.glassBlur ?? 20,
      glassOpacity:
        overrides.theme?.glassOpacity ?? preferences.theme.glassOpacity ?? 55,
      glassSidebarOpacity:
        overrides.theme?.glassSidebarOpacity ??
        preferences.theme.glassSidebarOpacity ??
        38,
      glassCard:
        overrides.theme?.glassCard ?? preferences.theme.glassCard ?? false,
      glassCardBlur:
        overrides.theme?.glassCardBlur ?? preferences.theme.glassCardBlur ?? 20,
      glassElBgOpacity:
        overrides.theme?.glassElBgOpacity ??
        preferences.theme.glassElBgOpacity ??
        72,
      glassElBgPageOpacity:
        overrides.theme?.glassElBgPageOpacity ??
        preferences.theme.glassElBgPageOpacity ??
        72,
      glassElFillBlankOpacity:
        overrides.theme?.glassElFillBlankOpacity ??
        preferences.theme.glassElFillBlankOpacity ??
        72,
      glassCardOpacity:
        overrides.theme?.glassCardOpacity ??
        preferences.theme.glassCardOpacity ??
        72,
      glassBgOpacity:
        overrides.theme?.glassBgOpacity ??
        preferences.theme.glassBgOpacity ??
        72,
      glassOverlay:
        overrides.theme?.glassOverlay ??
        preferences.theme.glassOverlay ??
        false,
      glassOverlayBlur:
        overrides.theme?.glassOverlayBlur ??
        preferences.theme.glassOverlayBlur ??
        20,
      glassOverlayOpacity:
        overrides.theme?.glassOverlayOpacity ??
        preferences.theme.glassOverlayOpacity ??
        72,
      glassPopperOpacity:
        overrides.theme?.glassPopperOpacity ??
        preferences.theme.glassPopperOpacity ??
        80,
      glassMessageOpacity:
        overrides.theme?.glassMessageOpacity ??
        preferences.theme.glassMessageOpacity ??
        80,
      glassNotificationOpacity:
        overrides.theme?.glassNotificationOpacity ??
        preferences.theme.glassNotificationOpacity ??
        80,
      glassLoadingOpacity:
        overrides.theme?.glassLoadingOpacity ??
        preferences.theme.glassLoadingOpacity ??
        72,
      layoutShadow:
        overrides.theme?.layoutShadow ??
        preferences.theme.layoutShadow ??
        false,
      layoutShadowIntensity:
        overrides.theme?.layoutShadowIntensity ??
        preferences.theme.layoutShadowIntensity ??
        24,
      layoutShadowBlur:
        overrides.theme?.layoutShadowBlur ??
        preferences.theme.layoutShadowBlur ??
        16,
      lightBackgroundType:
        overrides.theme?.lightBackgroundType ||
        preferences.theme.lightBackgroundType ||
        'soft-blue',
      lightBackgroundFrom:
        overrides.theme?.lightBackgroundFrom ||
        preferences.theme.lightBackgroundFrom ||
        'hsla(210, 42%, 96%, 0.72)',
      lightBackgroundTo:
        overrides.theme?.lightBackgroundTo ||
        preferences.theme.lightBackgroundTo ||
        'hsla(210, 32%, 91%, 0.56)',
      lightBackgroundAngle:
        overrides.theme?.lightBackgroundAngle ??
        preferences.theme.lightBackgroundAngle ??
        135,
      darkBackgroundType:
        overrides.theme?.darkBackgroundType ||
        preferences.theme.darkBackgroundType ||
        'default',
      darkBackgroundFrom:
        overrides.theme?.darkBackgroundFrom ||
        preferences.theme.darkBackgroundFrom ||
        'hsla(210, 30%, 22%, 0.48)',
      darkBackgroundTo:
        overrides.theme?.darkBackgroundTo ||
        preferences.theme.darkBackgroundTo ||
        'hsla(210, 25%, 16%, 0.4)',
      darkBackgroundAngle:
        overrides.theme?.darkBackgroundAngle ??
        preferences.theme.darkBackgroundAngle ??
        135,
    },
    sidebar: {
      enable: overrides.sidebar?.enable ?? preferences.sidebar.enable ?? true,
      width: overrides.sidebar?.width || preferences.sidebar.width || 230,
      collapsed:
        overrides.sidebar?.collapsed ?? preferences.sidebar.collapsed ?? false,
      collapsedShowTitle:
        overrides.sidebar?.collapsedShowTitle ??
        preferences.sidebar.collapsedShowTitle ??
        false,
      autoActivateChild:
        overrides.sidebar?.autoActivateChild ??
        preferences.sidebar.autoActivateChild ??
        false,
      expandOnHover:
        overrides.sidebar?.expandOnHover ??
        preferences.sidebar.expandOnHover ??
        true,
      collapsedButton:
        overrides.sidebar?.collapsedButton ??
        preferences.sidebar.collapsedButton ??
        true,
      fixedButton:
        overrides.sidebar?.fixedButton ??
        preferences.sidebar.fixedButton ??
        true,
    },
    header: {
      enable: overrides.header?.enable ?? preferences.header.enable ?? true,
      mode: overrides.header?.mode || preferences.header.mode || 'fixed',
      menuAlign:
        overrides.header?.menuAlign || preferences.header.menuAlign || 'start',
    },
    breadcrumb: {
      enable:
        overrides.breadcrumb?.enable ?? preferences.breadcrumb.enable ?? true,
      showIcon:
        overrides.breadcrumb?.showIcon ??
        preferences.breadcrumb.showIcon ??
        true,
      showHome:
        overrides.breadcrumb?.showHome ??
        preferences.breadcrumb.showHome ??
        true,
      styleType:
        overrides.breadcrumb?.styleType ||
        preferences.breadcrumb.styleType ||
        'normal',
      hideOnlyOne:
        overrides.breadcrumb?.hideOnlyOne ??
        preferences.breadcrumb.hideOnlyOne ??
        false,
    },
    tabbar: {
      enable: overrides.tabbar?.enable ?? preferences.tabbar.enable ?? true,
      showIcon:
        overrides.tabbar?.showIcon ?? preferences.tabbar.showIcon ?? true,
      showMore:
        overrides.tabbar?.showMore ?? preferences.tabbar.showMore ?? true,
      showMaximize:
        overrides.tabbar?.showMaximize ??
        preferences.tabbar.showMaximize ??
        true,
      persist: overrides.tabbar?.persist ?? preferences.tabbar.persist ?? true,
      draggable:
        overrides.tabbar?.draggable ?? preferences.tabbar.draggable ?? true,
      wheelable:
        overrides.tabbar?.wheelable ?? preferences.tabbar.wheelable ?? true,
      styleType:
        overrides.tabbar?.styleType || preferences.tabbar.styleType || 'chrome',
      maxCount: overrides.tabbar?.maxCount || preferences.tabbar.maxCount || 0,
      middleClickToClose:
        overrides.tabbar?.middleClickToClose ??
        preferences.tabbar.middleClickToClose ??
        true,
    },
    navigation: {
      styleType:
        overrides.navigation?.styleType ||
        preferences.navigation.styleType ||
        'rounded',
      split:
        overrides.navigation?.split ?? preferences.navigation.split ?? true,
      accordion:
        overrides.navigation?.accordion ??
        preferences.navigation.accordion ??
        true,
    },
    widget: {
      globalSearch:
        overrides.widget?.globalSearch ??
        preferences.widget.globalSearch ??
        true,
      fullscreen:
        overrides.widget?.fullscreen ?? preferences.widget.fullscreen ?? true,
      languageToggle:
        overrides.widget?.languageToggle ??
        preferences.widget.languageToggle ??
        true,
      notification:
        overrides.widget?.notification ??
        preferences.widget.notification ??
        true,
      themeToggle:
        overrides.widget?.themeToggle ?? preferences.widget.themeToggle ?? true,
      sidebarToggle:
        overrides.widget?.sidebarToggle ??
        preferences.widget.sidebarToggle ??
        true,
      lockScreen:
        overrides.widget?.lockScreen ?? preferences.widget.lockScreen ?? true,
      refresh: overrides.widget?.refresh ?? preferences.widget.refresh ?? true,
    },
  };
}

async function loadConfig() {
  loading.value = true;
  try {
    const applicationId = getCurrentApplicationId();
    const data = await getPreferencesConfigApi(applicationId);
    const defaults = getDefaultConfig();

    appLayout.value = (data?.app?.layout || defaults.app.layout) as LayoutType;
    appColorGrayMode.value =
      data?.app?.colorGrayMode ?? defaults.app.colorGrayMode;
    appColorWeakMode.value =
      data?.app?.colorWeakMode ?? defaults.app.colorWeakMode;
    appContentCompact.value = (data?.app?.contentCompact ||
      defaults.app.contentCompact) as ContentCompactType;
    appPreferencesButtonPosition.value = (data?.app
      ?.preferencesButtonPosition ||
      defaults.app.preferencesButtonPosition) as PreferencesButtonPositionType;

    transitionProgress.value =
      data?.transition?.progress ?? defaults.transition.progress;
    transitionName.value = data?.transition?.name || defaults.transition.name;
    transitionLoading.value =
      data?.transition?.loading ?? defaults.transition.loading;
    transitionEnable.value =
      data?.transition?.enable ?? defaults.transition.enable;

    themeColorPrimary.value =
      data?.theme?.colorPrimary || defaults.theme.colorPrimary;
    themeBuiltinType.value = (data?.theme?.builtinType ||
      defaults.theme.builtinType) as BuiltinThemeType;
    themeMode.value = (data?.theme?.mode ||
      defaults.theme.mode) as ThemeModeType;
    themeRadius.value = String(data?.theme?.radius || defaults.theme.radius);
    themeSemiDarkSidebar.value =
      data?.theme?.semiDarkSidebar ?? defaults.theme.semiDarkSidebar;
    themeSemiDarkHeader.value =
      data?.theme?.semiDarkHeader ?? defaults.theme.semiDarkHeader;
    themeGlassLayout.value =
      data?.theme?.glassLayout ?? defaults.theme.glassLayout;
    themeGlassBlur.value = data?.theme?.glassBlur ?? defaults.theme.glassBlur;
    themeGlassOpacity.value =
      data?.theme?.glassOpacity ?? defaults.theme.glassOpacity;
    themeGlassSidebarOpacity.value =
      data?.theme?.glassSidebarOpacity ?? defaults.theme.glassSidebarOpacity;
    themeGlassCard.value = data?.theme?.glassCard ?? defaults.theme.glassCard;
    themeGlassCardBlur.value =
      data?.theme?.glassCardBlur ?? defaults.theme.glassCardBlur;
    themeGlassElBgOpacity.value =
      data?.theme?.glassElBgOpacity ?? defaults.theme.glassElBgOpacity;
    themeGlassElBgPageOpacity.value =
      data?.theme?.glassElBgPageOpacity ?? defaults.theme.glassElBgPageOpacity;
    themeGlassElFillBlankOpacity.value =
      data?.theme?.glassElFillBlankOpacity ??
      defaults.theme.glassElFillBlankOpacity;
    themeGlassCardOpacity.value =
      data?.theme?.glassCardOpacity ?? defaults.theme.glassCardOpacity;
    themeGlassBgOpacity.value =
      data?.theme?.glassBgOpacity ?? defaults.theme.glassBgOpacity;
    themeGlassOverlay.value =
      data?.theme?.glassOverlay ?? defaults.theme.glassOverlay;
    themeGlassOverlayBlur.value =
      data?.theme?.glassOverlayBlur ?? defaults.theme.glassOverlayBlur;
    themeGlassOverlayOpacity.value =
      data?.theme?.glassOverlayOpacity ?? defaults.theme.glassOverlayOpacity;
    themeGlassPopperOpacity.value =
      data?.theme?.glassPopperOpacity ?? defaults.theme.glassPopperOpacity;
    themeGlassMessageOpacity.value =
      data?.theme?.glassMessageOpacity ?? defaults.theme.glassMessageOpacity;
    themeGlassNotificationOpacity.value =
      data?.theme?.glassNotificationOpacity ??
      defaults.theme.glassNotificationOpacity;
    themeGlassLoadingOpacity.value =
      data?.theme?.glassLoadingOpacity ?? defaults.theme.glassLoadingOpacity;
    themeLayoutShadow.value =
      data?.theme?.layoutShadow ?? defaults.theme.layoutShadow;
    themeLayoutShadowIntensity.value =
      data?.theme?.layoutShadowIntensity ??
      defaults.theme.layoutShadowIntensity;
    themeLayoutShadowBlur.value =
      data?.theme?.layoutShadowBlur ?? defaults.theme.layoutShadowBlur;
    themeLightBackgroundType.value = (data?.theme?.lightBackgroundType ||
      defaults.theme.lightBackgroundType) as LightBackgroundType;
    themeLightBackgroundFrom.value =
      data?.theme?.lightBackgroundFrom || defaults.theme.lightBackgroundFrom;
    themeLightBackgroundTo.value =
      data?.theme?.lightBackgroundTo || defaults.theme.lightBackgroundTo;
    themeLightBackgroundAngle.value =
      data?.theme?.lightBackgroundAngle ?? defaults.theme.lightBackgroundAngle;
    themeDarkBackgroundType.value = (data?.theme?.darkBackgroundType ||
      defaults.theme.darkBackgroundType) as LightBackgroundType;
    themeDarkBackgroundFrom.value =
      data?.theme?.darkBackgroundFrom || defaults.theme.darkBackgroundFrom;
    themeDarkBackgroundTo.value =
      data?.theme?.darkBackgroundTo || defaults.theme.darkBackgroundTo;
    themeDarkBackgroundAngle.value =
      data?.theme?.darkBackgroundAngle ?? defaults.theme.darkBackgroundAngle;

    sidebarEnable.value = data?.sidebar?.enable ?? defaults.sidebar.enable;
    sidebarWidth.value = data?.sidebar?.width || defaults.sidebar.width;
    sidebarCollapsed.value =
      data?.sidebar?.collapsed ?? defaults.sidebar.collapsed;
    sidebarCollapsedShowTitle.value =
      data?.sidebar?.collapsedShowTitle ?? defaults.sidebar.collapsedShowTitle;
    sidebarAutoActivateChild.value =
      data?.sidebar?.autoActivateChild ?? defaults.sidebar.autoActivateChild;
    sidebarExpandOnHover.value =
      data?.sidebar?.expandOnHover ?? defaults.sidebar.expandOnHover;
    sidebarCollapsedButton.value =
      data?.sidebar?.collapsedButton ?? defaults.sidebar.collapsedButton;
    sidebarFixedButton.value =
      data?.sidebar?.fixedButton ?? defaults.sidebar.fixedButton;

    headerEnable.value = data?.header?.enable ?? defaults.header.enable;
    headerMode.value = (data?.header?.mode ||
      defaults.header.mode) as LayoutHeaderModeType;
    headerMenuAlign.value = (data?.header?.menuAlign ||
      defaults.header.menuAlign) as LayoutHeaderMenuAlignType;

    breadcrumbEnable.value =
      data?.breadcrumb?.enable ?? defaults.breadcrumb.enable;
    breadcrumbShowIcon.value =
      data?.breadcrumb?.showIcon ?? defaults.breadcrumb.showIcon;
    breadcrumbShowHome.value =
      data?.breadcrumb?.showHome ?? defaults.breadcrumb.showHome;
    breadcrumbStyleType.value = (data?.breadcrumb?.styleType ||
      defaults.breadcrumb.styleType) as BreadcrumbStyleType;
    breadcrumbHideOnlyOne.value =
      data?.breadcrumb?.hideOnlyOne ?? defaults.breadcrumb.hideOnlyOne;

    tabbarEnable.value = data?.tabbar?.enable ?? defaults.tabbar.enable;
    tabbarShowIcon.value = data?.tabbar?.showIcon ?? defaults.tabbar.showIcon;
    tabbarShowMore.value = data?.tabbar?.showMore ?? defaults.tabbar.showMore;
    tabbarShowMaximize.value =
      data?.tabbar?.showMaximize ?? defaults.tabbar.showMaximize;
    tabbarPersist.value = data?.tabbar?.persist ?? defaults.tabbar.persist;
    tabbarDraggable.value =
      data?.tabbar?.draggable ?? defaults.tabbar.draggable;
    tabbarWheelable.value =
      data?.tabbar?.wheelable ?? defaults.tabbar.wheelable;
    tabbarStyleType.value =
      data?.tabbar?.styleType || defaults.tabbar.styleType;
    tabbarMaxCount.value = data?.tabbar?.maxCount || defaults.tabbar.maxCount;
    tabbarMiddleClickToClose.value =
      data?.tabbar?.middleClickToClose ?? defaults.tabbar.middleClickToClose;

    navigationStyleType.value = (data?.navigation?.styleType ||
      defaults.navigation.styleType) as NavigationStyleType;
    navigationSplit.value =
      data?.navigation?.split ?? defaults.navigation.split;
    navigationAccordion.value =
      data?.navigation?.accordion ?? defaults.navigation.accordion;

    widgetGlobalSearch.value =
      data?.widget?.globalSearch ?? defaults.widget.globalSearch;
    widgetFullscreen.value =
      data?.widget?.fullscreen ?? defaults.widget.fullscreen;
    widgetLanguageToggle.value =
      data?.widget?.languageToggle ?? defaults.widget.languageToggle;
    widgetNotification.value =
      data?.widget?.notification ?? defaults.widget.notification;
    widgetThemeToggle.value =
      data?.widget?.themeToggle ?? defaults.widget.themeToggle;
    widgetSidebarToggle.value =
      data?.widget?.sidebarToggle ?? defaults.widget.sidebarToggle;
    widgetLockScreen.value =
      data?.widget?.lockScreen ?? defaults.widget.lockScreen;
    widgetRefresh.value = data?.widget?.refresh ?? defaults.widget.refresh;
  } catch {
    const defaults = getDefaultConfig();
    appLayout.value = defaults.app.layout as LayoutType;
  } finally {
    loading.value = false;
    applyPreferences();
  }
}

function buildConfig(): PreferencesConfig {
  return {
    app: {
      layout: appLayout.value,
      colorGrayMode: appColorGrayMode.value,
      colorWeakMode: appColorWeakMode.value,
      contentCompact: appContentCompact.value,
      preferencesButtonPosition: appPreferencesButtonPosition.value,
    },
    transition: {
      progress: transitionProgress.value,
      name: transitionName.value,
      loading: transitionLoading.value,
      enable: transitionEnable.value,
    },
    theme: {
      colorPrimary: themeColorPrimary.value,
      builtinType: themeBuiltinType.value,
      mode: themeMode.value,
      radius: themeRadius.value,
      semiDarkSidebar: themeSemiDarkSidebar.value,
      semiDarkHeader: themeSemiDarkHeader.value,
      glassLayout: themeGlassLayout.value,
      glassBlur: themeGlassBlur.value,
      glassOpacity: themeGlassOpacity.value,
      glassSidebarOpacity: themeGlassSidebarOpacity.value,
      glassCard: themeGlassCard.value,
      glassCardBlur: themeGlassCardBlur.value,
      glassElBgOpacity: themeGlassElBgOpacity.value,
      glassElBgPageOpacity: themeGlassElBgPageOpacity.value,
      glassElFillBlankOpacity: themeGlassElFillBlankOpacity.value,
      glassCardOpacity: themeGlassCardOpacity.value,
      glassBgOpacity: themeGlassBgOpacity.value,
      glassOverlay: themeGlassOverlay.value,
      glassOverlayBlur: themeGlassOverlayBlur.value,
      glassOverlayOpacity: themeGlassOverlayOpacity.value,
      glassPopperOpacity: themeGlassPopperOpacity.value,
      glassMessageOpacity: themeGlassMessageOpacity.value,
      glassNotificationOpacity: themeGlassNotificationOpacity.value,
      glassLoadingOpacity: themeGlassLoadingOpacity.value,
      layoutShadow: themeLayoutShadow.value,
      layoutShadowIntensity: themeLayoutShadowIntensity.value,
      layoutShadowBlur: themeLayoutShadowBlur.value,
      lightBackgroundType: themeLightBackgroundType.value,
      lightBackgroundFrom: themeLightBackgroundFrom.value,
      lightBackgroundTo: themeLightBackgroundTo.value,
      lightBackgroundAngle: themeLightBackgroundAngle.value,
      darkBackgroundType: themeDarkBackgroundType.value,
      darkBackgroundFrom: themeDarkBackgroundFrom.value,
      darkBackgroundTo: themeDarkBackgroundTo.value,
      darkBackgroundAngle: themeDarkBackgroundAngle.value,
    },
    sidebar: {
      enable: sidebarEnable.value,
      width: sidebarWidth.value,
      collapsed: sidebarCollapsed.value,
      collapsedShowTitle: sidebarCollapsedShowTitle.value,
      autoActivateChild: sidebarAutoActivateChild.value,
      expandOnHover: sidebarExpandOnHover.value,
      collapsedButton: sidebarCollapsedButton.value,
      fixedButton: sidebarFixedButton.value,
    },
    header: {
      enable: headerEnable.value,
      mode: headerMode.value,
      menuAlign: headerMenuAlign.value,
    },
    breadcrumb: {
      enable: breadcrumbEnable.value,
      showIcon: breadcrumbShowIcon.value,
      showHome: breadcrumbShowHome.value,
      styleType: breadcrumbStyleType.value,
      hideOnlyOne: breadcrumbHideOnlyOne.value,
    },
    tabbar: {
      enable: tabbarEnable.value,
      showIcon: tabbarShowIcon.value,
      showMore: tabbarShowMore.value,
      showMaximize: tabbarShowMaximize.value,
      persist: tabbarPersist.value,
      draggable: tabbarDraggable.value,
      wheelable: tabbarWheelable.value,
      styleType: tabbarStyleType.value,
      maxCount: tabbarMaxCount.value,
      middleClickToClose: tabbarMiddleClickToClose.value,
    },
    navigation: {
      styleType: navigationStyleType.value,
      split: navigationSplit.value,
      accordion: navigationAccordion.value,
    },
    widget: {
      globalSearch: widgetGlobalSearch.value,
      fullscreen: widgetFullscreen.value,
      languageToggle: widgetLanguageToggle.value,
      notification: widgetNotification.value,
      themeToggle: widgetThemeToggle.value,
      sidebarToggle: widgetSidebarToggle.value,
      lockScreen: widgetLockScreen.value,
      refresh: widgetRefresh.value,
    },
  };
}

function applyPreferences() {
  const config = buildConfig();
  updatePreferences({
    app: config.app,
    transition: config.transition,
    theme: config.theme,
    sidebar: config.sidebar,
    header: config.header,
    breadcrumb: config.breadcrumb,
    tabbar: config.tabbar,
    navigation: config.navigation,
    widget: config.widget,
  });
}

/** 编辑时即时预览，滑块等连续操作做防抖 */
const applyPreferencesDebounced = useDebounceFn(() => {
  if (loading.value) return;
  applyPreferences();
}, 80);

watch(
  () => buildConfig(),
  () => {
    if (loading.value) return;
    applyPreferencesDebounced();
  },
  { deep: true },
);

async function save() {
  if (loading.value) return;
  try {
    applyPreferences();

    const applicationId = getCurrentApplicationId();
    const currentConfig = (await getPreferencesConfigApi(applicationId)) ?? {};
    const newConfig = mergePreferencesConfig(currentConfig, buildConfig());
    await updatePreferencesConfigApi(newConfig, applicationId);
    ElMessage.success($t('ui-config.saveSuccess'));
  } catch {
    ElMessage.error($t('ui-config.saveError'));
  }
}

function reset() {
  loadConfig();
}

defineExpose({ reset, save });

onMounted(() => {
  loadConfig();
});
</script>

<template>
  <div v-loading="loading" class="grid grid-cols-3 gap-6 p-4">
    <!-- 外观 -->
    <div class="preferences-column">
      <Block :title="$t('preferences.theme.title')">
        <Theme
          v-model="themeMode"
          v-model:theme-glass-layout="themeGlassLayout"
          v-model:theme-glass-blur="themeGlassBlur"
          v-model:theme-glass-opacity="themeGlassOpacity"
          v-model:theme-glass-sidebar-opacity="themeGlassSidebarOpacity"
          v-model:theme-glass-card="themeGlassCard"
          v-model:theme-glass-card-blur="themeGlassCardBlur"
          v-model:theme-glass-el-bg-opacity="themeGlassElBgOpacity"
          v-model:theme-glass-el-bg-page-opacity="themeGlassElBgPageOpacity"
          v-model:theme-glass-el-fill-blank-opacity="
            themeGlassElFillBlankOpacity
          "
          v-model:theme-glass-card-opacity="themeGlassCardOpacity"
          v-model:theme-glass-bg-opacity="themeGlassBgOpacity"
          v-model:theme-glass-overlay="themeGlassOverlay"
          v-model:theme-glass-overlay-blur="themeGlassOverlayBlur"
          v-model:theme-glass-overlay-opacity="themeGlassOverlayOpacity"
          v-model:theme-glass-popper-opacity="themeGlassPopperOpacity"
          v-model:theme-glass-message-opacity="themeGlassMessageOpacity"
          v-model:theme-glass-notification-opacity="
            themeGlassNotificationOpacity
          "
          v-model:theme-glass-loading-opacity="themeGlassLoadingOpacity"
          v-model:theme-layout-shadow="themeLayoutShadow"
          v-model:theme-layout-shadow-blur="themeLayoutShadowBlur"
          v-model:theme-layout-shadow-intensity="themeLayoutShadowIntensity"
          v-model:theme-semi-dark-sidebar="themeSemiDarkSidebar"
          v-model:theme-semi-dark-header="themeSemiDarkHeader"
        />
      </Block>

      <Block :title="$t('preferences.theme.builtin.title')">
        <BuiltinTheme
          v-model="themeBuiltinType"
          v-model:theme-color-primary="themeColorPrimary"
          :is-dark="isDark"
        />
      </Block>

      <Block
        v-if="!isDark"
        :title="$t('preferences.theme.lightBackground.title')"
      >
        <LightBackground
          v-model="themeLightBackgroundType"
          v-model:background-angle="themeLightBackgroundAngle"
          v-model:background-from="themeLightBackgroundFrom"
          v-model:background-to="themeLightBackgroundTo"
          mode="light"
        />
      </Block>
      <Block
        v-else
        :title="$t('preferences.theme.darkBackground.title')"
      >
        <LightBackground
          v-model="themeDarkBackgroundType"
          v-model:background-angle="themeDarkBackgroundAngle"
          v-model:background-from="themeDarkBackgroundFrom"
          v-model:background-to="themeDarkBackgroundTo"
          mode="dark"
        />
      </Block>

      <Block :title="$t('preferences.animation.title')">
        <Animation
          v-model:transition-enable="transitionEnable"
          v-model:transition-loading="transitionLoading"
          v-model:transition-name="transitionName"
          v-model:transition-progress="transitionProgress"
        />
      </Block>

      <Block :title="$t('preferences.theme.radius')">
        <Radius v-model="themeRadius" />
      </Block>

      <Block :title="$t('preferences.other')">
        <ColorMode
          v-model:app-color-gray-mode="appColorGrayMode"
          v-model:app-color-weak-mode="appColorWeakMode"
        />
      </Block>
    </div>

    <!-- 布局 -->
    <div class="preferences-column">
      <Block :title="$t('preferences.layout')">
        <Layout v-model="appLayout" />
      </Block>

      <Block :title="$t('preferences.content')">
        <Content v-model="appContentCompact" />
      </Block>

      <Block :title="$t('preferences.sidebar.title')">
        <Sidebar
          v-model:sidebar-enable="sidebarEnable"
          v-model:sidebar-width="sidebarWidth"
          v-model:sidebar-collapsed="sidebarCollapsed"
          v-model:sidebar-collapsed-show-title="sidebarCollapsedShowTitle"
          v-model:sidebar-auto-activate-child="sidebarAutoActivateChild"
          v-model:sidebar-expand-on-hover="sidebarExpandOnHover"
          v-model:sidebar-collapsed-button="sidebarCollapsedButton"
          v-model:sidebar-fixed-button="sidebarFixedButton"
          :current-layout="appLayout"
          :disabled="!isSideMode"
        />
      </Block>

      <Block :title="$t('preferences.header.title')">
        <Header
          v-model:header-enable="headerEnable"
          v-model:header-mode="headerMode"
          v-model:header-menu-align="headerMenuAlign"
          :disabled="isFullContent"
        />
      </Block>

      <Block :title="$t('preferences.navigationMenu.title')">
        <Navigation
          v-model:navigation-style-type="navigationStyleType"
          v-model:navigation-split="navigationSplit"
          v-model:navigation-accordion="navigationAccordion"
          :disabled="isFullContent"
          :disabled-navigation-split="!isMixedNav"
        />
      </Block>
    </div>

    <!-- 布局（续） -->
    <div class="preferences-column">
      <Block :title="$t('preferences.breadcrumb.title')">
        <Breadcrumb
          v-model:breadcrumb-enable="breadcrumbEnable"
          v-model:breadcrumb-show-icon="breadcrumbShowIcon"
          v-model:breadcrumb-show-home="breadcrumbShowHome"
          v-model:breadcrumb-style-type="breadcrumbStyleType"
          v-model:breadcrumb-hide-only-one="breadcrumbHideOnlyOne"
          :disabled="
            isFullContent || isMixedNav || isHeaderNav || !headerEnable
          "
        />
      </Block>

      <Block :title="$t('preferences.tabbar.title')">
        <Tabbar
          v-model:tabbar-enable="tabbarEnable"
          v-model:tabbar-show-icon="tabbarShowIcon"
          v-model:tabbar-show-more="tabbarShowMore"
          v-model:tabbar-show-maximize="tabbarShowMaximize"
          v-model:tabbar-persist="tabbarPersist"
          v-model:tabbar-draggable="tabbarDraggable"
          v-model:tabbar-wheelable="tabbarWheelable"
          v-model:tabbar-style-type="tabbarStyleType"
          v-model:tabbar-max-count="tabbarMaxCount"
          v-model:tabbar-middle-click-to-close="tabbarMiddleClickToClose"
        />
      </Block>

      <Block :title="$t('preferences.widget.title')">
        <Widget
          v-model:app-preferences-button-position="appPreferencesButtonPosition"
          v-model:widget-fullscreen="widgetFullscreen"
          v-model:widget-global-search="widgetGlobalSearch"
          v-model:widget-language-toggle="widgetLanguageToggle"
          v-model:widget-lock-screen="widgetLockScreen"
          v-model:widget-notification="widgetNotification"
          v-model:widget-refresh="widgetRefresh"
          v-model:widget-sidebar-toggle="widgetSidebarToggle"
          v-model:widget-theme-toggle="widgetThemeToggle"
        />
      </Block>
    </div>
  </div>
</template>

<style scoped>
.preferences-column {
  min-width: 0;
}
</style>
