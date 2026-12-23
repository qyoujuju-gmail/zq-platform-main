import { getDeptUsersApi } from '@/api/dept'

function normalizeDeptIds(value) {
  if (value === null || value === undefined || value === '') {
    return []
  }
  if (Array.isArray(value)) {
    return value.filter((item) => item !== null && item !== undefined && item !== '')
  }
  return [String(value)]
}

function buildLimitedScope(deptIds, includeChildren) {
  const uniqueIds = [...new Set(deptIds.filter(Boolean))]
  if (uniqueIds.length === 0) {
    return { mode: 'limited', deptIds: [], includeChildren }
  }
  return { mode: 'limited', deptIds: uniqueIds, includeChildren }
}

export function resolveSelectionScope(config, ctx = {}) {
  const type = config?.type || 'all'
  const includeChildren = config?.includeChildren !== false

  if (type === 'all') {
    return { mode: 'all', deptIds: [], includeChildren: true }
  }

  if (type === 'dept' || type === 'custom') {
    return buildLimitedScope(config?.deptIds || [], includeChildren)
  }

  if (type === 'currentDept') {
    return buildLimitedScope(normalizeDeptIds(ctx.currentUserDeptId), false)
  }

  if (type === 'currentDeptAndChildren') {
    return buildLimitedScope(normalizeDeptIds(ctx.currentUserDeptId), true)
  }

  if (type === 'formField') {
    const field = config?.formField
    if (!field || !ctx.formData) {
      return { mode: 'limited', deptIds: [], includeChildren }
    }
    return buildLimitedScope(normalizeDeptIds(ctx.formData[field]), includeChildren)
  }

  return { mode: 'all', deptIds: [], includeChildren: true }
}

function collectDescendantIds(node) {
  const ids = new Set([node.id])
  if (node.children?.length) {
    for (const child of node.children) {
      for (const id of collectDescendantIds(child)) {
        ids.add(id)
      }
    }
  }
  return ids
}

function findNodeById(nodes, id) {
  for (const node of nodes) {
    if (node.id === id) {
      return node
    }
    if (node.children?.length) {
      const found = findNodeById(node.children, id)
      if (found) {
        return found
      }
    }
  }
  return null
}

function cloneSubtree(node) {
  return {
    ...node,
    children: node.children?.map((child) => cloneSubtree(child)),
  }
}

export function getAllowedDeptIdSet(tree, resolved) {
  if (resolved.mode === 'all') {
    return new Set()
  }

  const allowed = new Set()
  for (const deptId of resolved.deptIds) {
    const node = findNodeById(tree, deptId)
    if (!node) {
      allowed.add(deptId)
      continue
    }
    if (resolved.includeChildren) {
      for (const id of collectDescendantIds(node)) {
        allowed.add(id)
      }
    } else {
      allowed.add(deptId)
    }
  }
  return allowed
}

export function filterDeptTree(tree, resolved) {
  if (resolved.mode === 'all') {
    return tree
  }
  if (resolved.deptIds.length === 0) {
    return []
  }

  const result = []
  for (const deptId of resolved.deptIds) {
    const node = findNodeById(tree, deptId)
    if (!node) {
      continue
    }
    if (resolved.includeChildren) {
      result.push(cloneSubtree(node))
    } else {
      result.push({ ...node, children: [] })
    }
  }
  return result
}

export function isDeptInScope(deptId, resolved, fullTree) {
  if (resolved.mode === 'all') {
    return true
  }
  if (!deptId) {
    return false
  }
  return getAllowedDeptIdSet(fullTree, resolved).has(deptId)
}

export function isUserInScope(user, resolved, fullTree) {
  if (resolved.mode === 'all') {
    return true
  }
  const deptId = user.dept_id || user.deptId
  if (!deptId) {
    return false
  }
  return isDeptInScope(deptId, resolved, fullTree)
}

export async function mergeDeptUsers(deptIds, includeChildren) {
  const uniqueIds = [...new Set(deptIds.filter(Boolean))]
  if (uniqueIds.length === 0) {
    return []
  }

  const userMap = new Map()
  await Promise.all(
    uniqueIds.map(async (deptId) => {
      try {
        const users = await getDeptUsersApi(deptId, { includeChildren })
        const list = Array.isArray(users) ? users : []
        for (const user of list) {
          if (user?.id && !userMap.has(user.id)) {
            userMap.set(user.id, user)
          }
        }
      } catch (error) {
        console.error(`Failed to load users for dept ${deptId}:`, error)
      }
    }),
  )

  return [...userMap.values()]
}
