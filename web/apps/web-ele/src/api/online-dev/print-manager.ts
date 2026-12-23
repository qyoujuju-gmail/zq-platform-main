/** 社区版桩：打印已移除 */

export interface PrintTemplateListItem {
  id: string;
  name: string;
  code: string;
}

export interface PrintParamField {
  name: string;
  label?: string;
  type?: string;
}

export async function getPrintTemplateListApi(_params?: {
  page?: number;
  pageSize?: number;
  status?: string;
  applicationId?: string;
}) {
  return { items: [] as PrintTemplateListItem[], total: 0 };
}

export async function getPrintParamSchemaApi(_templateId: string) {
  return { fields: [] as PrintParamField[] };
}
