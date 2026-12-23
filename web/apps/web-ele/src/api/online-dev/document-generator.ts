/** 社区版桩：单据生成已移除 */

export interface DocumentTemplateListItem {
  id: string;
  name: string;
  code: string;
}

export async function getTemplatesByFormCodeApi(_formCode: string) {
  return [] as DocumentTemplateListItem[];
}

export async function getTemplateListApi() {
  return { items: [] as DocumentTemplateListItem[], total: 0 };
}
