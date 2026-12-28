<!--
组件：榜单勾选面板

按平台分组渲染可抓榜单复选框，把选中的 key 数组（platform:chart_key）传给父组件。
被 App.vue 使用；榜单列表来自 GET /api/charts。

作者：      @Wujee001
创建日期：  2026-12-28
版本：      1.0.0

许可证：内部使用，未经许可不得传播。
-->

<template>
  <div class="chart-selector card">
    <div class="selector-head">
      <h2 class="selector-title">选择榜单</h2>
      <span class="count">已选 {{ modelValue.length }} / {{ charts.length }}</span>
    </div>

    <div class="selector-search">
      <input
        v-model="query"
        type="search"
        class="search-input"
        placeholder="输入关键词筛选榜单…"
        aria-label="筛选榜单关键词"
      />
      <span v-if="query.trim()" class="filter-hint">匹配 {{ filteredCount }} 个</span>
    </div>

    <div class="quick-actions">
      <button class="btn btn-small" @click="selectAll">全选</button>
      <button class="btn btn-small" @click="clearAll">清空</button>
      <button class="btn btn-small" @click="selectHot">选热门 9 榜</button>
    </div>

    <div class="scroll-area">
      <div v-if="!groups.length" class="empty-tip">没有匹配「{{ query.trim() }}」的榜单</div>
      <div v-for="group in groups" :key="group.platform" class="platform-group">
        <div class="group-head">
          <span class="platform-name">{{ group.label }}</span>
          <span class="group-actions">
            <button class="link-btn" @click="selectGroup(group.platform)">全选</button>
            <button class="link-btn" @click="clearGroup(group.platform)">清空</button>
          </span>
        </div>
        <label
          v-for="chart in group.charts"
          :key="chart.key"
          class="chart-item"
          :class="{ checked: selectedSet.has(chart.key) }"
        >
          <input
            type="checkbox"
            :checked="selectedSet.has(chart.key)"
            @change="toggle(chart.key)"
          />
          <span>{{ chart.chart_name }}</span>
        </label>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed, ref } from 'vue'
import { HOT_CHART_KEYS } from '../hotCharts'

const props = defineProps({
  charts: { type: Array, default: () => [] },
  modelValue: { type: Array, default: () => [] },
})

const emit = defineEmits(['update:modelValue'])

const PLATFORMS = [
  { platform: 'qq', label: 'QQ音乐' },
  { platform: 'netease', label: '网易云' },
  { platform: 'kugou', label: '酷狗' },
]

const selectedSet = computed(() => new Set(props.modelValue))
const query = ref('')

const groups = computed(() => {
  const keyword = query.value.trim().toLowerCase()
  return PLATFORMS.map((p) => ({
    platform: p.platform,
    label: p.label,
    charts: props.charts.filter((c) => {
      if (c.platform !== p.platform) return false
      if (!keyword) return true
      return (
        String(c.chart_name || '').toLowerCase().includes(keyword) ||
        String(c.key || '').toLowerCase().includes(keyword) ||
        p.label.toLowerCase().includes(keyword) ||
        p.platform.toLowerCase().includes(keyword)
      )
    }),
  })).filter((g) => g.charts.length)
})

const filteredCount = computed(() =>
  groups.value.reduce((sum, g) => sum + g.charts.length, 0)
)

function setSelected(keys) {
  const valid = new Set(props.charts.map((c) => c.key))
  const seen = new Set()
  const result = []
  for (const k of keys) {
    if (valid.has(k) && !seen.has(k)) {
      seen.add(k)
      result.push(k)
    }
  }
  emit('update:modelValue', result)
}

function toggle(key) {
  const next = new Set(props.modelValue)
  if (next.has(key)) next.delete(key)
  else next.add(key)
  // 保持 charts 原顺序
  setSelected(props.charts.map((c) => c.key).filter((k) => next.has(k)))
}

function selectAll() {
  setSelected(props.charts.map((c) => c.key))
}

function clearAll() {
  emit('update:modelValue', [])
}

function selectHot() {
  setSelected(HOT_CHART_KEYS)
}

function selectGroup(platform) {
  const keys = new Set(props.modelValue)
  // 有筛选词时只操作当前筛选可见的榜单
  const visible = groups.value.find((g) => g.platform === platform)?.charts || []
  visible.forEach((c) => keys.add(c.key))
  setSelected(props.charts.map((c) => c.key).filter((k) => keys.has(k)))
}

function clearGroup(platform) {
  const visible = groups.value.find((g) => g.platform === platform)?.charts || []
  const drop = new Set(visible.map((c) => c.key))
  setSelected(props.modelValue.filter((k) => !drop.has(k)))
}
</script>

<style scoped>
.chart-selector {
  display: flex;
  flex-direction: column;
  max-height: calc(100vh - 40px);
}

.selector-head {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  margin-bottom: 8px;
}

.selector-title {
  margin: 0;
  font-family: var(--font-title);
  font-weight: normal;
  font-size: 26px;
  color: var(--primary-a);
}

.count {
  font-size: 14px;
  color: var(--text-muted);
}

.selector-search {
  position: relative;
  margin-bottom: 8px;
}

.search-input {
  width: 100%;
  background: rgba(30, 27, 75, 0.75);
  color: var(--text-main);
  border: 1px solid var(--card-border);
  border-radius: 999px;
  padding: 6px 12px;
  font-size: 14px;
  outline: none;
}

.search-input:focus {
  border-color: var(--primary-b);
  box-shadow: 0 0 10px rgba(165, 180, 252, 0.35);
}

.search-input::placeholder {
  color: rgba(199, 210, 254, 0.65);
}

.filter-hint {
  display: block;
  margin-top: 4px;
  font-size: 12px;
  color: var(--text-muted);
}

.empty-tip {
  padding: 12px 4px;
  font-size: 14px;
  color: var(--text-muted);
}

.quick-actions {
  display: flex;
  gap: 6px;
  flex-wrap: wrap;
  margin-bottom: 10px;
}

.scroll-area {
  overflow-y: auto;
  padding-right: 4px;
  flex: 1;
}

.platform-group {
  margin-bottom: 10px;
  padding-bottom: 8px;
  border-bottom: 1px dashed rgba(199, 210, 254, 0.22);
}

.group-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 4px;
}

.platform-name {
  color: var(--accent-blue);
  font-size: 17px;
  font-weight: bold;
}

.group-actions {
  display: flex;
  gap: 8px;
}

.link-btn {
  background: none;
  border: none;
  color: var(--primary-a);
  cursor: pointer;
  font-size: 13px;
  padding: 0;
  text-decoration: underline;
}

.chart-item {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 2px 4px;
  border-radius: 6px;
  cursor: pointer;
  font-size: 15px;
  color: var(--text-main);
}

.chart-item:hover {
  background: rgba(165, 180, 252, 0.15);
}

.chart-item input {
  accent-color: #a5b4fc;
}

.chart-item.checked {
  color: var(--accent-blue);
}
</style>