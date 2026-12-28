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

    <div class="quick-actions">
      <button class="btn btn-small" @click="selectAll">全选</button>
      <button class="btn btn-small" @click="clearAll">清空</button>
      <button class="btn btn-small" @click="selectHot">选热门 9 榜</button>
    </div>

    <div class="scroll-area">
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
import { computed } from 'vue'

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

// 「选热门 9 榜」的固定清单（与 App.vue 默认勾选一致）
const HOT_KEYS = [
  'qq:hot', 'qq:new', 'qq:rising',
  'netease:3778678', 'netease:3779629', 'netease:19723756',
  'kugou:8888', 'kugou:74534', 'kugou:6666',
]

const selectedSet = computed(() => new Set(props.modelValue))

const groups = computed(() =>
  PLATFORMS.map((p) => ({
    platform: p.platform,
    label: p.label,
    charts: props.charts.filter((c) => c.platform === p.platform),
  })).filter((g) => g.charts.length)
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
  setSelected(HOT_KEYS)
}

function selectGroup(platform) {
  const keys = new Set(props.modelValue)
  props.charts.filter((c) => c.platform === platform).forEach((c) => keys.add(c.key))
  setSelected(props.charts.map((c) => c.key).filter((k) => keys.has(k)))
}

function clearGroup(platform) {
  const drop = new Set(
    props.charts.filter((c) => c.platform === platform).map((c) => c.key)
  )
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