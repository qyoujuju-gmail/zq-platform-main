<script lang="ts" setup>
import type {
  WeldJointCandidate,
  WeldJointPickerEmits,
  WeldJointPickerProps,
} from './types';

import { computed, nextTick, ref } from 'vue';

import {
  ElButton,
  ElCheckbox,
  ElInput,
  ElMessage,
  ElMessageBox,
} from 'element-plus';

import { executeDataSourceGetApi } from '#/api/core/data-source';
import { ZqDialog } from '#/components/zq-dialog';

defineOptions({
  name: 'WeldJointPicker',
  inheritAttrs: false,
});

const props = withDefaults(defineProps<WeldJointPickerProps>(), {
  modelValue: null,
  rootModel: undefined,
  weldRow: undefined,
  externalSelectedValues: () => [],
  weldPickerConfig: undefined,
  disabled: false,
  clearable: true,
  placeholder: '点击选择焊口',
  dialogTitle: '选择焊口',
  expandMultipleToRows: false,
});

const emit = defineEmits<WeldJointPickerEmits>();

// ===== 配置与主表上下文 =====

const cfg = computed(() => {
  const c = props.weldPickerConfig || {};
  return {
    valueField: c.valueField || 'weld_joint_id',
    candidateCode: c.candidateCode || 'weld_pick_candidates',
    dialogWidth: c.dialogWidth || '1080px',
  };
});

const sf = computed(() => {
  const s = props.weldPickerConfig?.sourceFields || {};
  return {
    unitNo: s.unitNo || 'unit_no',
    lineNo: s.lineNo || 'line_no',
    weldingType: s.weldingType || 'welding_type',
    batchNo: s.batchNo || 'batch_no',
    inspectionMethod: s.inspectionMethod || 'inspection_method',
  };
});

const ctx = computed(() => {
  const m = props.rootModel || {};
  const f = sf.value;
  return {
    unit_no: m[f.unitNo],
    line_no: m[f.lineNo],
    welding_type: m[f.weldingType],
    batch_no: m[f.batchNo],
    inspection_method: m[f.inspectionMethod],
  };
});

/** 主表关联字段是否就绪：单元号 + 管线号 缺一不可，否则不拉全表 */
const ready = computed(() => !!(ctx.value.unit_no && ctx.value.line_no));

// ===== 数据加载 =====

const rows = ref<WeldJointCandidate[]>([]);
const loading = ref(false);
const itemsMap = ref<Map<string, WeldJointCandidate>>(new Map());

async function fetchCandidates() {
  if (!ready.value) {
    rows.value = [];
    return;
  }
  loading.value = true;
  try {
    const params: Record<string, any> = {
      p_unit_no: ctx.value.unit_no,
      p_line_no: ctx.value.line_no,
    };
    if (ctx.value.welding_type) params.p_welding_type = ctx.value.welding_type;
    if (ctx.value.batch_no) params.p_batch_no = ctx.value.batch_no;
    if (ctx.value.inspection_method)
      params.p_inspection_method = ctx.value.inspection_method;

    const resp: any = await executeDataSourceGetApi(
      cfg.value.candidateCode,
      params,
    );
    const list: WeldJointCandidate[] = Array.isArray(resp)
      ? resp
      : (resp?.list ?? resp?.data ?? resp?.items ?? []);

    rows.value = list;
    const map = new Map(itemsMap.value);
    const vf = cfg.value.valueField;
    for (const r of list) {
      if (r?.[vf] !== undefined && r?.[vf] !== null)
        map.set(String(r[vf]), r);
    }
    itemsMap.value = map;
  } catch (error) {
    console.error('[weld-joint-picker] 候选口池加载失败:', error);
    rows.value = [];
  } finally {
    loading.value = false;
  }
}

// ===== 过滤条（池子很小，前端过滤，不再请求）=====

const kwNo = ref('');
const kwWelder = ref('');
const kwAny = ref('');
const onlyFixed = ref(false);

function match(haystack: Array<null | string | undefined>, needle: string) {
  const n = needle.trim().toLowerCase();
  if (!n) return true;
  return haystack
    .filter(Boolean)
    .join(' ')
    .toLowerCase()
    .includes(n);
}

const filtered = computed(() =>
  rows.value.filter((r) => {
    if (onlyFixed.value && !r.is_fixed) return false;
    if (!match([r.weld_no, r.weld_joint_no], kwNo.value)) return false;
    if (!match([r.welder_no, r.welder], kwWelder.value)) return false;
    if (
      !match(
        [
          r.weld_no,
          r.weld_joint_no,
          r.welder_no,
          r.welder,
          r.spec,
          r.material,
          r.welding_method,
        ],
        kwAny.value,
      )
    )
      return false;
    return true;
  }),
);

// ===== 分组页签 =====

const tab = ref<'inBatch' | 'locked' | 'new'>('new');

const groups = computed(() => ({
  // 可新增：已焊接且未委托
  new: filtered.value.filter((r) => r.is_selectable),
  // 已进本批次：可见、带标记，P2 阶段仍可勾选（改所属批次留 P4）
  inBatch: filtered.value.filter((r) => r.in_current_batch),
  // 不可选：未焊接 / 已委托
  locked: filtered.value.filter((r) => !r.is_selectable && !r.in_current_batch),
}));

const tabRows = computed(() => groups.value[tab.value]);

const tabs = computed(() => [
  { key: 'new' as const, label: '可新增', count: groups.value.new.length },
  {
    key: 'inBatch' as const,
    label: '已进本批次',
    count: groups.value.inBatch.length,
  },
  { key: 'locked' as const, label: '不可选', count: groups.value.locked.length },
]);

// ===== 勾选 =====

const selectedIds = ref<Set<string>>(new Set());

function idOf(r: WeldJointCandidate): string {
  return String(r?.[cfg.value.valueField] ?? '');
}

function isChecked(r: WeldJointCandidate): boolean {
  return selectedIds.value.has(idOf(r));
}

function toggle(r: WeldJointCandidate) {
  if (!r.is_selectable) {
    ElMessage.warning(r.lock_reason || '该焊口不可选');
    return;
  }
  const id = idOf(r);
  if (selectedIds.value.has(id)) selectedIds.value.delete(id);
  else selectedIds.value.add(id);
  selectedIds.value = new Set(selectedIds.value);
}

/** 全选当前页签里可选的 */
function selectAllCurrent() {
  for (const r of tabRows.value) {
    if (r.is_selectable) selectedIds.value.add(idOf(r));
  }
  selectedIds.value = new Set(selectedIds.value);
}

function clearAll() {
  selectedIds.value = new Set();
}

/** 触发框上的「已选 N 口」：含子表其它行已有的值 */
const checkedCount = computed(() => {
  const s = new Set(selectedIds.value);
  for (const v of props.externalSelectedValues || []) {
    if (v) s.add(String(v));
  }
  if (props.modelValue) s.add(String(props.modelValue));
  return s.size;
});

// ===== 覆盖板（P3-a）：焊工覆盖 + 已抽固定口 =====
// 口径读「应用配置」（weld_app_config 的 welder_coverage_scope：cumulative 默认 / batch 本批次），
// 读不到一律回落累计口径 —— 与 §100 里 p_mode 的默认值同款。
// 固定口「已落实 = 已委托（历史）+ 本次已选」，与《生成委托_模拟交互.html》v0.4 同一口径。

const covMode = ref<'batch' | 'cumulative'>('cumulative');
/** 有没有真读到应用配置：没读到就是回落默认口径，面板要把这件事写出来，别让人猜 */
const covModeLoaded = ref(false);
const covRows = ref<any[]>([]);
const covLoading = ref(false);
const fixedNeed = ref(0);
const fixedCommissioned = ref(0);

/** 数据源执行接口的返回可能是数组，也可能包一层 */
function pickList(resp: any): any[] {
  return Array.isArray(resp)
    ? resp
    : (resp?.list ?? resp?.data ?? resp?.items ?? []);
}

async function readCovMode() {
  try {
    const list = pickList(await executeDataSourceGetApi('weld_app_config', {}));
    // 口径 = 「应用配置」里 welder_coverage_by_batch 这条的**启用开关**：
    // 启用 → 本批次口径（必须在本张批次单里抽到才算覆盖）
    // 停用 → 累计口径（默认，一个焊工号曾经被抽检过即算覆盖）
    const hit = list.find(
      (r: any) => r?.config_key === 'welder_coverage_by_batch',
    );
    const on =
      hit?.status === true || hit?.status === 't' || hit?.status === 'true';
    covMode.value = on ? 'batch' : 'cumulative';
    covModeLoaded.value = Boolean(hit);
  } catch {
    covMode.value = 'cumulative';
    covModeLoaded.value = false;
  }
}

async function loadCoverage() {
  await readCovMode();
  covLoading.value = true;
  try {
    const [covResp, dashResp] = await Promise.all([
      executeDataSourceGetApi('weld_pick_coverage', {
        p_unit_no: ctx.value.unit_no,
        p_line_no: ctx.value.line_no,
        p_welding_type: ctx.value.welding_type,
        p_batch_no: ctx.value.batch_no,
        p_mode: covMode.value,
      }),
      executeDataSourceGetApi('v_weld_inspection_dashboard', {
        unit_no: ctx.value.unit_no,
        line_no: ctx.value.line_no,
        welding_type: ctx.value.welding_type,
        method_group: ctx.value.inspection_method || '',
        gap_gt: '',
      }),
    ]);
    covRows.value = pickList(covResp);

    // 固定口需求 / 已委托：看板视图按「检测方式」分行，取本批次检测方式那一行；
    // 主表没填检测方式时不过滤，保持与看板一致的合计口径
    const dash = pickList(dashResp).filter(
      (r: any) =>
        !ctx.value.inspection_method ||
        r?.method_group === ctx.value.inspection_method,
    );
    fixedNeed.value = dash.reduce(
      (s: number, r: any) => s + Number(r?.fixed_need_cnt || 0),
      0,
    );
    fixedCommissioned.value = dash.reduce(
      (s: number, r: any) => s + Number(r?.fixed_commissioned_cnt || 0),
      0,
    );
  } catch (error) {
    console.error('[weld-joint-picker] 覆盖板加载失败:', error);
    covRows.value = [];
    fixedNeed.value = 0;
    fixedCommissioned.value = 0;
  } finally {
    covLoading.value = false;
  }
}

const covModeLabel = computed(() =>
  covMode.value === 'batch' ? '本批次（必须本次抽到）' : '累计（不看批次）',
);

/** 候选行里的焊工号（多焊工是 JSON 数组字符串，先拆再比；与数据源 unnest 的口径一致） */
function welderNosOf(row: any): string[] {
  return String(row?.welder_no ?? '')
    .replace(/[[\]"]/g, '')
    .split(',')
    .map((s) => s.trim())
    .filter(Boolean);
}

/** 当前勾选里各焊工各占几口 —— 实时算，勾/取消立刻反映，不再等重新拉数 */
const pickedByWelder = computed(() => {
  const map = new Map<string, number>();
  for (const id of selectedIds.value) {
    const row = itemsMap.value.get(String(id));
    if (!row) continue;
    for (const no of welderNosOf(row)) map.set(no, (map.get(no) || 0) + 1);
  }
  return map;
});

/**
 * 焊工覆盖行（实时版）：本次抽到几口由当前勾选现算；
 * 「历史已抽」仍用数据源那份 covered（它统计的是"曾经被抽检过"，勾选一改就过期，只作历史判断）。
 */
const covList = computed(() =>
  covRows.value.map((r: any) => {
    const picked = pickedByWelder.value.get(String(r.welder_no)) || 0;
    const hist = Boolean(r.covered);
    return {
      ...r,
      picked_live: picked,
      covered_live: picked > 0 || (covMode.value === 'cumulative' && hist),
      by_hist: picked === 0 && hist,
    };
  }),
);
/** 本次抽到的焊工数（本批次口径下这就是"已抽到几人"） */
const covPickedCount = computed(
  () => covList.value.filter((r: any) => r.picked_live > 0).length,
);
const covMiss = computed(() =>
  covList.value.filter((r: any) => !r.covered_live),
);
/** 靠历史批次覆盖的人数（累计口径下才可能出现） */
const covByHistCount = computed(
  () => covList.value.filter((r: any) => r.by_hist).length,
);
const covMissNames = computed(() =>
  covMiss.value.map((r: any) => String(r.welder || r.welder_no)).join('、'),
);

const fixedPoolNew = computed(
  () => rows.value.filter((r) => r.is_fixed && !r.in_current_batch).length,
);
const fixedPoolOld = computed(
  () => rows.value.filter((r) => r.is_fixed && r.in_current_batch).length,
);
/** 本次已选（含弹窗打开时从子表其它行带进来的值）里的固定口 */
const fixedPickedNow = computed(() => {
  let n = 0;
  for (const id of selectedIds.value) {
    if (itemsMap.value.get(String(id))?.is_fixed) n += 1;
  }
  return n;
});
const fixedGot = computed(() => fixedCommissioned.value + fixedPickedNow.value);
const fixedGap = computed(() =>
  Math.max(0, fixedNeed.value - fixedGot.value),
);

// ===== 卡片展示 =====

/** 未焊接口没有焊口号，用焊口编号兜底 —— 显示标识规则只写在这里 */
function mainNo(r: WeldJointCandidate): string {
  return String(r.weld_no || r.weld_joint_no || '');
}

function mainNoKind(r: WeldJointCandidate): string {
  return r.weld_no ? '焊口号' : '焊口编号';
}

function welderText(r: WeldJointCandidate): string {
  return [r.welder_no, r.welder].filter(Boolean).join(' ') || '—';
}

function cardBadges(r: WeldJointCandidate): string[] {
  const list: string[] = [];
  if (r.is_fixed) list.push('固定口');
  if (r.in_current_batch) list.push('已在本批次');
  if (!r.is_welded) list.push('未焊接');
  else if (r.is_commissioned) list.push('已委托');
  return list;
}

// ===== 弹窗开关 / 确认 / 清空 =====

const dialogVisible = ref(false);

function openDialog() {
  if (props.disabled) return;
  const init = new Set<string>();
  if (props.modelValue) init.add(String(props.modelValue));
  for (const v of props.externalSelectedValues || []) {
    if (v) init.add(String(v));
  }
  selectedIds.value = init;
  tab.value = 'new';
  dialogVisible.value = true;
  fetchCandidates();
  loadCoverage();
}

/**
 * 找出「装着当前行的那个子表数组」。
 * 不新增 prop：主表数据里唯一一个按对象同一性包含当前行的数组，就是子表行数组。
 * 找不到就返回 undefined（调用方按空处理，不会误改别的数据）。
 */
function resolveSubTableRows(): any[] | undefined {
  const root: any = props.rootModel;
  const cur: any = props.weldRow;
  if (!root || typeof root !== 'object' || !cur) return undefined;
  for (const v of Object.values(root)) {
    if (Array.isArray(v) && v.includes(cur)) return v as any[];
  }
  return undefined;
}

/**
 * 二次确认（§109）：焊工没覆盖全 / 固定口不足时，点「确定」软拦一次。
 * 只提醒、不阻断 —— 点「继续」照常放行（与模拟页 v0.4 的二次确认同义，
 * 只是从 toast「再点一次确定」换成一次性弹窗，逻辑更直白）。
 * 签名里带上了当前选中集合：改了选择就会再提醒一次，与 v0.4 的 SEL.warned 重置同义。
 */
const confirmSig = ref('');

async function handleConfirm() {
  const sig = `${[...selectedIds.value].sort().join(',')}|${covMissNames.value}|${fixedGap.value}`;
  const gaps: string[] = [];
  if (covMiss.value.length) {
    gaps.push(`还有 ${covMiss.value.length} 名焊工没覆盖：${covMissNames.value}`);
  }
  if (fixedGap.value > 0) {
    gaps.push(
      `固定口还差 ${fixedGap.value} 口（已落实 ${fixedGot.value} / 需求 ${fixedNeed.value}）`,
    );
  }
  if (gaps.length && confirmSig.value !== sig) {
    confirmSig.value = sig;
    try {
      await ElMessageBox.confirm(gaps.join('；'), '抽口前再确认一下', {
        type: 'warning',
        confirmButtonText: '继续',
        cancelButtonText: '返回检查',
      });
    } catch {
      return; // 「返回检查」或关闭弹窗 → 选中不丢，弹窗不关
    }
  }
  await applyConfirm();
}

async function applyConfirm() {
  const items = [...selectedIds.value]
    .map((id) => itemsMap.value.get(id))
    .filter(Boolean) as WeldJointCandidate[];

  // ---- 展开模式判定 ----
  // ⚠ 只认 prop 不够：外层「展开为多行」开关原先只对 form-selector 下发，选口收不到 prop，
  //   就会走下面的常规分支，把第一个选中值的口号抢先写进当前行。后果正是现场看到的：
  //   平台 expandSelectedItemsToRows() 误判「当前行已有值」→ 跳过 fillLinkedFieldsFromItem
  //   （本行工序/焊口号不回填）；该值又进了 existingValues，第一个选中项被过滤掉
  //   （首个口号重复出现）。
  //   再用「能否在 rootModel 里按对象同一性解析出装着本行的子表数组」兜底：
  //   顶层表单上的选口解析不出数组，仍走常规赋值分支，值不会丢。
  const rows = resolveSubTableRows();
  const cur: any = props.weldRow;
  const expand = props.expandMultipleToRows && !!rows && !!cur;

  // ---- 非展开模式：组件自己把值交给外层 v-model ----
  if (!expand) {
    const vf = cfg.value.valueField;
    const primary = items[0]?.[vf]
      ? String(items[0][vf])
      : (props.modelValue ?? null);
    emit('update:modelValue', primary);
    emit('change', primary);
    emit('select-item', items);
    dialogVisible.value = false;
    return;
  }

  // ---- 展开模式：行值写入 / 多行展开 / 值关联填充全交给平台 ----
  // 这里**不能** emit update:modelValue / change（理由见上）。
  const idsBefore = new Set<string>(
    (rows || []).map((r: any) => r?._id).filter(Boolean) as string[],
  );

  emit('select-item', items);
  dialogVisible.value = false;

  if (!rows || !cur) return;
  await nextTick();

  const vf = cfg.value.valueField;
  // 平台已经把值落到当前行了 → 不动
  const filled =
    cur[vf] !== undefined && cur[vf] !== null && String(cur[vf]).trim() !== '';
  if (filled) return;

  // 平台把这一项也放进了新行（当前行没拿到值）→ 把第一个新行整体挪进当前行。
  // 复用平台已经算好的值（同步主表字段 + 值关联列），不自己重算，避免两套口径。
  const added = (rows as any[]).filter(
    (r: any) => r?._id && !idsBefore.has(String(r._id)),
  );
  if (added.length === 0) return;

  const first: any = added[0];
  for (const k of Object.keys(first)) cur[k] = first[k];
  if (first._isEditing) cur._isEditing = true;
  const at = (rows as any[]).indexOf(first);
  if (at !== -1) (rows as any[]).splice(at, 1);
}

function handleClear() {
  if (props.disabled) return;
  selectedIds.value = new Set();
  emit('update:modelValue', null);
  emit('change', null);
  emit('select-item', undefined);
}

/** 触发框显示：优先用当前行里已回填的焊口号 / 焊口编号 */
const triggerLabel = computed(() => {
  const rowNo = props.weldRow?.weld_no || props.weldRow?.weld_joint_no;
  if (rowNo) return String(rowNo);

  const id = props.modelValue ? String(props.modelValue) : '';
  if (!id) return '';
  const hit = itemsMap.value.get(id);
  if (hit) return mainNo(hit);
  for (const r of rows.value) {
    if (idOf(r) === id) return mainNo(r);
  }
  return id;
});
</script>

<template>
  <div class="weld-joint-picker">
    <!-- 触发框：只读，点击开弹窗 -->
    <div
      class="wjp-trigger"
      :class="{ 'is-disabled': disabled, 'is-empty': !triggerLabel }"
      @click="openDialog"
    >
      <span class="wjp-trigger-main">{{
        triggerLabel || placeholder
      }}</span>
      <span v-if="checkedCount > 0" class="wjp-trigger-count">
        {{ checkedCount }} 口
      </span>
      <span
        v-if="clearable && triggerLabel && !disabled"
        class="wjp-trigger-clear"
        title="清空"
        @click.stop="handleClear"
        >×</span
      >
    </div>

    <ZqDialog
      v-model="dialogVisible"
      :title="dialogTitle"
      :width="cfg.dialogWidth"
      append-to-body
      destroy-on-close
      :show-fullscreen-button="false"
      class="wjp-dialog h-[88%]"
    >
      <!-- 依赖未就绪：不请求，避免主表联动字段为空时全表拉取 -->
      <div v-if="!ready" class="wjp-empty wjp-not-ready">
        请先填写「单元号」「管线号」后再选择焊口
      </div>

      <div v-else class="wjp-body">
        <!-- 过滤条 -->
        <div class="wjp-filter">
          <ElInput
            v-model="kwNo"
            class="wjp-filter-item"
            clearable
            placeholder="焊口号 / 焊口编号"
          />
          <ElInput
            v-model="kwWelder"
            class="wjp-filter-item"
            clearable
            placeholder="焊工号 / 姓名"
          />
          <ElInput
            v-model="kwAny"
            class="wjp-filter-item"
            clearable
            placeholder="关键字（规格、材质、焊接方式…）"
          />
          <ElCheckbox v-model="onlyFixed" class="wjp-filter-fixed">
            只筛固定口
          </ElCheckbox>
          <ElButton :loading="loading" @click="fetchCandidates">刷新</ElButton>
        </div>

        <!-- 分组页签 -->
        <div class="wjp-tabs">
          <button
            v-for="t in tabs"
            :key="t.key"
            class="wjp-tab"
            :class="{ active: tab === t.key }"
            @click="tab = t.key"
          >
            {{ t.label }}
            <span class="wjp-tab-count">{{ t.count }}</span>
          </button>
          <div class="wjp-tabs-actions">
            <ElButton size="small" @click="selectAllCurrent">全选当前</ElButton>
            <ElButton size="small" @click="clearAll">清空</ElButton>
          </div>
        </div>

        <!-- 平铺卡片 -->
        <div class="wjp-grid-wrap">
          <div v-if="loading" class="wjp-empty">加载中…</div>
          <div v-else-if="tabRows.length === 0" class="wjp-empty">
            当前分组下没有焊口
          </div>
          <div v-else class="wjp-grid">
            <div
              v-for="r in tabRows"
              :key="idOf(r)"
              class="wjp-card"
              :class="{
                selected: isChecked(r),
                disabled: !r.is_selectable,
              }"
              @click="toggle(r)"
            >
              <div class="wjp-card-head">
                <span class="wjp-card-no">{{ mainNo(r) || '—' }}</span>
                <span class="wjp-card-kind">{{ mainNoKind(r) }}</span>
              </div>

              <div class="wjp-card-meta">
                <span>规格</span><b>{{ r.spec || '—' }}</b>
                <span>材质</span><b>{{ r.material || '—' }}</b>
                <span>焊工</span><b>{{ welderText(r) }}</b>
                <span>方式</span><b>{{ r.welding_method || '—' }}</b>
              </div>

              <div class="wjp-card-badges">
                <span
                  v-for="b in cardBadges(r)"
                  :key="b"
                  class="wjp-badge"
                  :class="{
                    fixed: b === '固定口',
                    info: b === '已在本批次',
                    muted: b === '未焊接' || b === '已委托',
                  }"
                  >{{ b }}</span
                >
              </div>

              <span v-if="!r.is_selectable" class="wjp-card-lock">
                {{ r.lock_reason || '不可选' }}
              </span>
            </div>
          </div>
        </div>

        <!-- 覆盖板：只读核算。口径改「应用配置 → welder_coverage_scope」 -->
        <aside v-loading="covLoading" class="wjp-cov">
          <!-- 焊工覆盖 -->
          <div class="wjp-cov-h">
            <span>焊工覆盖</span>
            <b>{{ covRows.length }} 名</b>
          </div>
          <div class="wjp-cov-tip">
            抽口口径 {{ covModeLabel }}
            <span v-if="!covModeLoaded" class="wjp-cov-nocfg">
              （没读到应用配置项 welder_coverage_by_batch，按默认累计口径算）
            </span>
          </div>
          <div class="wjp-cov-list">
            <div v-if="!covList.length" class="wjp-cov-empty">
              该管线该焊接方式下查不到焊接记录
            </div>
            <div
              v-for="r in covList"
              :key="r.welder_no"
              class="wjp-cov-row"
            >
              <span class="no">{{ r.welder_no }}</span>
              <span class="nm">{{ r.welder || '—' }}</span>
              <span class="ct"
                ><b>{{ r.picked_live }}</b>/{{ r.total_cnt }}</span
              >
              <span
                class="st"
                :class="{
                  ok: r.picked_live > 0,
                  warn: r.by_hist,
                  bad: !r.covered_live,
                }"
              >
                {{
                  r.picked_live > 0
                    ? '已覆盖'
                    : r.by_hist
                      ? '历史已抽'
                      : '未覆盖'
                }}
              </span>
            </div>
          </div>
          <div
            class="wjp-cov-foot"
            :class="!covRows.length ? 'warn' : covMiss.length ? 'bad' : 'ok'"
          >
            <template v-if="!covRows.length">
              该管线该焊接方式下<b>查不到焊接记录</b>，无法校验覆盖。
            </template>
            <template v-else-if="covMode === 'batch'">
              <b>本批次口径</b>：{{ covRows.length }} 名焊工，本次抽到
              <b>{{ covPickedCount }}</b> 名<template v-if="covMiss.length"
                >，还差 <b>{{ covMiss.length }}</b> 名：<br />{{ covMissNames }}
                —— <b>本批次不满足 100% 覆盖</b></template
              ><template v-else>，<b>本次全部抽到</b>，满足要求。</template>
            </template>
            <template v-else-if="covMiss.length">
              <b>累计口径</b>：{{ covRows.length }} 名焊工，已覆盖
              <b>{{ covRows.length - covMiss.length }}</b> 名{{
                covByHistCount ? `（其中 ${covByHistCount} 名靠历史批次）` : ''
              }}，还差 <b>{{ covMiss.length }}</b> 名：<br />{{ covMissNames }} ——
              <b>尚未 100% 覆盖</b>
            </template>
            <template v-else>
              <b>累计口径</b>：{{ covRows.length }} 名焊工<b>全部覆盖</b
              >{{
                covByHistCount ? `（其中 ${covByHistCount} 名靠历史批次，本次未抽）` : ''
              }}，满足抽口要求。
            </template>
          </div>

          <!-- 已抽固定口 -->
          <div class="wjp-cov-h">
            <span>已抽固定口</span>
            <b>需求 {{ fixedNeed }} 口</b>
          </div>
          <div class="wjp-cov-kv">
            <span>已委托（历史）</span><b>{{ fixedCommissioned }} 口</b>
            <span>本次已选</span><b>{{ fixedPickedNow }} 口</b>
            <span>池中固定口</span><b>{{ fixedPoolNew }} 口</b>
            <i v-if="fixedPoolOld">＋已进批次 {{ fixedPoolOld }}</i>
          </div>
          <div
            class="wjp-cov-foot"
            :class="!fixedNeed ? 'warn' : fixedGap ? 'bad' : 'ok'"
          >
            <template v-if="!fixedNeed">该管线没有固定口需求。</template>
            <template v-else-if="!fixedGap">
              固定口已满足：需求 {{ fixedNeed }} 口，已落实
              <b>{{ fixedGot }}</b> 口。
            </template>
            <template v-else>
              固定口不足：需求 {{ fixedNeed }} 口，已落实 <b>{{ fixedGot }}</b> 口，<b
                >还差 {{ fixedGap }} 口</b
              >。
            </template>
          </div>
        </aside>
      </div>

      <template #footer>
        <div class="wjp-footer">
          <div class="wjp-footer-count">已选 {{ checkedCount }} 口</div>
          <div class="flex gap-2">
            <ElButton @click="dialogVisible = false">取消</ElButton>
            <ElButton
              type="primary"
              :disabled="!ready"
              @click="handleConfirm"
            >
              确定
            </ElButton>
          </div>
        </div>
      </template>
    </ZqDialog>
  </div>
</template>

<style scoped>
.weld-joint-picker {
  width: 100%;
}

/* ===== 触发框 ===== */
.wjp-trigger {
  display: flex;
  align-items: center;
  gap: 8px;
  min-height: 32px;
  padding: 0 10px;
  font-size: 14px;
  line-height: 32px;
  cursor: pointer;
  background: var(--el-fill-color-blank);
  border: 1px solid var(--el-border-color);
  border-radius: 4px;
  transition: border-color 0.12s;
}
.wjp-trigger:hover {
  border-color: var(--el-color-primary);
}
.wjp-trigger.is-empty .wjp-trigger-main {
  color: var(--el-text-color-placeholder);
}
.wjp-trigger.is-disabled {
  cursor: not-allowed;
  background: var(--el-disabled-bg-color);
}
.wjp-trigger-main {
  flex: 1;
  overflow: hidden;
  font-weight: 600;
  color: var(--el-text-color-primary);
  text-overflow: ellipsis;
  white-space: nowrap;
}
.wjp-trigger-count {
  flex: none;
  padding: 0 6px;
  font-size: 12px;
  line-height: 18px;
  color: var(--el-color-primary);
  background: var(--el-color-primary-light-9);
  border-radius: 9px;
}
.wjp-trigger-clear {
  flex: none;
  padding: 0 2px;
  font-size: 16px;
  color: var(--el-text-color-placeholder);
}
.wjp-trigger-clear:hover {
  color: var(--el-color-danger);
}

/* ===== 弹窗主体：左＝口池，右＝覆盖板 ===== */
.wjp-body {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 300px;
  grid-template-rows: auto auto minmax(0, 1fr);
  gap: 0 12px;
  height: 100%;
  padding: 12px 16px;
  background: var(--el-bg-color-page);
}
.wjp-filter,
.wjp-tabs {
  grid-column: 1 / -1;
}
.wjp-grid-wrap {
  grid-column: 1;
  grid-row: 3;
}

/* ===== 覆盖板（只读核算） ===== */
.wjp-cov {
  display: flex;
  flex-direction: column;
  grid-row: 3;
  grid-column: 2;
  gap: 6px;
  min-height: 0;
  padding: 10px 12px;
  overflow-y: auto;
  background: var(--el-bg-color);
  border: 1px solid var(--el-border-color-lighter);
  border-radius: 8px;
}
.wjp-cov-h {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  font-size: 13px;
  font-weight: 600;
  color: var(--el-text-color-primary);
}
.wjp-cov-h b {
  font-size: 12px;
  font-weight: 500;
  color: var(--el-text-color-secondary);
}
.wjp-cov-tip {
  font-size: 11px;
  color: var(--el-text-color-secondary);
}
.wjp-cov-nocfg {
  color: var(--el-color-warning);
}
.wjp-cov-list {
  display: flex;
  flex-direction: column;
  gap: 2px;
  max-height: 220px;
  overflow-y: auto;
}
.wjp-cov-empty {
  padding: 20px 0;
  font-size: 12px;
  color: var(--el-text-color-secondary);
  text-align: center;
}
.wjp-cov-row {
  display: grid;
  grid-template-columns: 58px minmax(0, 1fr) 46px 56px;
  gap: 4px;
  align-items: center;
  padding: 3px 4px;
  font-size: 12px;
  border-radius: 4px;
}
.wjp-cov-row:nth-child(odd) {
  background: var(--el-fill-color-lighter);
}
.wjp-cov-row .no {
  font-weight: 600;
  color: var(--el-text-color-primary);
}
.wjp-cov-row .nm {
  overflow: hidden;
  color: var(--el-text-color-regular);
  text-overflow: ellipsis;
  white-space: nowrap;
}
.wjp-cov-row .ct {
  color: var(--el-text-color-secondary);
  text-align: right;
}
.wjp-cov-row .st {
  font-size: 11px;
  text-align: center;
  border-radius: 9px;
}
.wjp-cov-row .st.ok {
  color: var(--el-color-success);
  background: var(--el-color-success-light-9);
}
.wjp-cov-row .st.warn {
  color: var(--el-color-warning);
  background: var(--el-color-warning-light-9);
}
.wjp-cov-row .st.bad {
  color: var(--el-color-danger);
  background: var(--el-color-danger-light-9);
}
.wjp-cov-kv {
  display: grid;
  grid-template-columns: 1fr auto;
  gap: 2px 8px;
  font-size: 12px;
  color: var(--el-text-color-regular);
}
.wjp-cov-kv > b {
  font-weight: 600;
  color: var(--el-text-color-primary);
  text-align: right;
}
.wjp-cov-kv > i {
  grid-column: 2;
  font-size: 11px;
  font-style: normal;
  color: var(--el-text-color-secondary);
  text-align: right;
}
.wjp-cov-foot {
  padding: 6px 8px;
  font-size: 12px;
  line-height: 1.6;
  border-radius: 6px;
}
.wjp-cov-foot.ok {
  color: var(--el-color-success);
  background: var(--el-color-success-light-9);
}
.wjp-cov-foot.warn {
  color: var(--el-color-warning);
  background: var(--el-color-warning-light-9);
}
.wjp-cov-foot.bad {
  color: var(--el-color-danger);
  background: var(--el-color-danger-light-9);
}

.wjp-filter {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  align-items: center;
  padding-bottom: 12px;
  border-bottom: 1px solid var(--el-border-color-lighter);
}
.wjp-filter-item {
  width: 200px;
}
.wjp-filter-fixed {
  margin-left: 4px;
}

/* ===== 页签 ===== */
.wjp-tabs {
  display: flex;
  gap: 8px;
  align-items: center;
  padding: 12px 0;
}
.wjp-tab {
  padding: 5px 14px;
  font-size: 13px;
  color: var(--el-text-color-regular);
  cursor: pointer;
  background: var(--el-fill-color-blank);
  border: 1px solid var(--el-border-color);
  border-radius: 16px;
}
.wjp-tab:hover {
  color: var(--el-color-primary);
  border-color: var(--el-color-primary-light-5);
}
.wjp-tab.active {
  color: #fff;
  background: var(--el-color-primary);
  border-color: var(--el-color-primary);
}
.wjp-tab-count {
  margin-left: 4px;
  font-size: 12px;
  opacity: 0.75;
}
.wjp-tabs-actions {
  display: flex;
  gap: 8px;
  margin-left: auto;
}

/* ===== 平铺卡片 ===== */
.wjp-grid-wrap {
  flex: 1;
  min-height: 0;
  overflow-y: auto;
}
.wjp-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(220px, 1fr));
  gap: 12px;
}
.wjp-card {
  position: relative;
  padding: 12px;
  cursor: pointer;
  background: var(--el-bg-color);
  border: 1px solid var(--el-border-color);
  border-radius: 10px;
  transition: 0.12s;
  user-select: none;
}
.wjp-card:hover {
  border-color: var(--el-color-primary);
  box-shadow: 0 2px 8px rgb(24 95 165 / 12%);
}
.wjp-card.selected {
  background: var(--el-color-primary-light-9);
  border-color: var(--el-color-primary);
}
.wjp-card.selected::after {
  position: absolute;
  top: 8px;
  right: 10px;
  width: 20px;
  height: 20px;
  font-size: 12px;
  line-height: 20px;
  color: #fff;
  text-align: center;
  content: '✓';
  background: var(--el-color-primary);
  border-radius: 50%;
}
.wjp-card.disabled {
  cursor: not-allowed;
  background: var(--el-fill-color-light);
  border-style: dashed;
}
.wjp-card.disabled:hover {
  border-color: var(--el-border-color);
  box-shadow: none;
}
.wjp-card.disabled .wjp-card-no {
  color: var(--el-text-color-secondary);
}

.wjp-card-head {
  display: flex;
  gap: 6px;
  align-items: baseline;
  padding-bottom: 6px;
  margin-bottom: 8px;
  border-bottom: 1px solid var(--el-border-color-lighter);
}
.wjp-card-no {
  font-size: 20px;
  font-weight: 800;
  line-height: 1.15;
  color: var(--el-color-primary);
  letter-spacing: 0.5px;
}
.wjp-card-kind {
  font-size: 11px;
  color: var(--el-text-color-secondary);
}

.wjp-card-meta {
  display: grid;
  grid-template-columns: 36px 1fr;
  gap: 2px 6px;
  font-size: 12px;
  line-height: 1.7;
}
.wjp-card-meta > span {
  color: var(--el-text-color-secondary);
}
.wjp-card-meta > b {
  overflow: hidden;
  font-weight: 500;
  color: var(--el-text-color-regular);
  text-overflow: ellipsis;
  white-space: nowrap;
}

.wjp-card-badges {
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
  margin-top: 8px;
}
.wjp-badge {
  padding: 1px 8px;
  font-size: 11px;
  border-radius: 10px;
}
.wjp-badge.fixed {
  color: #a8580c;
  background: #fdf0e0;
}
.wjp-badge.info {
  color: var(--el-color-primary);
  background: var(--el-color-primary-light-9);
}
.wjp-badge.muted {
  color: var(--el-text-color-secondary);
  background: var(--el-fill-color-light);
}
.wjp-card-lock {
  display: block;
  margin-top: 6px;
  font-size: 11px;
  color: var(--el-color-danger);
}

.wjp-empty {
  padding: 60px 0;
  font-size: 13px;
  color: var(--el-text-color-secondary);
  text-align: center;
}
.wjp-not-ready {
  color: var(--el-color-warning);
}

/* ===== 底部 ===== */
.wjp-footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
  width: 100%;
}
.wjp-footer-count {
  font-size: 13px;
  color: var(--el-text-color-secondary);
}
</style>

<style>
.wjp-dialog .el-dialog__body {
  height: calc(100% - 110px);
  padding: 0;
  overflow: hidden;
}
</style>
