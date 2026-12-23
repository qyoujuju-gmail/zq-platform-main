/**
 * 全局助手 API（独立于 AgentService / 工作流）
 */
import { requestClient } from '#/api/request';
import { streamRequest } from '#/api/stream-request';

const BASE = '/api/ai/assistant';
const API_URL = String(import.meta.env.VITE_GLOB_API_URL || '').replace(
  /\/+$/,
  '',
);

function assistantUrl(path: string) {
  return `${API_URL}${path.startsWith('/') ? path : `/${path}`}`;
}

export interface GlobalAssistantAgentSummary {
  id: string;
  code: string;
  name: string;
  description: string;
  welcome: string;
  avatar?: string;
}

export interface GlobalAssistantBootstrap {
  enabled: boolean;
  reason?: string;
  agent: GlobalAssistantAgentSummary | null;
  model_id?: string;
  agent_id?: string;
  knowledge_base_ids?: string[];
}

export interface AssistantPageContext {
  page_path?: string;
  page_title?: string;
  menu_name?: string;
  application_id?: string;
  /** online_form_runtime 等 */
  page_type?: string;
  form_code?: string;
  form_name?: string;
  view_id?: string;
  view_type?: string;
  view_name?: string;
  mode?: string;
  record_id?: string;
  permissions?: Record<string, boolean>;
  path?: string;
  title?: string;
  appId?: string;
  formCode?: string;
  viewId?: string;
  recordId?: string;
}

export type AssistantStreamEventType =
  | 'delta'
  | 'error'
  | 'message_end'
  | 'message_start'
  | 'tool_result'
  | 'tool_start';

export interface AssistantStreamEvent {
  type: AssistantStreamEventType | string;
  content?: string;
  conversation_id?: string;
  tool?: string;
  arguments?: Record<string, any>;
  result?: any;
  tool_call_id?: string;
  tokens_used?: number;
  elapsed_time?: number;
  reasoning_steps?: any[];
  error?: string;
  [key: string]: any;
}

export interface AssistantConversationItem {
  id: string;
  title: string;
  agent_id: string;
  model_id?: string | null;
  message_count: number;
  sys_update_datetime?: string | null;
}

export interface AssistantMessageItem {
  id: string;
  role: string;
  content: string;
  status: string;
  reasoning_steps?: any[];
  conversation_id: string;
  sys_create_datetime?: string | null;
}

export async function getAssistantBootstrapApi() {
  return requestClient.get<GlobalAssistantBootstrap>(`${BASE}/bootstrap`);
}

export async function listAssistantConversationsApi(limit = 50) {
  return requestClient.get<AssistantConversationItem[]>(
    `${BASE}/conversations`,
    { params: { limit } },
  );
}

export async function createAssistantConversationApi(title?: string) {
  return requestClient.post<AssistantConversationItem>(`${BASE}/conversations`, {
    title: title || '',
  });
}

export async function listAssistantMessagesApi(conversationId: string) {
  return requestClient.get<AssistantMessageItem[]>(
    `${BASE}/conversations/${conversationId}/messages`,
  );
}

export async function deleteAssistantConversationApi(conversationId: string) {
  return requestClient.delete(`${BASE}/conversations/${conversationId}`);
}

export function sendAssistantMessageStream(
  data: {
    message: string;
    conversation_id?: string;
    page_context?: AssistantPageContext;
    locale?: string;
  },
  onEvent: (event: AssistantStreamEvent) => void,
  onError?: (error: Error) => void,
  onComplete?: () => void,
) {
  return streamRequest<AssistantStreamEvent>(
    assistantUrl(`${BASE}/chat/stream`),
    {
      method: 'POST',
      body: data,
      timeout: 120_000,
    },
    {
      onData: onEvent,
      onError,
      onComplete,
    },
  );
}
