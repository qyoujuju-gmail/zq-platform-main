<template>
  <view class="login-page" :style="themeVars">
    <!-- 检查登录状态时显示加载 -->
    <view v-if="checkingAuth" class="auth-checking">
      <zq-loading type="zq" />
    </view>

    <template v-else>
      <!-- 动画背景 -->
      <view class="bg-decoration">
        <view class="bg-circle bg-circle-1"></view>
        <view class="bg-circle bg-circle-2"></view>
        <view class="bg-circle bg-circle-3"></view>
      </view>

      <!-- 顶部Logo区域 -->
      <view class="login-header">
        <view class="logo-container">
          <view class="logo-wrapper">
            <image src="/static/logo.png" mode="aspectFit" class="logo-image" />
          </view>
          <text class="app-name">{{ config.APP_NAME }}</text>
        </view>
        <view class="welcome-text">
          <text class="welcome-title">{{ getGreeting() }}</text>
          <text class="welcome-subtitle">{{ t('auth.loginSubtitle') }}</text>
        </view>
      </view>

      <!-- 登录卡片 -->
      <view class="login-card">
        <view v-if="smsLoginEnabled" class="login-tabs">
          <view
            class="login-tab"
            :class="{ 'login-tab--active': loginMode === 'password' }"
            @click="switchToPasswordLogin"
          >
            {{ t('auth.passwordLogin') }}
          </view>
          <view
            class="login-tab"
            :class="{ 'login-tab--active': loginMode === 'sms' }"
            @click="switchToSmsLogin"
          >
            {{ t('auth.smsLogin') }}
          </view>
        </view>

        <!-- 密码登录 -->
        <view v-if="loginMode === 'password'" class="login-form">

          <!-- 用户名输入 -->
          <view class="form-item">
            <view class="input-label">
              <zq-icon name="user" :size="16" color="var(--color-text-secondary)" />
              <text class="label-text">{{ t('auth.username') }}</text>
            </view>
            <view class="input-wrapper" :class="{ 'input-focus': usernameFocus, 'input-error': usernameError }">
              <input
                v-model="formData.username"
                class="form-input"
                type="text"
                :placeholder="t('auth.usernamePlaceholder')"
                :placeholder-style="placeholderStyle"
                @focus="usernameFocus = true; usernameError = ''"
                @blur="usernameFocus = false; syncPasswordCaptchaRequired()"
                @confirm="focusPassword"
              />
              <view v-if="formData.username" class="input-clear" @click="formData.username = ''">
                <zq-icon name="x-circle" :size="18" color="var(--color-text-placeholder)" />
              </view>
            </view>
            <text v-if="usernameError" class="error-text">{{ usernameError }}</text>
          </view>

          <!-- 密码输入 -->
          <view class="form-item">
            <view class="input-label">
              <zq-icon name="lock" :size="16" color="var(--color-text-secondary)" />
              <text class="label-text">{{ t('auth.password') }}</text>
            </view>
            <view class="input-wrapper" :class="{ 'input-focus': passwordFocus, 'input-error': passwordError }">
              <input
                ref="passwordInput"
                v-model="formData.password"
                class="form-input"
                :type="showPassword ? 'text' : 'password'"
                :placeholder="t('auth.passwordPlaceholder')"
                :placeholder-style="placeholderStyle"
                :password="!showPassword"
                @focus="passwordFocus = true; passwordError = ''"
                @blur="passwordFocus = false"
                @confirm="handleLogin"
              />
              <view class="input-action" @click="showPassword = !showPassword">
                <zq-icon :name="showPassword ? 'eye' : 'eye-off'" :size="20" color="var(--color-text-placeholder)" />
              </view>
            </view>
            <text v-if="passwordError" class="error-text">{{ passwordError }}</text>
          </view>

          <view v-if="passwordCaptchaRequired" class="form-item">
            <view class="input-label">
              <zq-icon name="shield" :size="16" color="var(--color-text-secondary)" />
              <text class="label-text">{{ t('auth.captcha') }}</text>
            </view>
            <view class="captcha-row">
              <image
                v-if="captchaImage"
                :src="captchaImage"
                class="captcha-image"
                mode="aspectFit"
                @click="refreshCaptcha"
              />
              <view v-else class="captcha-placeholder" @click="refreshCaptcha">
                <text>{{ captchaLoading ? t('common.loading') : '—' }}</text>
              </view>
              <view class="input-wrapper captcha-input" :class="{ 'input-focus': captchaFocus, 'input-error': captchaError }">
                <input
                  v-model="formData.captchaCode"
                  class="form-input"
                  type="text"
                  maxlength="6"
                  :placeholder="t('auth.captchaPlaceholder')"
                  :placeholder-style="placeholderStyle"
                  @focus="captchaFocus = true; captchaError = ''"
                  @blur="captchaFocus = false"
                />
              </view>
            </view>
            <text v-if="captchaError" class="error-text">{{ captchaError }}</text>
          </view>

          <!-- 记住我和忘记密码 -->
          <view class="form-options">
            <view class="remember-me" @click="formData.rememberMe = !formData.rememberMe">
              <view class="checkbox" :class="{ 'checkbox-checked': formData.rememberMe }">
                <zq-icon v-if="formData.rememberMe" name="check" :size="14" color="#ffffff" />
              </view>
              <text class="remember-text">{{ t('auth.rememberMe') }}</text>
            </view>
            <text class="forgot-password">{{ t('auth.forgotPassword') }}</text>
          </view>

          <!-- 登录按钮 -->
          <view class="login-btn-wrapper">
            <button
              class="login-btn"
              :class="{ 'login-btn-loading': loading }"
              :disabled="loading"
              @click="handleLogin"
            >
              <view v-if="loading" class="btn-loading">
                <view class="loading-spinner"></view>
              </view>
              <text class="login-btn-text">{{ loading ? t('common.loading') : t('auth.login') }}</text>
            </button>
          </view>
        </view>

        <!-- 短信登录 -->
        <view v-else class="login-form">

          <view class="form-item">
            <view class="input-label">
              <zq-icon name="phone" :size="16" color="var(--color-text-secondary)" />
              <text class="label-text">{{ t('auth.mobile') }}</text>
            </view>
            <view class="input-wrapper" :class="{ 'input-focus': mobileFocus, 'input-error': mobileError }">
              <input
                v-model="smsFormData.mobile"
                class="form-input"
                type="number"
                maxlength="11"
                :placeholder="t('auth.mobilePlaceholder')"
                :placeholder-style="placeholderStyle"
                @focus="mobileFocus = true; mobileError = ''"
                @blur="mobileFocus = false; syncCaptchaRequired()"
              />
            </view>
            <text v-if="mobileError" class="error-text">{{ mobileError }}</text>
          </view>

          <view v-if="captchaRequired" class="form-item">
            <view class="input-label">
              <zq-icon name="shield" :size="16" color="var(--color-text-secondary)" />
              <text class="label-text">{{ t('auth.captcha') }}</text>
            </view>
            <view class="captcha-row">
              <image
                v-if="captchaImage"
                :src="captchaImage"
                class="captcha-image"
                mode="aspectFit"
                @click="refreshCaptcha"
              />
              <view v-else class="captcha-placeholder" @click="refreshCaptcha">
                <text>{{ captchaLoading ? t('common.loading') : '—' }}</text>
              </view>
              <view class="input-wrapper captcha-input" :class="{ 'input-focus': captchaFocus, 'input-error': captchaError }">
                <input
                  v-model="smsFormData.captchaCode"
                  class="form-input"
                  type="text"
                  maxlength="6"
                  :placeholder="t('auth.captchaPlaceholder')"
                  :placeholder-style="placeholderStyle"
                  @focus="captchaFocus = true; captchaError = ''"
                  @blur="captchaFocus = false"
                />
              </view>
            </view>
            <text v-if="captchaError" class="error-text">{{ captchaError }}</text>
          </view>

          <view class="form-item">
            <view class="input-label">
              <zq-icon name="message-circle" :size="16" color="var(--color-text-secondary)" />
              <text class="label-text">{{ t('auth.smsCode') }}</text>
            </view>
            <view class="sms-code-row">
              <view class="input-wrapper sms-code-input" :class="{ 'input-focus': smsCodeFocus, 'input-error': smsCodeError }">
                <input
                  v-model="smsFormData.code"
                  class="form-input"
                  type="number"
                  maxlength="6"
                  :placeholder="t('auth.smsCodePlaceholder')"
                  :placeholder-style="placeholderStyle"
                  @focus="smsCodeFocus = true; smsCodeError = ''"
                  @blur="smsCodeFocus = false"
                  @confirm="handleSmsLogin"
                />
              </view>
              <button
                class="send-code-btn"
                :disabled="sendCodeCountdown > 0 || sendingCode"
                @click="handleSendSmsCode"
              >
                {{ sendCodeCountdown > 0 ? t('auth.sendCodeCountdown', { seconds: sendCodeCountdown }) : t('auth.sendCode') }}
              </button>
            </view>
            <text v-if="smsCodeError" class="error-text">{{ smsCodeError }}</text>
          </view>

          <view class="login-btn-wrapper">
            <button
              class="login-btn"
              :class="{ 'login-btn-loading': loading }"
              :disabled="loading"
              @click="handleSmsLogin"
            >
              <view v-if="loading" class="btn-loading">
                <view class="loading-spinner"></view>
              </view>
              <text class="login-btn-text">{{ loading ? t('common.loading') : t('auth.login') }}</text>
            </button>
          </view>
        </view>

        <!-- 第三方登录 -->
        <view v-if="showThirdPartyLogin" class="third-party-login">
          <view class="third-party-divider">
            <view class="divider-line"></view>
            <text class="divider-text">{{ t('auth.otherLogin') }}</text>
            <view class="divider-line"></view>
          </view>
          <view class="third-party-list">
            <view
              v-if="isProviderEnabled('dingtalk')"
              class="third-party-item"
              @click="handleDingTalkLogin"
            >
              <view class="third-party-icon third-party-icon--dingtalk">
                <text class="third-party-icon-text">钉</text>
              </view>
              <text class="third-party-label">{{ t('auth.dingtalk') }}</text>
            </view>
            <view
              v-if="isProviderEnabled('wecom')"
              class="third-party-item"
              @click="handleWeComLogin"
            >
              <view class="third-party-icon third-party-icon--wecom">
                <text class="third-party-icon-text">企</text>
              </view>
              <text class="third-party-label">{{ t('auth.wecom') }}</text>
            </view>
            <view
              v-if="isProviderEnabled('feishu')"
              class="third-party-item"
              @click="handleFeishuLogin"
            >
              <view class="third-party-icon third-party-icon--feishu">
                <text class="third-party-icon-text">飞</text>
              </view>
              <text class="third-party-label">{{ t('auth.feishu') }}</text>
            </view>
          </view>
        </view>

        <view v-if="dingtalkAutoRedirecting" class="dingtalk-redirecting">
          <zq-loading type="zq" />
          <text class="dingtalk-redirecting-text">{{ t('auth.dingtalkAutoRedirect') }}</text>
        </view>
      </view>

      <!-- 底部信息 -->
      <view class="login-footer">
        <text class="footer-text">{{ config.APP_NAME }} v{{ config.APP_VERSION }}</text>
        <text class="footer-copyright">© 2024 All Rights Reserved</text>
      </view>
    </template>
  </view>
</template>

<script setup>
import { ref, reactive, computed } from 'vue'
import { onLoad } from '@dcloudio/uni-app'
import { useI18n } from 'vue-i18n'
import { useUserStore } from '../../stores/user'
import { useTheme } from '../../composables/useTheme'
import { getStorage, setStorage, removeStorage, getToken } from '../../utils/storage'
import {
  getCaptchaApi,
  getLoginCaptchaRequiredApi,
  sendSmsCodeApi,
  getDingTalkAuthorizeUrlApi,
  getWeComAuthorizeUrlApi,
  getFeishuAuthorizeUrlApi,
} from '../../api/auth'
import { getPreferencesConfigApi } from '../../api/ui-config'
import config from '../../utils/config'

const { t } = useI18n()
const userStore = useUserStore()
const { themeVars } = useTheme()

const placeholderStyle = computed(() => {
  return `color: var(--color-text-placeholder); font-size: 28rpx;`
})

// 获取问候语
function getGreeting() {
  const hour = new Date().getHours()
  if (hour < 6) return t('auth.goodNight')
  if (hour < 12) return t('auth.goodMorning')
  if (hour < 18) return t('auth.goodAfternoon')
  if (hour < 22) return t('auth.goodEvening')
  return t('auth.goodNight')
}

const loginMode = ref('password')
const smsLoginEnabled = ref(false)
const thirdPartyEnabled = ref(false)
const enabledProviders = ref([])
const oauthLoading = ref(false)
const dingtalkAutoRedirecting = ref(false)
const captchaRequired = ref(false)
const passwordCaptchaRequired = ref(false)

// 表单数据
const formData = reactive({
  username: '',
  password: '',
  captchaCode: '',
  rememberMe: false,
})

const smsFormData = reactive({
  mobile: '',
  captchaCode: '',
  code: '',
})

// UI 状态
const loading = ref(false)
const sendingCode = ref(false)
const sendCodeCountdown = ref(0)
const captchaId = ref('')
const captchaImage = ref('')
const captchaLoading = ref(false)
const mobileFocus = ref(false)
const captchaFocus = ref(false)
const smsCodeFocus = ref(false)
const mobileError = ref('')
const captchaError = ref('')
const smsCodeError = ref('')
let sendCodeTimer = null
const showPassword = ref(false)
const usernameFocus = ref(false)
const passwordFocus = ref(false)
const usernameError = ref('')
const passwordError = ref('')
const checkingAuth = ref(true)

const SUPPORTED_OAUTH_PROVIDERS = ['dingtalk', 'wecom', 'feishu']

const showThirdPartyLogin = computed(() => {
  if (!thirdPartyEnabled.value) return false
  return enabledProviders.value.some((provider) =>
    SUPPORTED_OAUTH_PROVIDERS.includes(provider),
  )
})

function isProviderEnabled(provider) {
  return enabledProviders.value.includes(provider)
}

function isDingTalkEnv() {
  // #ifdef H5
  return typeof navigator !== 'undefined' && /DingTalk/i.test(navigator.userAgent)
  // #endif
  // #ifndef H5
  return false
  // #endif
}

function getRedirectState() {
  return undefined
}

function redirectToAuthorizeUrl(url) {
  if (!url) {
    uni.showToast({ title: t('auth.getAuthUrlFailed'), icon: 'none' })
    return
  }
  // #ifdef H5
  window.location.href = url
  // #endif
  // #ifdef APP-PLUS
  plus.runtime.openURL(url)
  // #endif
  // #ifdef MP
  uni.showToast({ title: t('auth.oauthNotSupported'), icon: 'none' })
  // #endif
}

async function openOAuthLogin(getAuthorizeUrlApi, errorMessageKey) {
  if (oauthLoading.value) return
  oauthLoading.value = true
  try {
    const data = await getAuthorizeUrlApi(getRedirectState())
    if (data?.authorize_url) {
      redirectToAuthorizeUrl(data.authorize_url)
    } else {
      uni.showToast({ title: t('auth.getAuthUrlFailed'), icon: 'none' })
    }
  } catch (e) {
    uni.showToast({
      title: e.message || t(errorMessageKey),
      icon: 'none',
    })
  } finally {
    oauthLoading.value = false
  }
}

async function handleDingTalkLogin() {
  await openOAuthLogin(getDingTalkAuthorizeUrlApi, 'auth.dingtalkLoginFailed')
}

async function handleWeComLogin() {
  await openOAuthLogin(getWeComAuthorizeUrlApi, 'auth.wecomLoginFailed')
}

async function handleFeishuLogin() {
  await openOAuthLogin(getFeishuAuthorizeUrlApi, 'auth.feishuLoginFailed')
}

// 已登录则直接跳转工作台
onLoad(async (options) => {
  const token = getToken()
  if (token) {
    // 有 token，尝试验证登录状态
    try {
      await userStore.fetchUserInfo()
      // 登录有效，跳转工作台
      uni.switchTab({ url: '/pages/workbench/index' })
      return
    } catch (e) {
      // token 无效，显示登录页
    }
  }
  checkingAuth.value = false
  await loadLoginConfig()
  if (loginMode.value === 'password' && formData.username.trim()) {
    await syncPasswordCaptchaRequired()
  }
  if (isDingTalkEnv() && isProviderEnabled('dingtalk')) {
    dingtalkAutoRedirecting.value = true
    try {
      await handleDingTalkLogin()
    } catch (e) {
      dingtalkAutoRedirecting.value = false
    }
  }
})

async function loadLoginConfig() {
  try {
    const res = await getPreferencesConfigApi()
    smsLoginEnabled.value = res?.loginConfig?.enableSmsLogin ?? false
    thirdPartyEnabled.value = res?.loginConfig?.enableThirdPartyLogin ?? false
    enabledProviders.value = res?.loginConfig?.enabledProviders ?? []
    if (
      smsLoginEnabled.value &&
      res?.loginConfig?.defaultLoginMode === 'sms'
    ) {
      loginMode.value = 'sms'
    } else {
      loginMode.value = 'password'
    }
  } catch (e) {
    smsLoginEnabled.value = false
    thirdPartyEnabled.value = false
    enabledProviders.value = []
    loginMode.value = 'password'
  }
}

async function syncPasswordCaptchaRequired(options) {
  const username = formData.username?.trim()
  if (!username) {
    passwordCaptchaRequired.value = false
    if (loginMode.value === 'password') {
      captchaId.value = ''
      captchaImage.value = ''
      formData.captchaCode = ''
    }
    return
  }
  try {
    const res = await getLoginCaptchaRequiredApi(username)
    passwordCaptchaRequired.value = res?.captchaRequired ?? false
    if (passwordCaptchaRequired.value) {
      const forceRefresh = options?.refresh === true
      const skipRefresh = options?.refresh === false
      if (forceRefresh) {
        await refreshCaptcha()
      } else if (!skipRefresh && !captchaId.value) {
        await refreshCaptcha()
      }
    } else if (loginMode.value === 'password') {
      captchaId.value = ''
      captchaImage.value = ''
      formData.captchaCode = ''
    }
  } catch (e) {
    passwordCaptchaRequired.value = false
  }
}

async function syncCaptchaRequired(options) {
  const mobile = smsFormData.mobile?.trim()
  if (!/^1\d{10}$/.test(mobile || '')) {
    captchaRequired.value = false
    captchaId.value = ''
    captchaImage.value = ''
    return
  }
  try {
    const res = await getLoginCaptchaRequiredApi(mobile)
    captchaRequired.value = res?.captchaRequired ?? false
    if (captchaRequired.value) {
      const forceRefresh = options?.refresh === true
      const skipRefresh = options?.refresh === false
      if (forceRefresh) {
        await refreshCaptcha()
      } else if (!skipRefresh && !captchaId.value) {
        await refreshCaptcha()
      }
    } else {
      captchaId.value = ''
      captchaImage.value = ''
      smsFormData.captchaCode = ''
    }
  } catch (e) {
    captchaRequired.value = false
  }
}

async function refreshCaptcha() {
  captchaLoading.value = true
  try {
    const res = await getCaptchaApi()
    captchaId.value = res.captchaId
    captchaImage.value = res.imageBase64
  } catch (e) {
    if (e?.statusCode === 429) {
      return
    }
    uni.showToast({ title: t('auth.captchaLoadError'), icon: 'none' })
  } finally {
    captchaLoading.value = false
  }
}

function switchToPasswordLogin() {
  loginMode.value = 'password'
  void syncPasswordCaptchaRequired()
}

function switchToSmsLogin() {
  loginMode.value = 'sms'
  void syncCaptchaRequired()
}

function startSendCodeCountdown() {
  sendCodeCountdown.value = 60
  if (sendCodeTimer) clearInterval(sendCodeTimer)
  sendCodeTimer = setInterval(() => {
    sendCodeCountdown.value -= 1
    if (sendCodeCountdown.value <= 0) {
      clearInterval(sendCodeTimer)
      sendCodeTimer = null
    }
  }, 1000)
}

function validateSmsForm(forSendCode = false) {
  let valid = true
  mobileError.value = ''
  captchaError.value = ''
  smsCodeError.value = ''

  if (!/^1\d{10}$/.test(smsFormData.mobile.trim())) {
    mobileError.value = t('auth.mobileInvalid')
    valid = false
  }
  if (captchaRequired.value && !smsFormData.captchaCode.trim()) {
    captchaError.value = t('auth.captchaRequired')
    valid = false
  }
  if (!forSendCode && !/^\d{6}$/.test(smsFormData.code.trim())) {
    smsCodeError.value = t('auth.smsCodeRequired')
    valid = false
  }
  return valid
}

async function handleSendSmsCode() {
  if (sendingCode.value || sendCodeCountdown.value > 0) return

  await syncCaptchaRequired({ refresh: false })
  if (captchaRequired.value && !captchaId.value) {
    await refreshCaptcha()
  }
  if (!validateSmsForm(true)) return

  sendingCode.value = true
  try {
    const payload = { mobile: smsFormData.mobile.trim() }
    if (captchaRequired.value) {
      payload.captcha_id = captchaId.value
      payload.captcha_code = smsFormData.captchaCode.trim()
    }
    await sendSmsCodeApi(payload)
    uni.showToast({ title: t('auth.sendCodeSuccess'), icon: 'none' })
    startSendCodeCountdown()
    if (captchaRequired.value) {
      await refreshCaptcha()
    }
  } catch (e) {
    if (e.captchaRequired || e.statusCode === 400) {
      captchaRequired.value = true
      await syncCaptchaRequired({ refresh: true })
    }
    uni.showToast({ title: e.message || t('auth.sendCodeFailed'), icon: 'none' })
  } finally {
    sendingCode.value = false
  }
}

async function handleSmsLogin() {
  if (loading.value) return
  if (!validateSmsForm(false)) return

  loading.value = true
  try {
    await userStore.loginBySms(
      smsFormData.mobile.trim(),
      smsFormData.code.trim(),
    )
    uni.showToast({ title: t('auth.loginSuccess'), icon: 'none', duration: 1500 })
    setTimeout(() => {
      uni.switchTab({ url: '/pages/workbench/index' })
    }, 500)
  } catch (e) {
    if (e.captchaRequired) {
      captchaRequired.value = true
    }
    await syncCaptchaRequired({ refresh: true })
    uni.showToast({ title: e.message || t('auth.loginFailed'), icon: 'none', duration: 2000 })
  } finally {
    loading.value = false
  }
}

// 初始化：恢复记住的用户名
const savedUsername = getStorage('remembered_username')
if (savedUsername) {
  formData.username = savedUsername
  formData.rememberMe = true
}

function focusPassword() {
  // UniApp 中无法直接 focus input，通过 nextTick 处理
}

/**
 * 表单验证
 */
function validate() {
  let valid = true
  usernameError.value = ''
  passwordError.value = ''
  captchaError.value = ''
  if (!formData.username.trim()) {
    usernameError.value = t('auth.usernameRequired')
    valid = false
  }
  if (!formData.password) {
    passwordError.value = t('auth.passwordRequired')
    valid = false
  }
  if (passwordCaptchaRequired.value && !formData.captchaCode.trim()) {
    captchaError.value = t('auth.captchaRequired')
    valid = false
  }
  return valid
}

/**
 * 登录
 */
async function handleLogin() {
  if (loading.value) return
  if (!validate()) return

  await syncPasswordCaptchaRequired({ refresh: false })
  if (passwordCaptchaRequired.value && !captchaId.value) {
    await refreshCaptcha()
  }
  if (passwordCaptchaRequired.value && !formData.captchaCode.trim()) {
    captchaError.value = t('auth.captchaRequired')
    return
  }

  loading.value = true
  try {
    const captchaPayload = passwordCaptchaRequired.value
      ? {
          captcha_id: captchaId.value,
          captcha_code: formData.captchaCode.trim(),
        }
      : undefined
    await userStore.login(
      formData.username.trim(),
      formData.password,
      captchaPayload,
    )

    // 记住用户名
    if (formData.rememberMe) {
      setStorage('remembered_username', formData.username.trim())
    } else {
      removeStorage('remembered_username')
    }

    uni.showToast({
      title: t('auth.loginSuccess'),
      icon: 'none',
      duration: 1500,
    })

    // 跳转到首页
    setTimeout(() => {
      uni.switchTab({ url: '/pages/workbench/index' })
    }, 500)
  } catch (e) {
    await syncPasswordCaptchaRequired({ refresh: true })
    if (e.captchaRequired) {
      passwordCaptchaRequired.value = true
    }
    const msg = e.message || t('auth.loginFailed')
    uni.showToast({
      title: msg,
      icon: 'none',
      duration: 2000,
    })
  } finally {
    loading.value = false
  }
}
</script>

<style lang="scss" scoped>
.login-page {
  position: relative;
  min-height: 100vh;
  background: linear-gradient(135deg, var(--color-primary) 0%, var(--color-primary-dark) 100%);
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.auth-checking {
  flex: 1;
  display: flex;
  justify-content: center;
  align-items: center;
  min-height: 100vh;
}

// 背景装饰
.bg-decoration {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  overflow: hidden;
  pointer-events: none;
}

.bg-circle {
  position: absolute;
  border-radius: 50%;
  background: rgba(255, 255, 255, 0.1);
  backdrop-filter: blur(40rpx);
}

.bg-circle-1 {
  width: 600rpx;
  height: 600rpx;
  top: -200rpx;
  right: -200rpx;
  animation: float 20s ease-in-out infinite;
}

.bg-circle-2 {
  width: 400rpx;
  height: 400rpx;
  bottom: -100rpx;
  left: -100rpx;
  animation: float 15s ease-in-out infinite reverse;
}

.bg-circle-3 {
  width: 300rpx;
  height: 300rpx;
  top: 50%;
  left: 50%;
  transform: translate(-50%, -50%);
  animation: pulse 10s ease-in-out infinite;
}

@keyframes float {
  0%, 100% {
    transform: translateY(0) rotate(0deg);
  }
  50% {
    transform: translateY(-40rpx) rotate(180deg);
  }
}

@keyframes pulse {
  0%, 100% {
    transform: translate(-50%, -50%) scale(1);
    opacity: 0.3;
  }
  50% {
    transform: translate(-50%, -50%) scale(1.1);
    opacity: 0.5;
  }
}

// 顶部Logo区域
.login-header {
  position: relative;
  z-index: 1;
  padding: calc(120rpx + constant(safe-area-inset-top)) 48rpx 60rpx;
  padding: calc(120rpx + env(safe-area-inset-top)) 48rpx 60rpx;
  display: flex;
  flex-direction: column;
  align-items: center;
}

.logo-container {
  display: flex;
  flex-direction: column;
  align-items: center;
  margin-bottom: 40rpx;
}

.logo-wrapper {
  width: 140rpx;
  height: 140rpx;
  background: rgba(255, 255, 255, 0.95);
  border-radius: 32rpx;
  display: flex;
  align-items: center;
  justify-content: center;
  margin-bottom: 24rpx;
  box-shadow: 0 16rpx 48rpx rgba(0, 0, 0, 0.15);
}

.logo-image {
  width: 100rpx;
  height: 100rpx;
}

.app-name {
  font-size: 32rpx;
  font-weight: 600;
  color: rgba(255, 255, 255, 0.95);
  letter-spacing: 2rpx;
}

.welcome-text {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 12rpx;
}

.welcome-title {
  font-size: 44rpx;
  font-weight: 700;
  color: #ffffff;
  text-shadow: 0 4rpx 12rpx rgba(0, 0, 0, 0.1);
}

.welcome-subtitle {
  font-size: 26rpx;
  color: rgba(255, 255, 255, 0.85);
  text-shadow: 0 2rpx 8rpx rgba(0, 0, 0, 0.1);
}

// 登录卡片
.login-card {
  position: relative;
  z-index: 1;
  flex: 1;
  background: var(--color-bg-card);
  border-radius: 48rpx 48rpx 0 0;
  padding: 56rpx 48rpx;
  box-shadow: 0 -8rpx 32rpx rgba(0, 0, 0, 0.1);
}

.login-tabs {
  display: flex;
  gap: 16rpx;
  margin-bottom: 40rpx;
  padding: 8rpx;
  background: var(--color-bg-input);
  border-radius: 20rpx;
}

.login-tab {
  flex: 1;
  text-align: center;
  padding: 20rpx 0;
  font-size: 28rpx;
  color: var(--color-text-secondary);
  border-radius: 16rpx;
  transition: all 0.2s ease;
}

.login-tab--active {
  color: var(--color-primary);
  background: var(--color-bg-card);
  font-weight: 600;
  box-shadow: 0 4rpx 12rpx rgba(0, 0, 0, 0.06);
}

.captcha-row,
.sms-code-row {
  display: flex;
  align-items: center;
  gap: 16rpx;
}

.captcha-image,
.captcha-placeholder {
  width: 264rpx;
  height: 88rpx;
  border-radius: 16rpx;
  background: var(--color-bg-input);
  flex-shrink: 0;
  object-fit: contain;
}

.captcha-placeholder {
  display: flex;
  align-items: center;
  justify-content: center;
  color: var(--color-text-placeholder);
  font-size: 24rpx;
}

.captcha-input,
.sms-code-input {
  flex: 1;
}

.send-code-btn {
  flex-shrink: 0;
  min-width: 200rpx;
  height: 96rpx;
  line-height: 96rpx;
  padding: 0 20rpx;
  font-size: 24rpx;
  color: var(--color-primary);
  background: var(--color-primary-bg);
  border: none;
  border-radius: 20rpx;
}

.send-code-btn[disabled] {
  color: var(--color-text-placeholder);
  background: var(--color-bg-input);
}

.login-form {
  width: 100%;
}

.form-item {
  margin-bottom: 40rpx;
}

.input-label {
  display: flex;
  align-items: center;
  gap: 8rpx;
  margin-bottom: 16rpx;
}

.label-text {
  font-size: 28rpx;
  font-weight: 500;
  color: var(--color-text-secondary);
}

.input-wrapper {
  position: relative;
  display: flex;
  align-items: center;
  height: 96rpx;
  padding: 0 32rpx;
  background-color: var(--color-bg-input);
  border: 2rpx solid transparent;
  border-radius: 20rpx;
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
}

.input-wrapper.input-focus {
  border-color: var(--color-primary);
  background-color: var(--color-bg-card);
  box-shadow: 0 0 0 6rpx var(--color-primary-bg);
  transform: translateY(-2rpx);
}

.input-wrapper.input-error {
  border-color: var(--color-error);
  background-color: rgba(239, 68, 68, 0.05);
}

.form-input {
  flex: 1;
  height: 96rpx;
  font-size: 30rpx;
  color: var(--color-text-primary);
  background-color: transparent;
}

.input-clear,
.input-action {
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 8rpx;
  margin-left: 8rpx;
}

.error-text {
  font-size: 24rpx;
  color: var(--color-error);
  margin-top: 12rpx;
  padding-left: 8rpx;
  display: flex;
  align-items: center;
  gap: 8rpx;
}

.form-options {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 48rpx;
}

.remember-me {
  display: flex;
  align-items: center;
  gap: 12rpx;
}

.checkbox {
  width: 40rpx;
  height: 40rpx;
  border: 2rpx solid var(--color-border);
  border-radius: 10rpx;
  display: flex;
  align-items: center;
  justify-content: center;
  background-color: var(--color-bg-input);
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
}

.checkbox-checked {
  background-color: var(--color-primary);
  border-color: var(--color-primary);
  transform: scale(1.05);
}

.remember-text {
  font-size: 26rpx;
  color: var(--color-text-secondary);
}

.forgot-password {
  font-size: 26rpx;
  color: var(--color-primary);
  font-weight: 500;
}

.login-btn-wrapper {
  margin-top: 64rpx;
}

.login-btn {
  position: relative;
  display: flex;
  align-items: center;
  justify-content: center;
  height: 100rpx;
  background: linear-gradient(135deg, var(--color-primary) 0%, var(--color-primary-dark) 100%);
  border-radius: 24rpx;
  border: none;
  width: 100%;
  box-shadow: 0 8rpx 24rpx var(--color-primary-bg);
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
  overflow: hidden;
}

.login-btn::before {
  content: '';
  position: absolute;
  top: 0;
  left: -100%;
  width: 100%;
  height: 100%;
  background: linear-gradient(90deg, transparent, rgba(255, 255, 255, 0.2), transparent);
  transition: left 0.5s;
}

.login-btn:active::before {
  left: 100%;
}

.login-btn::after {
  border: none;
}

.login-btn:active {
  transform: scale(0.98);
  box-shadow: 0 4rpx 16rpx var(--color-primary-bg);
}

.login-btn-loading {
  opacity: 0.8;
}

.login-btn-text {
  position: relative;
  z-index: 1;
  font-size: 32rpx;
  font-weight: 600;
  color: #ffffff;
  letter-spacing: 2rpx;
}

.btn-loading {
  position: relative;
  z-index: 1;
  margin-right: 16rpx;
}

.loading-spinner {
  width: 32rpx;
  height: 32rpx;
  border: 4rpx solid rgba(255, 255, 255, 0.3);
  border-top-color: #ffffff;
  border-radius: 50%;
  animation: spin 0.8s linear infinite;
}

@keyframes spin {
  to {
    transform: rotate(360deg);
  }
}

.third-party-login {
  margin-top: 48rpx;
}

.third-party-divider {
  display: flex;
  align-items: center;
  gap: 24rpx;
  margin-bottom: 40rpx;
}

.divider-line {
  flex: 1;
  height: 2rpx;
  background: var(--color-border);
}

.divider-text {
  font-size: 24rpx;
  color: var(--color-text-placeholder);
  white-space: nowrap;
}

.third-party-list {
  display: flex;
  justify-content: center;
  flex-wrap: wrap;
  gap: 48rpx;
}

.third-party-item {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 16rpx;
  min-width: 120rpx;
}

.third-party-icon {
  width: 96rpx;
  height: 96rpx;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  box-shadow: 0 8rpx 24rpx rgba(0, 0, 0, 0.08);
}

.third-party-icon--dingtalk {
  background: #0089ff;
}

.third-party-icon--wecom {
  background: #07c160;
}

.third-party-icon--feishu {
  background: #00d6b9;
}

.third-party-icon-text {
  font-size: 36rpx;
  font-weight: 600;
  color: #ffffff;
}

.third-party-label {
  font-size: 24rpx;
  color: var(--color-text-secondary);
}

.dingtalk-redirecting {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 24rpx;
  padding: 80rpx 0;
}

.dingtalk-redirecting-text {
  font-size: 28rpx;
  color: var(--color-text-secondary);
}

.login-footer {
  position: relative;
  z-index: 1;
  padding: 32rpx 48rpx;
  padding-bottom: calc(32rpx + constant(safe-area-inset-bottom));
  padding-bottom: calc(32rpx + env(safe-area-inset-bottom));
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 8rpx;
  background: var(--color-bg-card);
}

.footer-text {
  font-size: 24rpx;
  color: var(--color-text-placeholder);
}

.footer-copyright {
  font-size: 22rpx;
  color: var(--color-text-placeholder);
  opacity: 0.6;
}
</style>
