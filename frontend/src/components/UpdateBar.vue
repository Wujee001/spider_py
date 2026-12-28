<!--
组件：更新栏

包含「更新数据」按钮与「数据最新更新时间」显示。
被 App.vue 使用；点按钮 emit update，由父组件调 POST /api/crawl。

作者：      @Wujee001
创建日期：  2026-12-28
版本：      1.0.0

许可证：内部使用，未经许可不得传播。
-->

<template>
  <div class="update-bar">
    <button
      class="btn update-btn"
      :disabled="loading || selectedCount === 0"
      :title="selectedCount === 0 ? '请先勾选榜单' : ''"
      @click="emit('update')"
    >
      {{ loading ? '抓取中…' : '更新数据' }}
    </button>
    <span class="updated-text">
      数据最新更新时间：{{ lastUpdated || '暂无数据' }}
    </span>
    <span v-if="notice" class="notice">{{ notice }}</span>
  </div>
</template>

<script setup>
defineProps({
  lastUpdated: { type: String, default: null },
  loading: { type: Boolean, default: false },
  selectedCount: { type: Number, default: 0 },
  notice: { type: String, default: '' },
})

const emit = defineEmits(['update'])
</script>

<style scoped>
.update-bar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 12px;
}

.update-btn {
  font-size: 17px;
  padding: 8px 22px;
}

.updated-text {
  color: var(--text-muted);
  font-size: 16px;
}

.notice {
  flex-basis: 100%;
  font-size: 14px;
  color: var(--accent-blue);
  line-height: 1.5;
  word-break: break-all;
}
</style>