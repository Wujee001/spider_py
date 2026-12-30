<!--
组件：AI 榜单问答面板

基于当前查看榜单最新数据、三平台全库检索与命中歌曲近 7 天本地快照，由后端调用大模型生成回答。
被 App.vue 使用；调用 POST /api/chat，更新或切换榜单时保留对话记录。

作者：      @Wujee001
创建日期：  2026-12-28
版本：      1.0.0

许可证：内部使用，未经许可不得传播。
-->

<template>
  <div class="chat-panel">
    <div class="chat-head">
      <h2 class="card-title">AI 榜单问答</h2>
      <span v-if="model" class="chat-model">模型：{{ model }}</span>
    </div>

    <div ref="listEl" class="chat-list">
      <div
        v-for="(msg, idx) in messages"
        :key="idx"
        class="chat-item"
        :class="msg.role === 'user' ? 'item-user' : 'item-assistant'"
      >
        <div class="bubble" v-if="msg.role === 'user'">{{ msg.content }}</div>
        <div v-else class="bubble markdown-body" v-html="renderMarkdown(msg.content)"></div>
      </div>
      <div v-if="loading" class="chat-item item-assistant">
        <div class="bubble bubble-loading">思考中…</div>
      </div>
    </div>

    <form class="chat-form" @submit.prevent="send">
      <input
        v-model="draft"
        class="chat-input"
        type="text"
        maxlength="500"
        :disabled="!ready || loading"
        placeholder="问点什么：榜首是谁、某首歌第几名、有多少首歌…"
      />
      <button class="btn btn-small" type="submit" :disabled="!ready || loading || !draft.trim()">
        {{ loading ? '发送中…' : '发送' }}
      </button>
    </form>
    <div v-if="!ready" class="chat-tip">请先在左侧勾选并查看一个榜单</div>
  </div>
</template>

<script setup>
import { computed, nextTick, ref, watch } from 'vue'
import { marked } from 'marked'
import DOMPurify from 'dompurify'
import { chat } from '../api/client'

marked.setOptions({ gfm: true, breaks: true })

DOMPurify.addHook('afterSanitizeAttributes', (node) => {
  if (node.tagName === 'A') {
    node.setAttribute('target', '_blank')
    node.setAttribute('rel', 'noopener noreferrer')
  }
})

function renderMarkdown(text) {
  const html = marked.parse(String(text || ''))
  return DOMPurify.sanitize(html)
}

const props = defineProps({
  platform: { type: String, default: '' },
  chartKey: { type: String, default: '' },
})

const messages = ref([])
const draft = ref('')
const loading = ref(false)
const model = ref('')
const listEl = ref(null)

const ready = computed(() => Boolean(props.platform && props.chartKey))

let welcomed = false

function welcomeText() {
  return '已接入三平台榜单数据，支持当前榜单问答、跨榜单检索、各榜歌曲数与近 7 天排名变化查询。可以问我：榜首是谁、某首歌排第几、这几天排名有变化吗、每个榜各有几首歌等。'
}

function ensureWelcome() {
  if (ready.value && !welcomed) {
    welcomed = true
    messages.value = [{ role: 'assistant', content: welcomeText() }]
  }
}

async function scrollToBottom() {
  await nextTick()
  if (listEl.value) listEl.value.scrollTop = listEl.value.scrollHeight
}

async function send() {
  const text = draft.value.trim()
  if (!text || !ready.value || loading.value) return
  messages.value.push({ role: 'user', content: text })
  draft.value = ''
  loading.value = true
  scrollToBottom()
  try {
    const data = await chat({
      platform: props.platform,
      chart_key: props.chartKey,
      messages: messages.value.map((m) => ({ role: m.role, content: m.content })),
    })
    messages.value.push({ role: 'assistant', content: data.reply || '（模型没有返回内容）' })
    model.value = data.model || ''
  } catch (e) {
    const msg = e?.response?.data?.error || e.message || '问答请求失败'
    messages.value.push({ role: 'assistant', content: '请求失败（HTTP ' + (e?.response?.status || '无响应') + '）：' + msg })
  } finally {
    loading.value = false
    scrollToBottom()
  }
}

watch(
  ready,
  () => ensureWelcome(),
  { immediate: true }
)
</script>

<style scoped>
.chat-head {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  margin-bottom: 8px;
}

.chat-head .card-title {
  margin: 0;
}

.chat-list {
  max-height: 280px;
  overflow-y: auto;
  display: flex;
  flex-direction: column;
  gap: 8px;
  padding: 8px 4px;
  margin-bottom: 10px;
}

.chat-item {
  display: flex;
}

.item-user {
  justify-content: flex-end;
}

.item-assistant {
  justify-content: flex-start;
}

.bubble {
  max-width: 82%;
  padding: 8px 12px;
  border-radius: 12px;
  line-height: 1.65;
  font-size: 15px;
  white-space: pre-line;
  word-break: break-word;
}

.item-user .bubble {
  background: linear-gradient(135deg, rgba(199, 210, 254, 0.45), rgba(165, 180, 252, 0.55));
  border: 1px solid rgba(199, 210, 254, 0.45);
  color: #fff;
}

.item-assistant .bubble {
  background: rgba(30, 27, 75, 0.65);
  border: 1px solid var(--card-border);
  color: var(--text-main);
}

.bubble-loading {
  color: var(--text-muted);
}

/* 模型回复的 Markdown 渲染样式 */
.markdown-body p {
  margin: 0 0 6px;
}

.markdown-body p:last-child {
  margin-bottom: 0;
}

.markdown-body strong {
  color: #e0e7ff;
}

.markdown-body ul,
.markdown-body ol {
  margin: 4px 0 6px;
  padding-left: 22px;
}

.markdown-body li {
  margin: 2px 0;
}

.markdown-body code {
  padding: 1px 5px;
  border-radius: 5px;
  background: rgba(199, 210, 254, 0.16);
  font-family: Consolas, monospace;
  font-size: 14px;
}

.markdown-body pre {
  margin: 6px 0;
  padding: 8px 10px;
  overflow-x: auto;
  border-radius: 8px;
  background: rgba(11, 14, 36, 0.7);
}

.markdown-body pre code {
  padding: 0;
  background: transparent;
}

.markdown-body a {
  color: #bae6fd;
  text-decoration: underline;
}

.markdown-body blockquote {
  margin: 4px 0;
  padding-left: 10px;
  border-left: 3px solid var(--primary-b);
  color: var(--text-muted);
}

.chat-form {
  display: flex;
  align-items: center;
  gap: 10px;
}

.chat-input {
  flex: 1;
  min-width: 0;
  background: rgba(30, 27, 75, 0.75);
  color: var(--text-main);
  border: 1px solid var(--card-border);
  border-radius: 999px;
  padding: 8px 14px;
  font-size: 15px;
  outline: none;
}

.chat-input:focus {
  border-color: var(--primary-b);
  box-shadow: 0 0 10px rgba(165, 180, 252, 0.35);
}

.chat-input::placeholder {
  color: rgba(199, 210, 254, 0.65);
}

.chat-tip {
  margin-top: 8px;
  font-size: 14px;
  color: var(--text-muted);
}

.chat-model {
  font-size: 13px;
  color: var(--text-muted);
}
</style>