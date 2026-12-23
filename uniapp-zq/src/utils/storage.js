/**
 * 本地缓存工具封装
 * 统一封装 uni.setStorageSync / uni.getStorageSync
 */

const STORAGE_PREFIX = 'zq_'

/**
 * 设置缓存
 * @param {string} key - 缓存键
 * @param {*} value - 缓存值
 * @param {number} [expire] - 过期时间（秒），不传则永不过期
 */
export function setStorage(key, value, expire) {
  const data = {
    value,
    time: Date.now(),
    expire: expire ? expire * 1000 : null,
  }
  try {
    uni.setStorageSync(`${STORAGE_PREFIX}${key}`, JSON.stringify(data))
  } catch (e) {
    console.error(`[Storage] setStorage error: ${key}`, e)
  }
}

/**
 * 获取缓存
 * @param {string} key - 缓存键
 * @param {*} [defaultValue] - 默认值
 * @returns {*}
 */
export function getStorage(key, defaultValue = null) {
  try {
    const raw = uni.getStorageSync(`${STORAGE_PREFIX}${key}`)
    if (!raw) return defaultValue

    const data = JSON.parse(raw)
    if (data.expire && Date.now() - data.time > data.expire) {
      removeStorage(key)
      return defaultValue
    }
    return data.value
  } catch (e) {
    console.error(`[Storage] getStorage error: ${key}`, e)
    return defaultValue
  }
}

/**
 * 移除缓存
 * @param {string} key - 缓存键
 */
export function removeStorage(key) {
  try {
    uni.removeStorageSync(`${STORAGE_PREFIX}${key}`)
  } catch (e) {
    console.error(`[Storage] removeStorage error: ${key}`, e)
  }
}

/**
 * 清除所有带前缀的缓存
 */
export function clearStorage() {
  try {
    const res = uni.getStorageInfoSync()
    res.keys.forEach((key) => {
      if (key.startsWith(STORAGE_PREFIX)) {
        uni.removeStorageSync(key)
      }
    })
  } catch (e) {
    console.error('[Storage] clearStorage error', e)
  }
}

// Token 专用快捷方法
const TOKEN_KEY = 'token'
const REFRESH_TOKEN_KEY = 'refresh_token'
const TOKEN_EXPIRE_KEY = 'token_expire'

export function getToken() {
  return getStorage(TOKEN_KEY, '')
}

export function setToken(token, expireTime) {
  setStorage(TOKEN_KEY, token)
  if (expireTime) {
    setStorage(TOKEN_EXPIRE_KEY, Date.now() + expireTime * 1000)
  }
}

export function getRefreshToken() {
  return getStorage(REFRESH_TOKEN_KEY, '')
}

export function setRefreshToken(token) {
  setStorage(REFRESH_TOKEN_KEY, token)
}

export function removeToken() {
  removeStorage(TOKEN_KEY)
  removeStorage(REFRESH_TOKEN_KEY)
  removeStorage(TOKEN_EXPIRE_KEY)
}

export function isTokenExpired() {
  const expireTime = getStorage(TOKEN_EXPIRE_KEY, 0)
  if (!expireTime) return true
  return Date.now() > expireTime - 60 * 1000
}
