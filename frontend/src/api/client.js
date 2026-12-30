// ============================================================================
// 接口请求封装
//
// 统一封装 /api 八个接口的 axios 调用，供各组件使用；不含业务逻辑。
// 被 App.vue / 组件调用；开发环境经 vite proxy 转发到 Flask。
//
// 作者：      @Wujee001
// 创建日期：  2026-12-28
// 版本：      1.0.0
//
// 许可证：内部使用，未经许可不得传播。
// ============================================================================

import axios from 'axios'

const http = axios.create({
  baseURL: '/api',
  timeout: 0,
})

// 清单：GET /api/charts → { charts: [{platform, chart_key, chart_name, key}], total }
export async function listCharts() {
  const { data } = await http.get('/charts')
  return data
}

// 同步勾选：POST /api/selection {charts} → { charts, total }（后台每 15 秒按勾选抓取）
export async function setSelection(selectedKeys) {
  const { data } = await http.post('/selection', { charts: selectedKeys })
  return data
}

// 最新榜单：GET /api/rankings?platform=&chart_key= → { platform, chart_key, total, fetched_at, records, summary }
export async function getRankings(params) {
  const { data } = await http.get('/rankings', { params })
  return data
}

// 单曲趋势：GET /api/trend?platform=&chart_key=&title=&artist=&days= → { platform, chart_key, title, artist, days, total, note, points:[{date,fetched_at,rank,source}] }
export async function getTrend(params) {
  const { data } = await http.get('/trend', { params })
  return data
}

// 跨平台对比：GET /api/compare?batch_id=&min_platforms= → { total, min_platforms, batch_id, songs }
export async function getCompare(params) {
  const { data } = await http.get('/compare', { params })
  return data
}

// 最新更新时间：GET /api/status → { last_updated, scheduler }
export async function getStatus() {
  const { data } = await http.get('/status')
  return data
}

// 榜单问答：POST /api/chat {platform, chart_key, messages} → { reply, model, chart_name, total }
export async function chat(payload) {
  const { data } = await http.post('/chat', payload)
  return data
}