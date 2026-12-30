<!--
组件：榜单数据表格

展示当前选中榜单的最新一批歌曲（排名 / 歌名 / 歌手 / 分数 / 抓取时间）。
被 App.vue 使用；数据来自 GET /api/rankings。点击某行 emit select-song 触发趋势图。

作者：      @Wujee001
创建日期：  2026-12-28
版本：      1.0.0

许可证：内部使用，未经许可不得传播。
-->

<template>
  <div class="rankings-table">
    <div class="summary-line">
      <template v-if="summary && summary.total">
        共 {{ summary.total }} 首 · 有分 {{ summary.with_score }} 首 ·
        最高 {{ fmtScore(summary.max_score) }} · 平均 {{ fmtScore(summary.avg_score) }}
        <template v-if="summary.top"> · 第一名《{{ summary.top.title }}》{{ summary.top.artist }}</template>
      </template>
      <template v-else>榜单摘要：暂无</template>
    </div>

    <div v-if="loading" class="state-tip">加载中…</div>
    <div v-else-if="error" class="state-tip error-tip">{{ error }}</div>
    <div v-else-if="!records || !records.length" class="state-tip">
      暂无数据，后台每 15 秒静默抓取，稍后点右上角「更新数据」刷新
    </div>

    <template v-else>
      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th class="col-rank">排名</th>
              <th class="col-title">歌名</th>
              <th class="col-artist">歌手</th>
              <th class="col-score">分数</th>
              <th class="col-time">抓取时间</th>
            </tr>
          </thead>
          <tbody>
            <tr
              v-for="r in visibleRows"
              :key="r.rank + '|' + r.title + '|' + r.artist"
              :class="{ selected: isSelected(r) }"
              @click="emit('select-song', r)"
            >
              <td class="col-rank">{{ r.rank }}</td>
              <td class="col-title">{{ r.title }}</td>
              <td class="col-artist">{{ r.artist }}</td>
              <td class="col-score">{{ fmtScore(r.score) }}</td>
              <td class="col-time">{{ r.fetched_at }}</td>
            </tr>
          </tbody>
        </table>
      </div>
      <div v-if="records.length > MAX_ROWS" class="more-tip">
        仅显示前 {{ MAX_ROWS }} 行，共 {{ records.length }} 条
      </div>
    </template>
  </div>
</template>

<script setup>
import { computed } from 'vue'

const MAX_ROWS = 100

const props = defineProps({
  records: { type: Array, default: () => [] },
  summary: { type: Object, default: null },
  loading: { type: Boolean, default: false },
  error: { type: String, default: '' },
  selectedTitle: { type: String, default: '' },
  selectedArtist: { type: String, default: '' },
})

const emit = defineEmits(['select-song'])

const visibleRows = computed(() => (props.records || []).slice(0, MAX_ROWS))

function isSelected(row) {
  if (row.title !== props.selectedTitle) return false
  return !props.selectedArtist || row.artist === props.selectedArtist
}

function fmtScore(value) {
  if (value === null || value === undefined || Number.isNaN(Number(value))) return '—'
  const n = Number(value)
  return Number.isInteger(n) ? String(n) : n.toFixed(1)
}
</script>

<style scoped>
.summary-line {
  margin-bottom: 8px;
  color: var(--text-muted);
  font-size: 15px;
}

.state-tip {
  padding: 26px 8px;
  text-align: center;
  color: var(--text-muted);
  font-size: 17px;
}

.error-tip {
  color: #fecaca;
}

.table-wrap {
  max-height: 460px;
  overflow: auto;
  border-radius: 8px;
  border: 1px solid rgba(199, 210, 254, 0.18);
}

table {
  width: 100%;
  border-collapse: collapse;
  font-size: 16px;
}

thead th {
  position: sticky;
  top: 0;
  background: rgba(30, 27, 75, 0.92);
  color: var(--accent-blue);
  text-align: left;
  padding: 8px 10px;
  font-weight: normal;
  z-index: 1;
}

tbody td {
  padding: 6px 10px;
  border-top: 1px solid rgba(199, 210, 254, 0.1);
}

tbody tr {
  cursor: pointer;
  transition: background 0.15s;
}

tbody tr:hover {
  background: rgba(165, 180, 252, 0.16);
}

tbody tr.selected {
  background: rgba(165, 180, 252, 0.3);
  color: #fff;
}

.col-rank {
  width: 56px;
  color: var(--primary-a);
}

.col-score {
  width: 90px;
}

.col-time {
  width: 170px;
  color: var(--text-muted);
  font-size: 14px;
}

.more-tip {
  margin-top: 6px;
  font-size: 13px;
  color: var(--text-muted);
  text-align: right;
}
</style>