// ============================================================================
// Vite 构建配置
//
// 配置 Vue3 插件与开发代理（/api → http://127.0.0.1:5000），构建产物输出到 dist/。
// 被 npm run dev / npm run build 读取；代理端口需与 backend 配置的 server.port 保持一致。
//
// 作者：      @Wujee001
// 创建日期：  2026-12-28
// 版本：      1.0.0
//
// 许可证：内部使用，未经许可不得传播。
// ============================================================================

import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

export default defineConfig({
  plugins: [vue()],
  server: {
    port: 5173,
    proxy: {
      '/api': {
        target: 'http://127.0.0.1:5000',
        changeOrigin: true,
      },
    },
  },
  build: {
    outDir: 'dist',
  },
})