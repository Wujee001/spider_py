<!--
组件：历史趋势折线图

用 ECharts 绘制某首歌的历史名次变化折线（纵轴反转，名次小在上）。
被 App.vue 使用；数据来自 GET /api/trend，父组件在点击表格行后传入 points。

作者：      @Wujee001
创建日期：  2026-12-28
版本：      1.0.0

许可证：内部使用，未经许可不得传播。
-->

<template>
  <div class="trend-line-chart">
    <div v-if="loading" class="empty-tip">加载中…</div>
    <div v-else-if="!points || !points.length" class="empty-tip">
      点击表格中的歌曲查看历史趋势
    </div>
    <div v-show="!loading && points && points.length" ref="chartEl" class="chart-el"></div>
  </div>
</template>

<script setup>
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
import * as echarts from 'echarts'

const props = defineProps({
  songTitle: { type: String, default: '' },
  points: { type: Array, default: () => [] },
  loading: { type: Boolean, default: false },
})

const chartEl = ref(null)
let chart = null
let resizeObserver = null

function renderChart() {
  if (!chartEl.value) return
  const rows = props.points || []
  if (!rows.length) {
    if (chart) chart.clear()
    return
  }
  if (!chart) {
    chart = echarts.init(chartEl.value)
  }
  chart.setOption(
    {
      tooltip: {
        trigger: 'axis',
        formatter: (items) => {
          const idx = items[0].dataIndex
          const r = rows[idx]
          return `${r.fetched_at}<br/>名次：${r.rank}`
        },
      },
      grid: { left: 50, right: 20, top: 28, bottom: 56 },
      xAxis: {
        type: 'category',
        data: rows.map((r) => r.fetched_at),
        axisLabel: { color: '#c7d2fe', rotate: 25, fontSize: 12 },
        axisLine: { lineStyle: { color: 'rgba(199,210,254,.4)' } },
      },
      yAxis: {
        type: 'value',
        inverse: true,
        minInterval: 1,
        name: '名次',
        nameTextStyle: { color: '#c7d2fe' },
        axisLabel: { color: '#c7d2fe' },
        splitLine: { lineStyle: { color: 'rgba(199,210,254,.12)' } },
      },
      series: [
        {
          type: 'line',
          data: rows.map((r) => r.rank),
          smooth: true,
          symbol: 'circle',
          symbolSize: 9,
          lineStyle: { color: '#a5b4fc', width: 2.5 },
          itemStyle: { color: '#bae6fd', borderColor: '#a5b4fc', borderWidth: 2 },
          areaStyle: {
            color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
              { offset: 0, color: 'rgba(165,180,252,.35)' },
              { offset: 1, color: 'rgba(165,180,252,0)' },
            ]),
          },
          label: { show: true, color: '#eef2ff', fontSize: 12 },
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

watch(() => [props.points, props.loading], renderChart, { deep: true })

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