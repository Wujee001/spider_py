<!--
组件：Top10 柱状图

用 ECharts 绘制当前榜单 Top10 歌曲的柱状图：
有分数（summary.with_score > 0）时纵轴为 score；否则纵轴为 rank 且反转（第 1 名在最上）。
被 App.vue 使用；数据来自父组件传入的榜单数据。

作者：      @Wujee001
创建日期：  2026-12-28
版本：      1.0.0

许可证：内部使用，未经许可不得传播。
-->

<template>
  <div class="rank-bar-chart">
    <div v-if="!top10.length" class="empty-tip">暂无数据</div>
    <div v-show="top10.length" ref="chartEl" class="chart-el"></div>
  </div>
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import * as echarts from 'echarts'

const props = defineProps({
  records: { type: Array, default: () => [] },
  summary: { type: Object, default: null },
})

const chartEl = ref(null)
let chart = null
let resizeObserver = null

const top10 = computed(() =>
  [...(props.records || [])].sort((a, b) => a.rank - b.rank).slice(0, 10)
)

function shortName(text, max = 8) {
  const s = String(text || '')
  return s.length > max ? s.slice(0, max) + '…' : s
}

function renderChart() {
  if (!chartEl.value) return
  const rows = top10.value
  // 容器隐藏时（display:none）不 init，避免拿到 0 宽高
  if (!rows.length) {
    if (chart) chart.clear()
    return
  }
  if (!chart) {
    chart = echarts.init(chartEl.value)
  }
  const useScore = rows.some((r) => r.score !== null && r.score !== undefined)
  const values = rows.map((r) => (useScore ? Number(r.score) : r.rank))
  const names = rows.map((r) => shortName(r.title))

  chart.setOption(
    {
      tooltip: {
        trigger: 'axis',
        axisPointer: { type: 'shadow' },
        formatter: (items) => {
          const idx = items[0].dataIndex
          const r = rows[idx]
          return `${r.rank} · ${r.title}<br/>${r.artist}<br/>${useScore ? '分数：' + r.score : '排名：' + r.rank}`
        },
      },
      grid: { left: 46, right: 16, top: 24, bottom: 64 },
      xAxis: {
        type: 'category',
        data: names,
        axisLabel: { color: '#c7d2fe', rotate: 35, fontSize: 12, interval: 0 },
        axisLine: { lineStyle: { color: 'rgba(199,210,254,.4)' } },
      },
      yAxis: {
        type: 'value',
        inverse: !useScore,
        axisLabel: { color: '#c7d2fe' },
        splitLine: { lineStyle: { color: 'rgba(199,210,254,.12)' } },
        name: useScore ? '分数' : '名次',
        nameTextStyle: { color: '#c7d2fe' },
      },
      series: [
        {
          type: 'bar',
          data: values,
          barMaxWidth: 30,
          itemStyle: {
            borderRadius: [6, 6, 0, 0],
            color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
              { offset: 0, color: '#c7d2fe' },
              { offset: 1, color: '#7c86e8' },
            ]),
          },
        },
      ],
    },
    true
  )
}

onMounted(() => {
  renderChart()
  if (chartEl.value) {
    resizeObserver = new ResizeObserver(() => chart && chart.resize())
    resizeObserver.observe(chartEl.value)
  }
})

watch(() => [props.records, props.summary], renderChart, { deep: true })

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
  height: 320px;
}

.empty-tip {
  height: 320px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: var(--text-muted);
}
</style>