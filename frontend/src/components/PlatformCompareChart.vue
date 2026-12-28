<!--
组件：跨平台对比图

用 ECharts 分组柱状图对比同一首歌在 QQ音乐 / 网易云 / 酷狗的排名（纵轴反转，名次小在上）。
被 App.vue 使用；数据来自 GET /api/compare?min_platforms=2，挂载时与 refreshKey 变化时自行请求。

作者：      @Wujee001
创建日期：  2026-12-28
版本：      1.0.0

许可证：内部使用，未经许可不得传播。
-->

<template>
  <div class="platform-compare-chart">
    <div v-if="loading" class="empty-tip">加载中…</div>
    <div v-else-if="error" class="empty-tip error-tip">{{ error }}</div>
    <div v-else-if="!songs.length" class="empty-tip">暂无可对比的跨平台歌曲</div>
    <div v-show="!loading && !error && songs.length" ref="chartEl" class="chart-el"></div>
  </div>
</template>

<script setup>
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
import * as echarts from 'echarts'
import { getCompare } from '../api/client'

const props = defineProps({
  refreshKey: { type: Number, default: 0 },
})

const chartEl = ref(null)
const songs = ref([])
const loading = ref(false)
const error = ref('')
let chart = null
let resizeObserver = null

const PLATFORM_SERIES = [
  { platform: 'qq', label: 'QQ音乐', color: '#a5b4fc' },
  { platform: 'netease', label: '网易云', color: '#fca5a5' },
  { platform: 'kugou', label: '酷狗', color: '#bae6fd' },
]

function shortName(text, max = 8) {
  const s = String(text || '')
  return s.length > max ? s.slice(0, max) + '…' : s
}

async function loadCompare() {
  loading.value = true
  error.value = ''
  try {
    const data = await getCompare({ min_platforms: 2 })
    songs.value = (data.songs || []).slice(0, 10)
  } catch (e) {
    error.value = e?.response?.data?.error || e.message || '加载对比数据失败'
    songs.value = []
  } finally {
    loading.value = false
  }
}

function renderChart() {
  if (!chartEl.value || !songs.value.length) return
  if (!chart) {
    chart = echarts.init(chartEl.value)
  }
  const rows = songs.value
  const names = rows.map((r) => shortName(r.title))
  const series = PLATFORM_SERIES.map((p) => ({
    name: p.label,
    type: 'bar',
    barMaxWidth: 16,
    itemStyle: { color: p.color, borderRadius: [4, 4, 0, 0] },
    data: rows.map((r) => {
      const v = r.platforms?.[p.platform]
      return v === undefined ? null : v
    }),
  }))

  chart.setOption(
    {
      tooltip: { trigger: 'axis', axisPointer: { type: 'shadow' } },
      legend: { top: 4, textStyle: { color: '#c7d2fe' } },
      grid: { left: 50, right: 16, top: 40, bottom: 64 },
      xAxis: {
        type: 'category',
        data: names,
        axisLabel: { color: '#c7d2fe', rotate: 35, fontSize: 12, interval: 0 },
        axisLine: { lineStyle: { color: 'rgba(199,210,254,.4)' } },
      },
      yAxis: {
        type: 'value',
        inverse: true,
        name: '名次',
        nameTextStyle: { color: '#c7d2fe' },
        axisLabel: { color: '#c7d2fe' },
        splitLine: { lineStyle: { color: 'rgba(199,210,254,.12)' } },
      },
      series,
    },
    true
  )
}

onMounted(async () => {
  if (chartEl.value) {
    resizeObserver = new ResizeObserver(() => chart && chart.resize())
    resizeObserver.observe(chartEl.value)
  }
  await loadCompare()
  renderChart()
})

watch(
  () => props.refreshKey,
  async () => {
    await loadCompare()
    renderChart()
  }
)

onBeforeUnmount(() => {
  if (resizeObserver) resizeObserver.disconnect()
  if (chart) {
    chart.dispose()
    chart = null
  }
})
</script>

<style scoped>
.chart-el {
  width: 100%;
  height: 340px;
}

.empty-tip {
  height: 340px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: var(--text-muted);
}

.error-tip {
  color: #fecaca;
}
</style>