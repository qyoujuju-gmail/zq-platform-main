/** 子表单允许的最小行数（删除下限；必填时至少 1 行） */
export function getSubTableMinRows(props = {}) {
  const minRows = Math.max(0, Number(props.minRows) || 0)
  if (props.required) {
    return Math.max(minRows, 1)
  }
  return minRows
}

/** 新增表单时子表单的默认初始化行数 */
export function getSubTableInitialRowCount(props = {}) {
  if (props.autoRowsFromField) {
    return 0
  }
  return getSubTableMinRows(props)
}

/** 子表按选项自动行：写入驱动列的值与选中项缓存 */
export function applyAutoRowColumnValue(row, columnField, opt) {
  row[columnField] = opt.value
  const raw =
    opt._raw ??
    ({
      label: opt.label ?? opt.value,
      value: opt.value,
    })
  row[`${columnField}_selectedItem`] = raw
  row[`${columnField}_selectedItems`] = [raw]
}

/**
 * 按选项列表同步子表行：每个选项对应一行，驱动列写入 option.value。
 * 已存在相同驱动值的行会保留（含用户填写的其它列）。
 */
export function syncSubTableRowsFromColumnOptions(params) {
  const { subTableItem, columnField, options, rows, getColumnDefaultValue } =
    params

  const validOptions = options.filter(
    (o) => o.value !== undefined && o.value !== null && o.value !== '',
  )
  if (validOptions.length === 0) {
    return []
  }

  const existingByValue = new Map()
  for (const row of rows) {
    const v = row[columnField]
    if (v !== undefined && v !== null && v !== '') {
      existingByValue.set(String(v), row)
    }
  }

  const syncedRows = []
  for (const opt of validOptions) {
    const key = String(opt.value)
    let row = existingByValue.get(key)
    if (!row) {
      row = {
        _id: `${Date.now()}_${Math.random().toString(36).slice(2)}`,
      }
      subTableItem.children?.forEach((col) => {
        row[col.field] = getColumnDefaultValue(col)
      })
    }
    applyAutoRowColumnValue(row, columnField, opt)
    syncedRows.push(row)
  }

  return syncedRows
}

/** 子表行是否缺少驱动列自动填充值 */
export function subTableRowsNeedAutoRowSync(rows, columnField) {
  if (!rows.length) return true
  return rows.every((row) => {
    const v = row[columnField]
    return v === undefined || v === null || v === ''
  })
}
