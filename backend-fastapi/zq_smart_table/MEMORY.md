---
name: smart-table-link-nocodb-upgrade
description: Upgraded smart-table link fields with linked/unlinked split, extra fields display, ordering, view filtering
type: project
---

# SmartTable 关联字段优化记录

参考 NocoDB LTAR 实现，对 smart_table 关联字段进行了全面优化。

---

## 一、Bug 修复

### 1. Batch cell link 500
- **文件**: `backend-fastapi/zq_smart_table/api.py`
- **问题**: `/records/{id}/cells/batch` 收到 `{id, title}` 对象时未做提取，直接传给 `set_linked_records`
- **修复**: 加 `{id, title}` → ID 提取，与单 cell 路径一致

### 2. displayField 下拉为空
- **文件**: `web/.../FieldConfigDialog.vue`
- **问题**: `form.linkedTableId` watcher 因 reactive 链路的时序问题未触发，`linkedTablePreviewColumns` 为空
- **修复**: 提取出 `loadLinkPreview()` 函数，在编辑字段时显式调用

---

## 二、选择器分栏（Linked/Unlinked Split）

### 后端
- **`api.py`**: `search_records` endpoint 对所有 linkType 都传入 `check_field_id`（之前只对 oneToOne/oneToMany 生效）
- **`service.py`**: `search_records` 中 `exclude_source_id` 改为 `source_record_id == exclude_source_id`（之前是 `!=`），正确查询当前 source 已关联了哪些 target
- **`schema.py`**: `RecordSearchQuery` 增加 `source_record_id` 参数

### 前端
- **`LinkRecordSelector.vue`**: 重构为双 Tab 面板
  - 「已关联记录」tab：显示当前已关联列表，每行有展开箭头和删除按钮
  - 「选择记录」tab：显示可选的未关联记录（复用原有搜索 + 勾选逻辑）
  - 底部汇总显示所有已选 tag

---

## 三、选择器显示额外字段

### 后端
- **`schema.py`**: `RecordSearchResult` 增加 `extra_fields: Dict[str, Any]`
- **`service.py`**: `search_records` 返回目标表前 2 个非 link/lookup/rollup 字段的值（排除 display 字段自身）

### 前端
- **`api/smart-table.ts`**: `RecordSearchResultItem` 增加 `extra_fields` 类型
- **`LinkRecordSelector.vue`**: 列表项渲染额外字段值，以灰底 badge 形式显示

---

## 四、关联记录排序

### 后端
- **`model.py`**: `SmartTableLink` 继承 `BaseModel`（已有 `sort` 列，无需改表）
- **`service.py`**:
  - `set_linked_records`: 新增记录时取当前最大 sort + 1 赋值
  - `resolve_link_values`: 查询时加 `ORDER BY sort, id`
  - `reorder_linked_records`: 新方法，批量更新 sort 值
- **`schema.py`**: 新增 `LinkReorder` schema
- **`api.py`**: 新增 `PUT /links/reorder` endpoint

### 前端
- **`api/smart-table.ts`**: 新增 `reorderLinksApi()`
- **`LinkRecordSelector.vue`**: 已关联列表每行增加上下移动按钮，确认时自动持久化排序

---

## 五、视图筛选

### 后端
- **`schema.py`**: `RecordSearchQuery` 增加 `view_id` 参数
- **`api.py`**: `search_records` 解析 `view_id` 后读取视图配置中的 `filters` 和 `filterLogic`，作为 `extra_filters` 传入
- **`service.py`**: `search_records` 新增 `extra_filters` / `extra_filter_logic` 参数，复用 `SmartRecordService._build_filter_condition()` 构建筛选条件

### 前端
- **`api/smart-table.ts`**: `searchRecordsApi` 增加 `viewId` 参数
- **`LinkRecordSelector.vue`**: 在搜索框下方增加视图选择下拉框，切换时重新搜索
- **i18n**: 新增 `selectViewFilter` 字段

---

## 改动的完整文件清单

### 后端
| 文件 | 改动内容 |
|------|---------|
| `backend-fastapi/zq_smart_table/api.py` | 修复 batch 500；search_records 支持 is_linked 所有 linkType + view_id 过滤；新增 reorder endpoint |
| `backend-fastapi/zq_smart_table/service.py` | search_records 支持 extra_filters；set_linked_records 维护排序；新增 reorder_linked_records；resolve_link_values 按序返回 |
| `backend-fastapi/zq_smart_table/schema.py` | RecordSearchQuery 增加 source_record_id/view_id；RecordSearchResult 增加 extra_fields；新增 LinkReorder |

### 前端
| 文件 | 改动内容 |
|------|---------|
| `web/.../table/FieldConfigDialog.vue` | 提取 loadLinkPreview，编辑字段时显式加载预览数据 |
| `web/.../table/LinkRecordSelector.vue` | 分栏 UI、额外字段展示、上下排序、视图筛选下拉 |
| `web/.../table/TableGrid.vue` | 向 LinkRecordSelector 传入 recordId/fieldId/linkType |
| `web/.../api/smart-table.ts` | searchRecordsApi 增加 sourceRecordId/viewId；新增 reorderLinksApi；RecordSearchResultItem 增加 extra_fields |
| `web/.../locales/zh-CN/zq-smart-table.json` | 新增 linkedRecords/selectViewFilter |
| `web/.../locales/en-US/zq-smart-table.json` | 新增 linkedRecords/selectViewFilter |

### 关键数据结构
```
SmartTableLink:
  id, field_id, source_record_id, target_record_id, sort (继承 BaseModel), is_deleted

RecordSearchResult:
  id, title, is_linked, extra_fields: { fieldId: value }

RecordSearchQuery:
  keyword, limit, field_id, source_record_id, view_id

LinkReorder:
  field_id, source_record_id, target_record_ids: [orderedIds]
```
