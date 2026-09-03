/**
 * 工作流 WebSocket 推送 composable
 * 对接 core/websocket/consumers/base.py 的 notifications_user_{userId} 组
 */
import { ref, onUnmounted } from 'vue';

export function useWorkflowWebSocket(onMessage: (data: any) => void) {
  const connected = ref(false);
  // let ws: WebSocket | null = null;

  function connect() {
    // TODO: 对接 core/websocket/consumers/base.py
    // const WS_URL = import.meta.env.VITE_WS_URL || 'ws://localhost:8000';
    // ws = new WebSocket(`${WS_URL}/workflow`);
    // ws.onopen = () => { connected.value = true; };
    // ws.onmessage = (e) => onMessage(JSON.parse(e.data));
    // ws.onclose = () => { connected.value = false; };
    connected.value = false;
  }

  function disconnect() {
    // ws?.close();
    // ws = null;
    connected.value = false;
  }

  onUnmounted(disconnect);

  return { connected, connect, disconnect };
}
