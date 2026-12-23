/**
 * 公式计算 Composable
 * 支持主表和子表的公式计算，包括：
 * - 简单字段引用：{field}
 * - 聚合函数：SUM{subTable.field}、AVG{subTable.field}、MAX{subTable.field}、MIN{subTable.field}、COUNT{subTable.field}
 * - 日期差值：DATEDIFF{endField, startField, unit}
 */

/**
 * 安全的四则运算表达式求值器（不使用 new Function/eval，兼容微信小程序）
 * 支持：数字、+、-、*、/、括号
 * @param {string} expr
 * @returns {number|null}
 */
export function safeEvalExpression(expr) {
  try {
    const tokens = tokenize(expr)
    if (!tokens) return null
    const result = parseExpr(tokens, { pos: 0 })
    return result
  } catch (e) {
    return null
  }
}

function tokenize(expr) {
  const tokens = []
  let i = 0
  while (i < expr.length) {
    const ch = expr[i]
    if (ch === ' ') { i++; continue }
    if (ch >= '0' && ch <= '9' || ch === '.') {
      let num = ''
      while (i < expr.length && (expr[i] >= '0' && expr[i] <= '9' || expr[i] === '.')) {
        num += expr[i++]
      }
      tokens.push({ type: 'num', val: parseFloat(num) })
    } else if (ch === '+' || ch === '-' || ch === '*' || ch === '/') {
      tokens.push({ type: 'op', val: ch })
      i++
    } else if (ch === '(') {
      tokens.push({ type: 'lparen' })
      i++
    } else if (ch === ')') {
      tokens.push({ type: 'rparen' })
      i++
    } else {
      i++
    }
  }
  return tokens
}

// 递归下降解析器
function parseExpr(tokens, state) {
  return parseAddSub(tokens, state)
}

function parseAddSub(tokens, state) {
  let left = parseMulDiv(tokens, state)
  while (state.pos < tokens.length) {
    const tok = tokens[state.pos]
    if (tok.type === 'op' && (tok.val === '+' || tok.val === '-')) {
      state.pos++
      const right = parseMulDiv(tokens, state)
      left = tok.val === '+' ? left + right : left - right
    } else {
      break
    }
  }
  return left
}

function parseMulDiv(tokens, state) {
  let left = parseUnary(tokens, state)
  while (state.pos < tokens.length) {
    const tok = tokens[state.pos]
    if (tok.type === 'op' && (tok.val === '*' || tok.val === '/')) {
      state.pos++
      const right = parseUnary(tokens, state)
      if (tok.val === '*') {
        left = left * right
      } else {
        if (right === 0) throw new Error('division by zero')
        left = left / right
      }
    } else {
      break
    }
  }
  return left
}

function parseUnary(tokens, state) {
  if (state.pos < tokens.length && tokens[state.pos].type === 'op' && tokens[state.pos].val === '-') {
    state.pos++
    return -parsePrimary(tokens, state)
  }
  if (state.pos < tokens.length && tokens[state.pos].type === 'op' && tokens[state.pos].val === '+') {
    state.pos++
    return parsePrimary(tokens, state)
  }
  return parsePrimary(tokens, state)
}

function parsePrimary(tokens, state) {
  if (state.pos >= tokens.length) throw new Error('unexpected end')
  const tok = tokens[state.pos]
  if (tok.type === 'num') {
    state.pos++
    return tok.val
  }
  if (tok.type === 'lparen') {
    state.pos++
    const val = parseExpr(tokens, state)
    if (state.pos < tokens.length && tokens[state.pos].type === 'rparen') {
      state.pos++
    }
    return val
  }
  throw new Error('unexpected token: ' + JSON.stringify(tok))
}

/**
 * 修正旧格式条件表达式：model.field-name → model['field-name']
 */
export function fixConditionExpr(expr) {
  if (!expr) return expr
  return expr.replace(
    /model\.([a-zA-Z_]\w*(?:-[a-zA-Z0-9_]+)+)/g,
    "model['$1']",
  )
}

/**
 * 列表行条件求值（小程序安全模式，row.xxx → model.xxx）
 */
export function safeEvalRowCondition(condition, row) {
  if (!condition || !row) return true
  const expr = condition.replace(/\brow\./g, 'model.')
  return safeEvalCondition(expr, row)
}

/**
 * 评估表单项是否可见（showCondition / hideCondition / isHidden / __fieldStates__）
 */
export function evaluateItemVisibility(item, model, rootFormData) {
  if (!item) return true

  const root = rootFormData || model

  if (item.field && root?.__fieldStates__?.[item.field]?.hidden === true) {
    return false
  }

  if (item.isHidden) return false

  if (item.hideCondition) {
    try {
      const hideExpr = fixConditionExpr(item.hideCondition)
      if (safeEvalCondition(hideExpr, model)) return false
    } catch (error) {
      console.warn(`Hide condition error for field ${item.field}:`, error)
    }
  }

  if (!item.showCondition) return true

  try {
    const showExpr = fixConditionExpr(item.showCondition)
    return safeEvalCondition(showExpr, model)
  } catch (error) {
    console.warn(`Show condition error for field ${item.field}:`, error)
    return true
  }
}

/**
 * 安全的显隐条件求值器（不使用 new Function，兼容微信小程序）
 * 支持简单的比较表达式，如：model.field === 'value'、model.field > 0 等
 * @param {string} condition - 条件字符串
 * @param {Object} model - 表单数据
 * @returns {boolean}
 */
export function safeEvalCondition(condition, model) {
  if (!condition) return true
  try {
    // 替换 model.xxx 为实际值
    let expr = condition.trim()

    // 支持简单的比较：model.field op value
    // 支持 &&、|| 连接的多个条件
    return evalConditionExpr(expr, model)
  } catch (e) {
    console.warn('显隐条件执行失败:', e)
    return true
  }
}

function evalConditionExpr(expr, model) {
  // 处理 || 
  const orParts = splitByLogicalOp(expr, '||')
  if (orParts.length > 1) {
    return orParts.some(part => evalConditionExpr(part.trim(), model))
  }
  // 处理 &&
  const andParts = splitByLogicalOp(expr, '&&')
  if (andParts.length > 1) {
    return andParts.every(part => evalConditionExpr(part.trim(), model))
  }
  // 处理括号包裹
  if (expr.startsWith('(') && expr.endsWith(')')) {
    return evalConditionExpr(expr.slice(1, -1).trim(), model)
  }
  // 单个比较表达式
  return evalSingleCondition(expr, model)
}

function splitByLogicalOp(expr, op) {
  const parts = []
  let depth = 0
  let start = 0
  for (let i = 0; i < expr.length - op.length + 1; i++) {
    if (expr[i] === '(') depth++
    else if (expr[i] === ')') depth--
    else if (depth === 0 && expr.slice(i, i + op.length) === op) {
      parts.push(expr.slice(start, i))
      start = i + op.length
      i += op.length - 1
    }
  }
  parts.push(expr.slice(start))
  return parts
}

function evalSingleCondition(expr, model) {
  // 支持的操作符（按长度降序，避免 != 被解析为 !）
  const operators = ['!==', '===', '>=', '<=', '!=', '==', '>', '<']
  for (const op of operators) {
    const idx = expr.indexOf(op)
    if (idx !== -1) {
      const left = expr.slice(0, idx).trim()
      const right = expr.slice(idx + op.length).trim()
      const leftVal = resolveValue(left, model)
      const rightVal = parseLiteral(right)
      switch (op) {
        case '===': case '==': return leftVal == rightVal
        case '!==': case '!=': return leftVal != rightVal
        case '>': return leftVal > rightVal
        case '<': return leftVal < rightVal
        case '>=': return leftVal >= rightVal
        case '<=': return leftVal <= rightVal
      }
    }
  }
  // 无操作符，直接判断真假
  const val = resolveValue(expr, model)
  return !!val
}

function resolveValue(expr, model) {
  expr = expr.trim()
  // model.field 或 model['field']
  const modelDotMatch = expr.match(/^model\.([a-zA-Z_$][a-zA-Z0-9_$]*)$/)
  if (modelDotMatch) return model[modelDotMatch[1]]
  const modelBracketMatch = expr.match(/^model\[['"]([^'"]+)['"]\]$/)
  if (modelBracketMatch) return model[modelBracketMatch[1]]
  return parseLiteral(expr)
}

function parseLiteral(val) {
  val = val.trim()
  if (val === 'true') return true
  if (val === 'false') return false
  if (val === 'null') return null
  if (val === 'undefined') return undefined
  if ((val.startsWith("'") && val.endsWith("'")) || (val.startsWith('"') && val.endsWith('"'))) {
    return val.slice(1, -1)
  }
  const num = Number(val)
  if (!isNaN(num)) return num
  return val
}

// 正则表达式（不使用 lookbehind，兼容微信小程序 JS 引擎）
const AGGREGATE_REGEX = /(SUM|AVG|MAX|MIN|COUNT)\{([^}]+)\}/g
const DATEDIFF_REGEX = /DATEDIFF\{\s*([^,}]+)\s*,\s*([^,}]+)\s*(?:,\s*(days|hours|minutes)\s*)?\}/g
// 步骤 1/2 已替换 DATEDIFF/聚合，此处直接匹配剩余 {field}
const SIMPLE_FIELD_REGEX = /\{([^}]+)\}/g

/**
 * 解析日期值为 Date 对象
 * @param {any} value - 日期值
 * @returns {Date|null}
 */
function parseDateValue(value) {
  if (!value) return null
  if (value instanceof Date) return value
  if (typeof value === 'string' || typeof value === 'number') {
    const d = new Date(value)
    if (!isNaN(d.getTime())) return d
  }
  return null
}

/**
 * 计算两个日期的差值
 * @param {string} endField - 结束日期字段名
 * @param {string} startField - 开始日期字段名
 * @param {string} unit - 单位：days/hours/minutes
 * @param {Object} data - 表单数据
 * @returns {number|null}
 */
function computeDateDiff(endField, startField, unit, data) {
  const endVal = parseDateValue(data[endField.trim()])
  const startVal = parseDateValue(data[startField.trim()])
  if (!endVal || !startVal) return null
  const diffMs = endVal.getTime() - startVal.getTime()
  switch (unit) {
    case 'hours':
      return diffMs / (1000 * 60 * 60)
    case 'minutes':
      return diffMs / (1000 * 60)
    case 'days':
    default:
      return diffMs / (1000 * 60 * 60 * 24)
  }
}

/**
 * 计算子表聚合值
 * @param {string} fn - 聚合函数名：SUM/AVG/MAX/MIN/COUNT
 * @param {string} subTableField - 子表字段名
 * @param {string} childField - 子表中的字段名
 * @param {Object} data - 表单数据
 * @returns {number|null}
 */
function computeAggregate(fn, subTableField, childField, data) {
  const rows = data[subTableField]
  if (!Array.isArray(rows) || rows.length === 0) {
    return fn === 'COUNT' ? 0 : null
  }
  const values = []
  for (const row of rows) {
    const v = row[childField]
    const num = typeof v === 'number' ? v : parseFloat(v)
    if (!isNaN(num)) {
      values.push(num)
    }
  }
  if (fn === 'COUNT') return values.length
  if (values.length === 0) return null
  switch (fn) {
    case 'SUM':
      return values.reduce((a, b) => a + b, 0)
    case 'AVG':
      return values.reduce((a, b) => a + b, 0) / values.length
    case 'MAX':
      return Math.max(...values)
    case 'MIN':
      return Math.min(...values)
    default:
      return null
  }
}

/**
 * 计算公式表达式
 * @param {string} formula - 公式字符串
 * @param {Object} data - 表单数据（主表数据，包含子表数组）
 * @param {Object} rowData - 子表行数据（仅在子表内计算时使用）
 * @returns {number|null}
 */
export function evaluateFormula(formula, data, rowData = null) {
  if (!formula || !data) return null

  try {
    let expression = formula

    // 1. 替换 DATEDIFF{end, start, unit} -> 数值
    expression = expression.replace(
      new RegExp(DATEDIFF_REGEX.source, 'g'),
      (_match, endField, startField, unit) => {
        // 优先从行数据中取值，否则从主表数据中取
        const sourceData = rowData || data
        const result = computeDateDiff(endField, startField, unit || 'days', sourceData)
        return result !== null ? result.toString() : 'NaN'
      }
    )

    // 2. 替换聚合函数 SUM{subTable.field} -> 数值
    expression = expression.replace(
      new RegExp(AGGREGATE_REGEX.source, 'g'),
      (_match, fn, path) => {
        const dotIdx = path.indexOf('.')
        if (dotIdx === -1) return 'NaN'
        const subTableField = path.slice(0, dotIdx)
        const childField = path.slice(dotIdx + 1)
        const result = computeAggregate(fn, subTableField, childField, data)
        return result !== null ? result.toString() : 'NaN'
      }
    )

    // 3. 替换普通字段 {field} -> 数值
    expression = expression.replace(
      new RegExp(SIMPLE_FIELD_REGEX.source, 'g'),
      (_match, field) => {
        // 优先从行数据中取值，否则从主表数据中取
        const sourceData = rowData || data
        const value = sourceData[field]
        const numValue = typeof value === 'number' ? value : parseFloat(value)
        return isNaN(numValue) ? 'NaN' : numValue.toString()
      }
    )

    // 如果包含 NaN，说明有字段值缺失
    if (expression.includes('NaN')) return null

    // 清理非法字符，只保留数字和运算符
    expression = expression.replace(/[^0-9+\-*/().]/g, '')
    if (!expression) return null

    // 使用自定义求值器（微信小程序不支持 new Function）
    const result = safeEvalExpression(expression)

    if (typeof result === 'number' && !isNaN(result) && isFinite(result)) {
      return result
    }

    return null
  } catch (e) {
    console.warn('公式计算失败:', formula, e)
    return null
  }
}

/**
 * 收集公式中引用的所有依赖字段
 * @param {string} formula - 公式字符串
 * @returns {Object} { fields: string[], subTables: { field: string, childField: string }[], dateFields: string[] }
 */
export function collectFormulaDeps(formula) {
  const deps = {
    fields: [],
    subTables: [],
    dateFields: []
  }

  if (!formula) return deps

  let match

  // DATEDIFF 引用
  const dateDiffRe = new RegExp(DATEDIFF_REGEX.source, 'g')
  while ((match = dateDiffRe.exec(formula)) !== null) {
    const endField = (match[1] || '').trim()
    const startField = (match[2] || '').trim()
    if (endField) deps.dateFields.push(endField)
    if (startField) deps.dateFields.push(startField)
  }

  // 聚合引用
  const aggRe = new RegExp(AGGREGATE_REGEX.source, 'g')
  while ((match = aggRe.exec(formula)) !== null) {
    const path = match[2] || ''
    const dotIdx = path.indexOf('.')
    if (dotIdx !== -1) {
      deps.subTables.push({
        field: path.slice(0, dotIdx),
        childField: path.slice(dotIdx + 1)
      })
    }
  }

  // 普通字段引用
  const simpleRe = new RegExp(SIMPLE_FIELD_REGEX.source, 'g')
  while ((match = simpleRe.exec(formula)) !== null) {
    const fieldName = match[1] || ''
    if (fieldName && !fieldName.includes('.')) {
      deps.fields.push(fieldName)
    }
  }

  return deps
}

/**
 * 从表单配置中提取所有需要公式计算的字段
 * @param {Array} items - 表单配置项
 * @param {string} parentSubTable - 父级子表字段名（用于标识子表内的公式字段）
 * @returns {Array} 公式字段配置数组
 */
export function extractFormulaFields(items, parentSubTable = '') {
  const formulaFields = []

  if (!items || !Array.isArray(items)) return formulaFields

  for (const item of items) {
    // formula-input 组件
    if (item.type === 'formula-input' && item.props?.formula) {
      formulaFields.push({
        field: item.field,
        formula: item.props.formula,
        precision: item.props.precision ?? 2,
        inSubTable: parentSubTable,
        type: 'formula-input'
      })
    }

    // 支持公式计算的普通组件（input-number, money-input, slider, rate）
    if (item.props?.enableFormula && item.props?.formula) {
      formulaFields.push({
        field: item.field,
        formula: item.props.formula,
        precision: item.props.formulaPrecision ?? 2,
        inSubTable: parentSubTable,
        type: item.type
      })
    }

    // 递归处理子表
    if (item.type === 'sub-table' && item.children) {
      const subFields = extractFormulaFields(item.children, item.field)
      formulaFields.push(...subFields)
    }

    // 递归处理栅格布局
    if (item.type === 'grid' && item.columns) {
      for (const col of item.columns) {
        const colFields = extractFormulaFields(col.children || [], parentSubTable)
        formulaFields.push(...colFields)
      }
    }

    // 递归处理 tabs/collapse
    if ((item.type === 'tabs' || item.type === 'collapse') && item.items) {
      for (const panel of item.items) {
        const panelFields = extractFormulaFields(panel.children || [], parentSubTable)
        formulaFields.push(...panelFields)
      }
    }
  }

  return formulaFields
}

/**
 * 执行所有公式计算
 * @param {Object} formData - 表单数据（reactive 对象）
 * @param {Array} formulaFields - 公式字段配置数组
 */
export function executeFormulaCalculations(formData, formulaFields) {
  for (const config of formulaFields) {
    const { field, formula, precision, inSubTable } = config

    if (inSubTable) {
      // 子表内的公式计算
      const rows = formData[inSubTable]
      if (Array.isArray(rows)) {
        for (const row of rows) {
          const result = evaluateFormula(formula, formData, row)
          if (result !== null) {
            row[field] = Number(result.toFixed(precision))
          }
        }
      }
    } else {
      // 主表的公式计算
      const result = evaluateFormula(formula, formData)
      if (result !== null) {
        formData[field] = Number(result.toFixed(precision))
      }
    }
  }
}

/**
 * 创建公式计算的 watch 依赖收集函数
 * @param {Object} formData - 表单数据
 * @param {Array} formulaFields - 公式字段配置数组
 * @returns {Function} 返回依赖收集函数
 */
export function createFormulaDepsCollector(formData, formulaFields) {
  return () => {
    const deps = []
    
    for (const config of formulaFields) {
      const { formula, inSubTable } = config
      const formulaDeps = collectFormulaDeps(formula)

      // 收集普通字段依赖
      for (const field of formulaDeps.fields) {
        if (inSubTable) {
          // 子表内引用主表字段
          deps.push(formData[field])
        } else {
          deps.push(formData[field])
        }
      }

      // 收集日期字段依赖
      for (const field of formulaDeps.dateFields) {
        if (inSubTable) {
          // 子表内的日期字段，需要监听整个子表
          deps.push(JSON.stringify(formData[inSubTable]))
        } else {
          deps.push(formData[field])
        }
      }

      // 收集子表聚合依赖
      for (const subDep of formulaDeps.subTables) {
        // 深度监听子表数组
        deps.push(JSON.stringify(formData[subDep.field]))
      }

      // 如果是子表内的公式，监听整个子表
      if (inSubTable) {
        deps.push(JSON.stringify(formData[inSubTable]))
      }
    }

    return deps
  }
}

export default {
  evaluateFormula,
  collectFormulaDeps,
  extractFormulaFields,
  executeFormulaCalculations,
  createFormulaDepsCollector,
  fixConditionExpr,
  safeEvalRowCondition,
  evaluateItemVisibility,
}
