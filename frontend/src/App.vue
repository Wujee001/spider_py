<!--
根组件

页面骨架：星空钢琴背景 + 顶部更新栏 + 榜单勾选 + 数据表格 + AI 榜单问答 + 图表区。
被 src/main.js 挂载；负责全局状态与数据请求调度，展示下放到各子组件。

作者：      @Wujee001
创建日期：  2026-12-28
版本：      1.0.0

许可证：内部使用，未经许可不得传播。
-->

<template>
  <div class="app-root">
    <header class="topbar">
      <h1 class="app-title">音乐排行榜 · 三平台对比</h1>
      <UpdateBar
        :last-updated="lastUpdated"
        :loading="crawling"
        :selected-count="selectedKeys.length"
        :notice="crawlNotice"
        @update="handleUpdate"
      />
    </header>

    <div v-if="globalError" class="global-error">{{ globalError }}</div>

    <div class="layout">
      <aside class="sidebar">
        <ChartSelector v-model="selectedKeys" :charts="charts" />
      </aside>

      <main class="main">
        <section class="card toolbar">
          <label for="chart-filter">筛选榜单：</label>
          <input
            id="chart-filter"
            v-model="chartQuery"
            type="search"
            class="chart-filter-input"
            placeholder="输入关键词，如 热歌 / 新歌 / 飙升"
          />
          <label for="chart-picker">查看榜单：</label>
          <select id="chart-picker" v-model="activeKey" :disabled="!filteredSelectedChartInfos.length">
            <option v-if="!filteredSelectedChartInfos.length" value="">
              {{ selectedChartInfos.length ? '无匹配的已勾选榜单' : '请先在左侧勾选榜单' }}
            </option>
            <option v-for="c in filteredSelectedChartInfos" :key="c.key" :value="c.key">
              {{ platformLabel(c.platform) }} · {{ c.chart_name }}
            </option>
          </select>
          <span v-if="rankings.fetched_at" class="muted">该榜最新更新：{{ rankings.fetched_at }}</span>
        </section>

        <section class="card">
          <RankingsTable
            :records="rankings.records"
            :summary="rankings.summary"
            :loading="rankingsLoading"
            :error="rankingsError"
            :selected-title="selectedSong"
            :selected-artist="selectedArtist"
            @select-song="handleSelectSong"
          />
        </section>

        <section class="card">
          <ChatPanel
            :platform="activeChart?.platform || ''"
            :chart-key="activeChart?.chart_key || ''"
          />
        </section>

        <div class="grid-2">
          <section class="card">
            <h2 class="card-title">Top10 柱状图</h2>
            <RankBarChart :records="rankings.records" />
          </section>
          <section class="card">
            <h2 class="card-title">
              近 {{ trendDays }} 天名次趋势{{ selectedSong ? ' · ' + selectedSong + (selectedArtist ? ' - ' + selectedArtist : '') : '' }}
            </h2>
            <TrendLineChart
              v-model:days="trendDays"
              :points="trendPoints"
              :loading="trendLoading"
              :note="trendNote"
              :has-selection="Boolean(selectedSong)"
            />
          </section>
        </div>

        <section class="card">
          <h2 class="card-title">跨平台同曲对比（Top10）</h2>
          <PlatformCompareChart :refresh-key="compareRefresh" />
        </section>
      </main>
    </div>
  </div>
</template>

<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import * as api from './api/client'
import { HOT_CHART_KEYS } from './hotCharts'
import UpdateBar from './components/UpdateBar.vue'
import ChartSelector from './components/ChartSelector.vue'
import RankingsTable from './components/RankingsTable.vue'
import ChatPanel from './components/ChatPanel.vue'
import RankBarChart from './components/RankBarChart.vue'
import TrendLineChart from './components/TrendLineChart.vue'
import PlatformCompareChart from './components/PlatformCompareChart.vue'

const charts = ref([])
const selectedKeys = ref([])
const activeKey = ref('')
const chartQuery = ref('')
const lastUpdated = ref(null)
const rankings = ref({ records: [], summary: null, fetched_at: null })
const rankingsLoading = ref(false)
const rankingsError = ref('')
const crawling = ref(false)
const crawlNotice = ref('')
const globalError = ref('')
const selectedSong = ref('')
const selectedArtist = ref('')
const trendDays = ref(7)
const trendPoints = ref([])
const trendLoading = ref(false)
const trendNote = ref('')
const compareRefresh = ref(0)

const selectedChartInfos = computed(() =>
  charts.value.filter((c) => selectedKeys.value.includes(c.key))
)
const filteredSelectedChartInfos = computed(() => {
  const keyword = chartQuery.value.trim().toLowerCase()
  if (!keyword) return selectedChartInfos.value
  return selectedChartInfos.value.filter((c) => {
    const label = platformLabel(c.platform)
    return (
      String(c.chart_name || '').toLowerCase().includes(keyword) ||
      String(c.key || '').toLowerCase().includes(keyword) ||
      label.toLowerCase().includes(keyword)
    )
  })
})
const activeChart = computed(
  () => selectedChartInfos.value.find((c) => c.key === activeKey.value) || null
)

function platformLabel(platform) {
  return { qq: 'QQ音乐', netease: '网易云', kugou: '酷狗' }[platform] || platform
}

async function loadCharts() {
  const data = await api.listCharts()
  charts.value = data.charts || []
  const valid = new Set(charts.value.map((c) => c.key))
  selectedKeys.value = HOT_CHART_KEYS.filter((k) => valid.has(k))
  if (selectedKeys.value.length) activeKey.value = selectedKeys.value[0]
}

async function loadStatus() {
  const data = await api.getStatus()
  lastUpdated.value = data.last_updated
  return data
}

async function loadRankings() {
  if (!activeChart.value) {
    rankings.value = { records: [], summary: null, fetched_at: null }
    return
  }
  rankingsLoading.value = true
  rankingsError.value = ''
  try {
    const data = await api.getRankings({
      platform: activeChart.value.platform,
      chart_key: activeChart.value.chart_key,
    })
    rankings.value = {
      records: data.records || [],
      summary: data.summary || null,
      fetched_at: data.fetched_at || null,
    }
  } catch (e) {
    rankingsError.value = e?.response?.data?.error || e.message || '加载失败'
  } finally {
    rankingsLoading.value = false
  }
}

// 用户点更新只从后端拉最新数据，不再同步触发抓取（后台每 15 秒静默更新）
async function handleUpdate() {
  if (!selectedKeys.value.length || crawling.value) return
  crawling.value = true
  crawlNotice.value = ''
  try {
    const status = await loadStatus()
    await loadRankings()
    compareRefresh.value += 1
    if (status?.scheduler?.busy) {
      crawlNotice.value = lastUpdated.value
        ? `后台正在抓取新数据，当前显示 ${lastUpdated.value} 的数据，请稍后再点刷新`
        : '后台正在抓取，请稍后再点一次'
    } else {
      crawlNotice.value = lastUpdated.value
        ? `已拉取后台最新数据（${lastUpdated.value}）`
        : '后台正在抓取，请稍后再点一次'
    }
  } catch (e) {
    crawlNotice.value = e?.response?.data?.error || e.message || '刷新失败'
  } finally {
    crawling.value = false
  }
}

async function loadTrend() {
  if (!activeChart.value || !selectedSong.value) return
  trendLoading.value = true
  trendNote.value = ''
  try {
    const data = await api.getTrend({
      platform: activeChart.value.platform,
      chart_key: activeChart.value.chart_key,
      title: selectedSong.value,
      artist: selectedArtist.value,
      days: trendDays.value,
    })
    trendPoints.value = data.points || []
    trendNote.value = data.note || ''
  } catch (e) {
    trendPoints.value = []
    trendNote.value = e?.response?.data?.error || e.message || '趋势数据加载失败'
  } finally {
    trendLoading.value = false
  }
}

async function handleSelectSong(record) {
  if (!activeChart.value) return
  selectedSong.value = record.title
  selectedArtist.value = record.artist || ''
  await loadTrend()
}

watch(trendDays, () => {
  if (selectedSong.value) loadTrend()
})

watch(activeKey, () => {
  selectedSong.value = ''
  selectedArtist.value = ''
  trendPoints.value = []
  trendNote.value = ''
  trendLoading.value = false
  loadRankings()
})

// 勾选变化时同步给后台调度器，后台按新勾选立即抓取
watch(
  selectedKeys,
  (keys) => {
    api.setSelection([...keys]).catch(() => {})
  },
  { deep: true }
)

onMounted(async () => {
  try {
    await loadCharts()
    await loadStatus()
  } catch (e) {
    globalError.value = '初始化失败：' + (e?.response?.data?.error || e.message || e)
  }
})
</script>

<style>
/* 全局变量与基础样式（非 scoped）：淡蓝紫色系，标题华文行楷 / 正文楷体 */
:root {
  --primary-a: #c7d2fe;
  --primary-b: #a5b4fc;
  --accent-blue: #bae6fd;
  --accent-purple: #ddd6fe;
  --card-bg: rgba(18, 20, 45, 0.55);
  --card-border: rgba(199, 210, 254, 0.35);
  --text-main: #eef2ff;
  --text-muted: #c7d2fe;
  --font-title: "华文行楷", "STXingkai", "楷体", cursive;
  --font-body: "楷体", "KaiTi", "STKaiti", serif;
}

* {
  box-sizing: border-box;
}

html, body, #app {
  margin: 0;
  padding: 0;
  min-height: 100%;
}

body {
  font-family: var(--font-body);
  color: var(--text-main);
  background: #0b0e24;
  font-size: 16px;
}

button, input, select {
  font-family: var(--font-body);
}

/* 根容器：星空钢琴背景 + 深色半透明遮罩 */
.app-root {
  min-height: 100vh;
  padding: 18px 22px 40px;
  background:
    linear-gradient(rgba(11, 14, 36, 0.55), rgba(11, 14, 36, 0.7)),
    url('./assets/bg.png') center / cover fixed no-repeat;
}

/* 顶栏 */
.topbar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 14px;
}

.app-title {
  margin: 0;
  font-family: var(--font-title);
  font-weight: normal;
  font-size: 40px;
  letter-spacing: 3px;
  background: linear-gradient(90deg, var(--primary-a), var(--accent-blue));
  -webkit-background-clip: text;
  background-clip: text;
  color: transparent;
  text-shadow: 0 0 18px rgba(165, 180, 252, 0.25);
}

.global-error {
  margin-bottom: 12px;
  padding: 8px 14px;
  border-radius: 10px;
  background: rgba(127, 29, 29, 0.55);
  border: 1px solid rgba(252, 165, 165, 0.5);
}

/* 布局：左勾选栏 + 右主区 */
.layout {
  display: grid;
  grid-template-columns: 280px minmax(0, 1fr);
  gap: 16px;
  align-items: start;
}

@media (max-width: 960px) {
  .layout {
    grid-template-columns: 1fr;
  }
}

.sidebar {
  position: sticky;
  top: 14px;
}

.main {
  display: flex;
  flex-direction: column;
  gap: 16px;
  min-width: 0;
}

.grid-2 {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(360px, 1fr));
  gap: 16px;
}

/* 通用卡片 */
.card {
  background: var(--card-bg);
  border: 1px solid var(--card-border);
  border-radius: 14px;
  padding: 14px 16px;
  backdrop-filter: blur(8px);
  box-shadow: 0 8px 26px rgba(0, 0, 0, 0.28);
  min-width: 0;
}

.card-title {
  margin: 0 0 10px;
  font-family: var(--font-title);
  font-weight: normal;
  font-size: 24px;
  letter-spacing: 1px;
  color: var(--primary-a);
}

.toolbar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 10px;
}

.toolbar select,
.chart-filter-input {
  background: rgba(30, 27, 75, 0.75);
  color: var(--text-main);
  border: 1px solid var(--card-border);
  border-radius: 8px;
  padding: 6px 10px;
  font-size: 15px;
}

.toolbar select {
  max-width: 260px;
}

.chart-filter-input {
  width: 220px;
  max-width: 46vw;
  border-radius: 999px;
  outline: none;
}

.chart-filter-input:focus {
  border-color: var(--primary-b);
  box-shadow: 0 0 10px rgba(165, 180, 252, 0.35);
}

.chart-filter-input::placeholder {
  color: rgba(199, 210, 254, 0.65);
}

.muted {
  color: var(--text-muted);
  font-size: 15px;
}

/* 通用按钮 */
.btn {
  cursor: pointer;
  border: 1px solid var(--primary-b);
  background: linear-gradient(135deg, rgba(199, 210, 254, 0.28), rgba(165, 180, 252, 0.45));
  color: #fff;
  border-radius: 999px;
  padding: 7px 16px;
  font-size: 16px;
  transition: all 0.18s ease;
}

.btn:hover:not(:disabled) {
  box-shadow: 0 0 14px rgba(165, 180, 252, 0.6);
  transform: translateY(-1px);
}

.btn:disabled {
  opacity: 0.45;
  cursor: not-allowed;
}

.btn-small {
  padding: 3px 10px;
  font-size: 14px;
}
</style>