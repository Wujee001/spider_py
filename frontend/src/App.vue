<!--
根组件

页面骨架：星空钢琴背景 + 顶部更新栏 + 榜单勾选 + 数据表格 + 图表区。
被 src/main.js 挂载；只做布局与组件拼装，数据请求下放到组件。

作者：      @Wujee001
创建日期：  2026-12-28
版本：      1.0.0

许可证：内部使用，未经许可不得传播。
-->

<template>
  <!-- TODO: 布局骨架待商谈（背景遮罩、顶栏、主区） -->
  <div class="app-root">
    <h1>音乐排行榜爬虫</h1>
    <p><!-- TODO: 挂 UpdateBar / ChartSelector / RankingsTable / 图表组件 --></p>
  </div>
</template>

<script setup>
// TODO: 状态管理（选中榜单、最新更新时间、数据）待商谈
</script>

<style>
/* TODO: 背景图（assets/bg.png）+ 半透明深色遮罩样式待商谈 */
</style>