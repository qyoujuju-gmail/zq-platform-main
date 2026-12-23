// @vitest-environment happy-dom
import { describe, expect, it } from 'vitest';

import {
  extractFieldDataSourceMapFromItems,
  extractFormDesignFields,
  extractFormFieldOptions,
  extractSubTableFieldsMapFromItems,
} from '../extractFormDesignFields';

const tableConfigs = [
  {
    type: 'main',
    fields: [
      { name: 'equipment_id', type: 'VARCHAR', comment: '设备ID' },
      { name: 'scan_time', type: 'TIMESTAMP', comment: '扫码时间' },
      { name: 'amount', type: 'DECIMAL', comment: '金额' },
    ],
  },
];

describe('extractFormDesignFields', () => {
  it('skips custom-block when renderMode is registered', () => {
    const items = [
      {
        type: 'custom-block',
        props: {
          renderMode: 'registered',
          templateHtml:
            '<fd-field type="input" field="hidden_field" label="隐藏" props=\'{}\'></fd-field>',
        },
      },
    ];
    const fields = extractFormDesignFields(items, {
      tableConfigs,
      includeSystemFields: false,
    });
    expect(fields).toHaveLength(0);
  });

  it('skips custom-block template without fd-field tags', () => {
    const items = [
      {
        type: 'custom-block',
        props: {
          renderMode: 'script',
          templateHtml: '<div>plain html only</div>',
        },
      },
    ];
    const fields = extractFormDesignFields(items, {
      tableConfigs,
      includeSystemFields: false,
    });
    expect(fields).toHaveLength(0);
  });

  it('extracts drag-drop form fields', () => {
    const items = [
      {
        type: 'input',
        field: 'equipment_id',
        label: '设备ID',
        props: { clearable: true },
      },
    ];
    const fields = extractFormDesignFields(items, {
      tableConfigs,
      includeSystemFields: false,
    });
    expect(fields).toHaveLength(1);
    expect(fields[0]?.field).toBe('equipment_id');
    expect(fields[0]?.component).toBe('input');
    expect(fields[0]?.source).toBe('design');
  });

  it('extracts custom-block template fd-field fields', () => {
    const items = [
      {
        type: 'custom-block',
        label: '脚本区块',
        props: {
          renderMode: 'script',
          templateHtml: `
            <fd-field type="grid" gutter="24">
              <fd-col span="12">
                <fd-field type="select" field="equipment_id" label="设备ID" props='{}'></fd-field>
              </fd-col>
              <fd-col span="12">
                <fd-field type="date" field="scan_time" label="扫码时间" props='{}'></fd-field>
              </fd-col>
            </fd-field>
          `,
        },
      },
    ];
    const fields = extractFormDesignFields(items, {
      tableConfigs,
      includeSystemFields: false,
    });
    expect(fields.map((f) => f.field)).toEqual(['equipment_id', 'scan_time']);
    expect(fields.every((f) => f.source === 'custom-block')).toBe(true);
    expect(fields.find((f) => f.field === 'equipment_id')?.component).toBe(
      'select',
    );
  });

  it('prefers design field metadata over custom-block duplicate', () => {
    const items = [
      {
        type: 'select',
        field: 'equipment_id',
        label: '拖拽设备',
        options: [{ label: 'A', value: '1' }],
      },
      {
        type: 'custom-block',
        props: {
          renderMode: 'script',
          templateHtml:
            '<fd-field type="input" field="equipment_id" label="脚本设备" props=\'{}\'></fd-field>',
        },
      },
    ];
    const fields = extractFormDesignFields(items, {
      tableConfigs,
      includeSystemFields: false,
    });
    expect(fields).toHaveLength(1);
    expect(fields[0]?.label).toBe('拖拽设备');
    expect(fields[0]?.component).toBe('select');
    expect(fields[0]?.source).toBe('design');
  });

  it('excludes sub-table columns from custom-block template', () => {
    const items = [
      {
        type: 'custom-block',
        props: {
          renderMode: 'script',
          templateHtml: `
            <fd-field type="sub-table" field="lines" label="明细" props='{}'>
              <fd-field type="input" field="item_name" label="名称" props='{}'></fd-field>
            </fd-field>
            <fd-field type="input" field="remark" label="备注" props='{}'></fd-field>
          `,
        },
      },
    ];
    const fields = extractFormDesignFields(items, {
      tableConfigs,
      includeSystemFields: false,
    });
    expect(fields.map((f) => f.field)).toEqual(['remark']);
  });

  it('extracts nested layout fields inside custom-block wrapper div', () => {
    const items = [
      {
        type: 'custom-block',
        props: {
          renderMode: 'script',
          templateHtml: `
            <div>
              <fd-field type="input" field="equipment_code" label="设备编码" props='{}'></fd-field>
            </div>
          `,
        },
      },
    ];
    const fields = extractFormDesignFields(items, {
      tableConfigs,
      includeSystemFields: false,
    });
    expect(fields[0]?.field).toBe('equipment_code');
  });

  it('maps dbType and isNumeric from tableConfigs', () => {
    const items = [
      {
        type: 'input-number',
        field: 'amount',
        label: '金额',
      },
    ];
    const fields = extractFormDesignFields(items, {
      tableConfigs,
      includeSystemFields: false,
    });
    expect(fields[0]?.dbType).toBe('DECIMAL');
    expect(fields[0]?.isNumeric).toBe(true);
  });
});

describe('extractFormFieldOptions', () => {
  it('returns label/value pairs for form-selector options', () => {
    const options = extractFormFieldOptions([
      {
        type: 'custom-block',
        props: {
          renderMode: 'script',
          templateHtml:
            '<fd-field type="input" field="name" label="名称" props=\'{}\'></fd-field>',
        },
      },
    ]);
    expect(options).toEqual([{ label: '名称', value: 'name' }]);
  });
});

describe('extractFieldDataSourceMapFromItems', () => {
  it('includes custom-block template field dataSource', () => {
    const map = extractFieldDataSourceMapFromItems([
      {
        type: 'custom-block',
        props: {
          renderMode: 'script',
          templateHtml: `
            <fd-field type="select" field="status" label="状态"
              data-source='{"type":"dict","dictCode":"status"}'
              props='{}'></fd-field>
          `,
        },
      },
    ]);
    expect(map.status?.componentType).toBe('select');
    expect(map.status?.dataSource?.type).toBe('dict');
  });
});

describe('extractSubTableFieldsMapFromItems', () => {
  it('extracts sub-table columns including custom-block template fields', () => {
    const items = [
      {
        type: 'sub-table',
        field: 'lines',
        children: [
          {
            type: 'input',
            field: 'item_name',
            label: '名称',
          },
          {
            type: 'custom-block',
            props: {
              renderMode: 'script',
              templateHtml:
                '<fd-field type="input" field="item_qty" label="数量" props=\'{}\'></fd-field>',
            },
          },
        ],
      },
    ];
    const map = extractSubTableFieldsMapFromItems(items);
    expect(Object.keys(map)).toEqual(['lines']);
    expect(map.lines?.map((f) => f.field)).toEqual(['item_name', 'item_qty']);
  });
});
