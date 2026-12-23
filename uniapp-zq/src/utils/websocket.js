/**
 * WebSocket 连接管理
 * 兼容所有平台（H5/小程序/App）
 * 使用 uni.connectSocket API
 */
import { config } from './config'
import { getToken } from './storage'

/**
 * 创建聊天 WebSocket 管理器
 * @param {Object} options
 * @param {Function} options.onMessage - 收到消息回调
 * @param {Function} [options.onOpen] - 连接成功回调
 * @param {Function} [options.onClose] - 连接关闭回调
 * @param {Function} [options.onError] - 连接错误回调
 * @returns {Object} WebSocket 管理器
 */
export function createChatWebSocket(options = {}) {
  const { onMessage, onOpen, onClose, onError } = options

  let socketTask = null
  let isConnected = false
  let reconnectTimer = null
  let reconnectCount = 0
  let heartbeatTimer = null
  let manualClose = false

  const MAX_RECONNECT = 10
  const RECONNECT_INTERVAL = 3000
  const HEARTBEAT_INTERVAL = 30000

  /**
   * 获取 WebSocket URL
   */
  function getWsUrl() {
    let baseUrl = config.BASE_URL
    // H5 开发环境代理路径转为实际地址
    if (baseUrl === '/basic-api') {
      // #ifdef H5
      const loc = window.location
      const wsProtocol = loc.protocol === 'https:' ? 'wss:' : 'ws:'
      return `${wsProtocol}//${loc.host}/basic-api/ws/chat`
      // #endif
    }
    // 将 http(s) 替换为 ws(s)
    const wsBase = baseUrl.replace(/^http/, 'ws')
    return `${wsBase}/ws/chat`
  }

  /**
   * 连接
   */
  function connect() {
    if (isConnected || socketTask) return

    const token = getToken()
    if (!token) {
      console.warn('[ChatWS] No token, skip connect')
      return
    }

    manualClose = false
    const url = `${getWsUrl()}?token=${encodeURIComponent(token)}`

    socketTask = uni.connectSocket({
      url,
      complete: () => {},
    })

    socketTask.onOpen(() => {
      console.log('[ChatWS] Connected')
      isConnected = true
      reconnectCount = 0
      startHeartbeat()
      onOpen && onOpen()
    })

    socketTask.onMessage((res) => {
      try {
        const data = JSON.parse(res.data)
        onMessage && onMessage(data)
      } catch (e) {
        console.warn('[ChatWS] Parse message error:', e)
      }
    })

    socketTask.onClose((res) => {
      console.log('[ChatWS] Closed:', res.code, res.reason)
      cleanup()
      onClose && onClose()
      if (!manualClose) {
        scheduleReconnect()
      }
    })

    socketTask.onError((err) => {
      console.error('[ChatWS] Error:', err)
      cleanup()
      onError && onError(err)
      if (!manualClose) {
        scheduleReconnect()
      }
    })
  }

  /**
   * 发送消息
   * @param {Object} data - 消息对象
   */
  function send(data) {
    if (!isConnected || !socketTask) {
      console.warn('[ChatWS] Not connected, cannot send')
      return false
    }
    socketTask.send({
      data: JSON.stringify(data),
      fail: (err) => {
        console.error('[ChatWS] Send error:', err)
      },
    })
    return true
  }

  /**
   * 关闭连接
   */
  function close() {
    manualClose = true
    stopHeartbeat()
    clearReconnectTimer()
    if (socketTask) {
      socketTask.close({
        code: 1000,
        reason: 'Manual close',
        complete: () => {},
      })
    }
    cleanup()
  }

  /**
   * 清理状态
   */
  function cleanup() {
    isConnected = false
    socketTask = null
    stopHeartbeat()
  }

  /**
   * 心跳
   */
  function startHeartbeat() {
    stopHeartbeat()
    heartbeatTimer = setInterval(() => {
      if (isConnected) {
        send({ type: 'ping' })
      }
    }, HEARTBEAT_INTERVAL)
  }

  function stopHeartbeat() {
    if (heartbeatTimer) {
      clearInterval(heartbeatTimer)
      heartbeatTimer = null
    }
  }

  /**
   * 重连
   */
  function scheduleReconnect() {
    if (manualClose || reconnectCount >= MAX_RECONNECT) return
    clearReconnectTimer()
    const delay = RECONNECT_INTERVAL * Math.min(reconnectCount + 1, 5)
    reconnectTimer = setTimeout(() => {
      reconnectCount++
      console.log(`[ChatWS] Reconnecting... (${reconnectCount}/${MAX_RECONNECT})`)
      connect()
    }, delay)
  }

  function clearReconnectTimer() {
    if (reconnectTimer) {
      clearTimeout(reconnectTimer)
      reconnectTimer = null
    }
  }

  return {
    connect,
    send,
    close,
    get isConnected() {
      return isConnected
    },
  }
}
