export function getStepsProgressBase(props = {}) {
  const base = props.progressBase
  if (base === undefined || base === null || base === '') return 1
  const n = Number(base)
  return Number.isNaN(n) ? 1 : n
}

export function getStepsProgressMode(props = {}) {
  return props.progressMode === 'readwrite' ? 'readwrite' : 'readonly'
}

export function fieldValueToStepIndex(value, stepCount, progressBase) {
  if (value === undefined || value === null || value === '') return 0
  const num = Number(value)
  if (Number.isNaN(num)) return 0
  const index = Math.round(num) - progressBase
  return Math.max(0, Math.min(index, Math.max(0, stepCount - 1)))
}

export function stepIndexToFieldValue(index, progressBase) {
  return index + progressBase
}

export function resolveStepsMaxAllowedIndex(props = {}, formData = {}, stepCount = 0) {
  const progressField = props.progressField
  if (!progressField || stepCount <= 0) return Math.max(0, stepCount - 1)
  return fieldValueToStepIndex(formData[progressField], stepCount, getStepsProgressBase(props))
}

export function canActivateStepsIndex(targetIndex, props = {}, formData = {}, stepCount = 0) {
  if (targetIndex < 0 || targetIndex >= stepCount) return false
  if (!props.progressField) return true
  if (getStepsProgressMode(props) === 'readwrite') return true
  return targetIndex <= resolveStepsMaxAllowedIndex(props, formData, stepCount)
}

export function canGoStepsNext(activeIndex, props = {}, formData = {}, stepCount = 0) {
  if (stepCount <= 1 || activeIndex >= stepCount - 1) return false
  if (!props.progressField) return true
  if (getStepsProgressMode(props) === 'readwrite') return true
  return activeIndex < resolveStepsMaxAllowedIndex(props, formData, stepCount)
}

export function syncStepsProgressField(targetIndex, props = {}, formData = {}) {
  const progressField = props.progressField
  if (!progressField || getStepsProgressMode(props) !== 'readwrite') return
  const newVal = stepIndexToFieldValue(targetIndex, getStepsProgressBase(props))
  const currentRaw = formData[progressField]
  const currentNum = Number(currentRaw)
  if (
    currentRaw === undefined ||
    currentRaw === null ||
    currentRaw === '' ||
    Number.isNaN(currentNum) ||
    newVal > currentNum
  ) {
    formData[progressField] = newVal
  }
}
