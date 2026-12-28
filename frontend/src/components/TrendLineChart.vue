<!--
组件：近 N 天名次趋势折线图

用 ECharts 绘制某首歌最近 N 天按日名次变化折线（纵轴反转，名次小在上）。
被 App.vue 使用；数据来自 GET /api/trend（platform / chart_key / title / artist / days），支持切换近 7/14/30 天；
QQ/酷狗历史点标记“历史榜单”，网易云仅本地快照并显示 note 提示；缺失日期留空断点。

作者：      @Wujee001
创建日期：  2026-12-28
版本：      1.0.0

许可证：内部使用，未经许可不得传播。
-->

<template>
  <div class="trend-line-chart">
    <div class="trend-toolbar">
      <label for="trend-days">时间范围：</label>
      <select id="trend-days" :value="days" @change="onDaysChange">
        <option :value="7">近 7 天</option>
        <option :value="14">近 14 天</option>
        <option :value="30">近 30 天</option>
      </select>
    </div>
    <div v-if="note" class="history-note">{{ note }}</div>
    <div v-if="loading" class="empty-tip">加载中…</div>
    <div v-else-if="!hasSelection" class="empty-tip">
      点击表格中的歌曲查看近 {{ days }} 天趋势
    </div>
    <div v-else-if="!points || !points.length" class="empty-tip">
      近 {{ days }} 天暂无该歌曲数据
    </div>
    <div v-show="!loading && points && points.length" ref="chartEl" class="chart-el"></div>
  </div>
</template>

<script setup>
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
import * as echarts from 'echarts'

const props = defineProps({
  points: { type: Array, default: () => [] },
  loading: { type: Boolean, default: false },
  days: { type: Number, default: 7 },
  note: { type: String, default: '' },
  hasSelection: { type: Boolean, default: false },
})

const emit = defineEmits(['update:days'])

const chartEl = ref(null)
let chart = null
let resizeObserver = null

function onDaysChange(event) {
  emit('update:days', Number(event.target.value))
}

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
          const day = r.date || String(r.fetched_at || '').slice(0, 10)
          if (r.rank === null || r.rank === undefined) return `${day}<br/>无历史记录`
          if (r.source === 'history') return `${day}<br/>名次：${r.rank}（历史榜单）`
          const time = r.fetched_at ? String(r.fetched_at).slice(11, 16) : ''
          return `${day}${time ? ' ' + time : ''}<br/>名次：${r.rank}`
        },
      },
      grid: { left: 50, right: 20, top: 28, bottom: 56 },
      xAxis: {
        type: 'category',
        data: rows.map((r) => String(r.date || r.fetched_at || '').slice(5, 10)),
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
          connectNulls: false,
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

watch(() => [props.points, props.loading, props.days], renderChart, { deep: true })

onBeforeUnmount(() => {
  if (resizeObserver) resizeObserver.disconnect()
  if (chart) {
    chart.dispose()
    chart = null
  }
})
</script>

<style scoped>
.trend-toolbar {
  display: flex;
  align-items: center;
  justify-content: flex-end;
  gap: 6px;
  margin-bottom: 4px;
  font-size: 14px;
  color: var(--text-muted);
}

.trend-toolbar select {
  background: rgba(30, 27, 75, 0.75);
  color: var(--text-main);
  border: 1px solid var(--card-border);
  border-radius: 8px;
  padding: 3px 8px;
  font-size: 14px;
}

.history-note {
  margin: -2px 0 6px;
  text-align: right;
  font-size: 12px;
  color: #fcd34d;
}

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