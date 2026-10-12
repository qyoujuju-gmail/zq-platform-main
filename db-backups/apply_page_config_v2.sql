-- 焊接抽检看板 page_config：接线版（v2）
-- 页面 id: tiut-pP_8BvnaW-PWqC7K
-- 相比 v1：KPI 卡接 v_weld_inspection_summary；表格加 paramBindings；排行榜接 v_weld_inspection_top10
-- 备份见 db-backups/page_config_tiut_20261007_101618.json
UPDATE page_meta
SET page_config = jsonb_set(
  page_config::jsonb,
  '{widgets}',
  '[
    {
      "i": "kpi-total-lines", "id": "kpi-total-lines", "type": "stat-card", "title": "全厂总管线数",
      "x": 0, "y": 0, "w": 3, "h": 2, "minW": 2, "minH": 2,
      "props": {"title": "全厂总管线数", "trend": 0, "value": 0, "prefix": "", "suffix": "根", "bgColor": "var(--el-bg-color)", "iconName": "Users", "iconColor": "#409EFF", "trendLabel": ""},
      "style": {"padding": 16, "titleShow": true, "shadowBlur": 4, "titleAlign": "left", "titleColor": "", "borderColor": "", "borderStyle": "solid", "borderWidth": 0, "shadowColor": "rgba(0, 0, 0, 0.1)", "borderRadius": 8, "shadowEnabled": true, "shadowOffsetX": 0, "shadowOffsetY": 1, "titleFontSize": 14, "backgroundColor": "var(--el-bg-color)", "titleFontWeight": "normal"},
      "dataSource": {"type": "dataSource", "apiUrl": "", "apiBody": {}, "dataPath": "", "apiMethod": "GET", "apiParams": {}, "apiHeaders": {}, "fieldMappings": [{"source": "[0].total_lines", "target": "value"}], "paramBindings": [], "dataSourceCode": "v_weld_inspection_summary", "refreshEnabled": true, "refreshInterval": 0}
    },
    {
      "i": "kpi-total-joints", "id": "kpi-total-joints", "type": "stat-card", "title": "总焊口数",
      "x": 3, "y": 0, "w": 3, "h": 2, "minW": 2, "minH": 2,
      "props": {"title": "总焊口数", "trend": 0, "value": 0, "prefix": "", "suffix": "个", "bgColor": "var(--el-bg-color)", "iconName": "Activity", "iconColor": "#67C23A", "trendLabel": ""},
      "style": {"padding": 16, "titleShow": true, "shadowBlur": 4, "titleAlign": "left", "titleColor": "", "borderColor": "", "borderStyle": "solid", "borderWidth": 0, "shadowColor": "rgba(0, 0, 0, 0.1)", "borderRadius": 8, "shadowEnabled": true, "shadowOffsetX": 0, "shadowOffsetY": 1, "titleFontSize": 14, "backgroundColor": "var(--el-bg-color)", "titleFontWeight": "normal"},
      "dataSource": {"type": "dataSource", "apiUrl": "", "apiBody": {}, "dataPath": "", "apiMethod": "GET", "apiParams": {}, "apiHeaders": {}, "fieldMappings": [{"source": "[0].sum_total_joints", "target": "value"}], "paramBindings": [], "dataSourceCode": "v_weld_inspection_summary", "refreshEnabled": true, "refreshInterval": 0}
    },
    {
      "i": "kpi-gap", "id": "kpi-gap", "type": "stat-card", "title": "全厂欠抽合计",
      "x": 6, "y": 0, "w": 3, "h": 2, "minW": 2, "minH": 2,
      "props": {"title": "全厂欠抽合计", "trend": 0, "value": 0, "prefix": "", "suffix": "个", "bgColor": "var(--el-bg-color)", "iconName": "Bell", "iconColor": "#E6A23C", "trendLabel": ""},
      "style": {"padding": 16, "titleShow": true, "shadowBlur": 4, "titleAlign": "left", "titleColor": "", "borderColor": "", "borderStyle": "solid", "borderWidth": 0, "shadowColor": "rgba(0, 0, 0, 0.1)", "borderRadius": 8, "shadowEnabled": true, "shadowOffsetX": 0, "shadowOffsetY": 1, "titleFontSize": 14, "backgroundColor": "var(--el-bg-color)", "titleFontWeight": "normal"},
      "dataSource": {"type": "dataSource", "apiUrl": "", "apiBody": {}, "dataPath": "", "apiMethod": "GET", "apiParams": {}, "apiHeaders": {}, "fieldMappings": [{"source": "[0].sum_gap_cnt", "target": "value"}], "paramBindings": [], "dataSourceCode": "v_weld_inspection_summary", "refreshEnabled": true, "refreshInterval": 0}
    },
    {
      "i": "kpi-fixed-gap", "id": "kpi-fixed-gap", "type": "stat-card", "title": "固定口差额合计",
      "x": 9, "y": 0, "w": 3, "h": 2, "minW": 2, "minH": 2,
      "props": {"title": "固定口差额合计", "trend": 0, "value": 0, "prefix": "", "suffix": "个", "bgColor": "var(--el-bg-color)", "iconName": "Award", "iconColor": "#F56C6C", "trendLabel": ""},
      "style": {"padding": 16, "titleShow": true, "shadowBlur": 4, "titleAlign": "left", "titleColor": "", "borderColor": "", "borderStyle": "solid", "borderWidth": 0, "shadowColor": "rgba(0, 0, 0, 0.1)", "borderRadius": 8, "shadowEnabled": true, "shadowOffsetX": 0, "shadowOffsetY": 1, "titleFontSize": 14, "backgroundColor": "var(--el-bg-color)", "titleFontWeight": "normal"},
      "dataSource": {"type": "dataSource", "apiUrl": "", "apiBody": {}, "dataPath": "", "apiMethod": "GET", "apiParams": {}, "apiHeaders": {}, "fieldMappings": [{"source": "[0].sum_fixed_gap_cnt", "target": "value"}], "paramBindings": [], "dataSourceCode": "v_weld_inspection_summary", "refreshEnabled": true, "refreshInterval": 0}
    },
    {
      "i": "flt-line", "id": "flt-line", "type": "filter-input", "title": "管线号",
      "x": 0, "y": 2, "w": 4, "h": 1, "minW": 2, "minH": 1,
      "props": {"title": "", "paramKey": "filter_line_no", "label": "管线号", "placeholder": "输入管线号搜索（支持模糊）", "defaultValue": "", "labelPosition": "left", "labelWidth": 80, "labelAlign": "right", "componentSize": "default", "showBorder": false, "borderRadius": 4}
    },
    {
      "i": "flt-unit", "id": "flt-unit", "type": "filter-select", "title": "单元号",
      "x": 4, "y": 2, "w": 4, "h": 1, "minW": 2, "minH": 1,
      "props": {"title": "", "paramKey": "filter_unit_no", "label": "单元号", "placeholder": "全部（可多选）", "defaultValue": "", "multiple": true, "clearable": true, "optionSource": "dataSource", "options": [], "optionDataSourceCode": "v_weld_unit_list", "optionLabelField": "label", "optionValueField": "value", "labelPosition": "left", "labelWidth": 80, "labelAlign": "right", "componentSize": "default", "showBorder": false, "borderRadius": 4}
    },
    {
      "i": "flt-gap", "id": "flt-gap", "type": "filter-select", "title": "筛选条件",
      "x": 8, "y": 2, "w": 4, "h": 1, "minW": 2, "minH": 1,
      "props": {"title": "", "paramKey": "filter_gap", "label": "筛选条件", "placeholder": "", "defaultValue": "0", "multiple": false, "clearable": false, "optionSource": "static", "options": [{"label": "全部管线", "value": ""}, {"label": "只看欠抽", "value": "0"}], "optionDataSourceCode": "", "optionLabelField": "label", "optionValueField": "value", "labelPosition": "left", "labelWidth": 80, "labelAlign": "right", "componentSize": "default", "showBorder": false, "borderRadius": 4}
    },
    {
      "i": "abfb1bb2-09e9-4fc9-bef6-80957698aded", "id": "abfb1bb2-09e9-4fc9-bef6-80957698aded", "type": "data-table", "title": "数据表格",
      "x": 0, "y": 3, "w": 9, "h": 13, "minW": 4, "minH": 3,
      "props": {
        "data": [], "size": "small", "title": "管线抽检明细", "border": true, "stripe": true,
        "maxHeight": 520, "showSummary": true, "summaryType": "sum", "showIndex": false,
        "cellAlign": "right",
        "summaryColumns": [{"field": "total_joints", "enabled": true}, {"field": "welded_cnt", "enabled": true}, {"field": "need_commission_cnt", "enabled": true}, {"field": "commissioned_cnt", "enabled": true}, {"field": "sampled_cnt", "enabled": true}, {"field": "avail_cnt", "enabled": true}, {"field": "remain_cnt", "enabled": true}, {"field": "fixed_need_cnt", "enabled": true}, {"field": "fixed_commissioned_cnt", "enabled": true}, {"field": "gap_cnt", "enabled": true}, {"field": "fixed_gap_cnt", "enabled": true}],
        "columns": [
          {"prop": "unit_no", "label": "单元号", "width": 110, "fixed": true},
          {"prop": "line_no", "label": "管线号", "width": 240, "fixed": true},
          {"prop": "inspection_ratio_pct", "label": "检测比例", "width": 90, "align": "right"},
          {"prop": "total_joints", "label": "总焊口数", "width": 100, "align": "right"},
          {"prop": "welded_cnt", "label": "焊接完成数", "width": 110, "align": "right"},
          {"prop": "need_commission_cnt", "label": "需要委托数", "width": 110, "align": "right"},
          {"prop": "commissioned_cnt", "label": "有效委托数", "width": 110, "align": "right"},
          {"prop": "sampled_cnt", "label": "已抽数量", "width": 100, "align": "right"},
          {"prop": "avail_cnt", "label": "可委托数", "width": 100, "align": "right"},
          {"prop": "remain_cnt", "label": "剩余对焊口数", "width": 120, "align": "right"},
          {"prop": "fixed_need_cnt", "label": "固定口需求", "width": 110, "align": "right"},
          {"prop": "fixed_commissioned_cnt", "label": "已委托固定口", "width": 130, "align": "right"},
          {"prop": "last_active_date", "label": "最近活动日期", "width": 130, "align": "center"},
          {"prop": "gap_cnt", "label": "总差额", "width": 90, "align": "right"},
          {"prop": "fixed_gap_cnt", "label": "固定口差额", "width": 110, "align": "right"},
          {"prop": "action", "label": "操作", "width": 80, "align": "center", "showOverflowTooltip": false, "action": {"label": "抽口", "type": "primary", "path": "", "query": {"unit_no": "unit_no", "line_no": "line_no"}, "openInNewTab": false}}
        ]
      },
      "dataSource": {"type": "dataSource", "apiUrl": "", "apiBody": {}, "dataPath": "", "apiMethod": "GET", "apiParams": {}, "apiHeaders": {}, "fieldMappings": [], "paramBindings": [{"paramName": "unit_no", "globalKey": "filter_unit_no"}, {"paramName": "line_no", "globalKey": "filter_line_no"}, {"paramName": "gap_gt", "globalKey": "filter_gap"}], "dataSourceCode": "v_weld_inspection_dashboard", "refreshEnabled": true, "refreshInterval": 0}
    },
    {
      "i": "rank-top10", "id": "rank-top10", "type": "ranking-list", "title": "欠抽 TOP 10",
      "x": 9, "y": 3, "w": 3, "h": 13, "minW": 3, "minH": 3,
      "props": {"title": "欠抽 TOP 10", "items": []},
      "dataSource": {"type": "dataSource", "apiUrl": "", "apiBody": {}, "dataPath": "", "apiMethod": "GET", "apiParams": {}, "apiHeaders": {}, "fieldMappings": [{"source": "", "target": "items"}], "paramBindings": [], "dataSourceCode": "v_weld_inspection_top10", "refreshEnabled": true, "refreshInterval": 0}
    }
  ]'::jsonb
)::json
WHERE id = 'tiut-pP_8BvnaW-PWqC7K';
