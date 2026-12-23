import { requestClient } from '#/api/request';

import type { CodeSegment } from '#/components/zq-form/code-generator/types';

export interface CodeGenerateV2Params {
  rule_version: number;
  segments: CodeSegment[];
  form_code: string;
  field_code: string;
  separator?: string;
  form_context?: Record<string, any>;
  field_labels?: Record<string, string>;
  reserved_enabled?: boolean;
}

export interface CodeGenerateResult {
  code: string;
  composition_key?: string;
  incomplete?: boolean;
  missing_fields?: string[];
  segment_values?: string[];
  current_seq?: number;
  next_seq?: number;
}

export interface CodePreviewParams {
  segments: CodeSegment[];
  separator?: string;
  form_context?: Record<string, any>;
  field_labels?: Record<string, string>;
}

export interface CodeCurrentSeqParams {
  segments: CodeSegment[];
  form_code: string;
  field_code: string;
  separator?: string;
  form_context?: Record<string, any>;
  field_labels?: Record<string, string>;
}

export interface CodeReservedItem {
  id: string;
  form_code: string;
  field_code: string;
  composition_key: string;
  reserved_numbers: string;
  description: string;
  sys_create_datetime?: string;
}

export function generateCodeApi(data: CodeGenerateV2Params | Record<string, any>) {
  return requestClient.post<CodeGenerateResult>('/api/core/code-generator/generate', data);
}

export function previewCodeApi(data: CodePreviewParams) {
  return requestClient.post<CodeGenerateResult>('/api/core/code-generator/preview', data);
}

export function getCurrentSeqApi(data: CodeCurrentSeqParams) {
  return requestClient.post<CodeGenerateResult>('/api/core/code-generator/current-seq', data);
}

export function listCodeReservedApi(params: {
  form_code: string;
  field_code: string;
  composition_key?: string;
}) {
  return requestClient.get<CodeReservedItem[]>('/api/core/code-generator/reserved', { params });
}

export function createCodeReservedApi(data: {
  form_code: string;
  field_code: string;
  composition_key: string;
  reserved_numbers: string;
  description?: string;
}) {
  return requestClient.post<CodeReservedItem>('/api/core/code-generator/reserved', data);
}

export function updateCodeReservedApi(
  id: string,
  data: { reserved_numbers?: string; description?: string },
) {
  return requestClient.put<CodeReservedItem>(`/api/core/code-generator/reserved/${id}`, data);
}

export function deleteCodeReservedApi(id: string) {
  return requestClient.delete(`/api/core/code-generator/reserved/${id}`);
}
