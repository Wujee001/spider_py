// ============================================================================
// 接口请求封装
//
// 统一封装 /api 六个接口的 axios 调用，供各组件使用；不含业务逻辑。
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

// TODO: 各函数参数与返回结构待商谈
export async function listCharts() {
  throw new Error('TODO: listCharts 未实现')
}

export async function crawl(selectedKeys) {
  throw new Error('TODO: crawl 未实现')
}

export async function getRankings(params) {
  throw new Error('TODO: getRankings 未实现')
}

export async function getTrend(params) {
  throw new Error('TODO: getTrend 未实现')
}

export async function getCompare() {
  throw new Error('TODO: getCompare 未实现')
}

export async function getStatus() {
  throw new Error('TODO: getStatus 未实现')
}

export { http }