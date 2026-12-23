import { describe, expect, it } from 'vitest';

import { FD_FIELD_SUPPORTED_TYPES } from '../fdFieldTypes';
import { buildAllFdFieldComponentDocs } from '../fdFieldComponentDocs';
import { ALL_MATERIAL_CATALOG } from '../materialComponentCatalog';
import { buildFdFieldAIComponentGuidePayload } from '../fdFieldAIComponentGuide';

describe('materialComponentCatalog', () => {
  it('covers all fd-field supported types', () => {
    const catalogTypes = ALL_MATERIAL_CATALOG.map((item) => item.type).sort();
    const fdTypes = [...FD_FIELD_SUPPORTED_TYPES].sort();
    expect(catalogTypes).toEqual(fdTypes);
  });

  it('generates AI guide for every type', () => {
    const payload = buildFdFieldAIComponentGuidePayload();
    expect(payload.typesCount).toBe(FD_FIELD_SUPPORTED_TYPES.length);
    for (const type of FD_FIELD_SUPPORTED_TYPES) {
      expect(payload.guideText).toContain(`type="${type}"`);
    }
  });

  it('builds user-facing component docs for every type', () => {
    const docs = buildAllFdFieldComponentDocs();
    expect(docs).toHaveLength(FD_FIELD_SUPPORTED_TYPES.length);
    for (const doc of docs) {
      expect(doc.props.length).toBeGreaterThan(0);
      expect(doc.example).toContain(`type="${doc.type}"`);
    }
  });
});
