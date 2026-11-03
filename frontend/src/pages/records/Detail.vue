<!-- One record as the fellow filed it, its documents, and the conversation about it. -->
<template>
  <main class="screen detail">
    <BackButton @back="back" />

    <p v-if="error" class="error" role="alert">
      {{ error }}
      <button class="link" type="button" @click="load">{{ t('Try again') }}</button>
    </p>
    <p v-else-if="!rec" class="empty" aria-busy="true">{{ t('Loading…') }}</p>

    <template v-if="rec">
      <header class="title">
        <p class="section-title">{{ t(KIND_LABEL[rec.kind] || rec.doctype) }}</p>
        <h1 ref="heading" tabindex="-1">{{ rec.title }}</h1>
        <p class="meta">
          <span v-if="status" class="status" :class="status.tone">{{ t(status.label) }}</span>
          <span>{{ checked }}</span>
        </p>
      </header>

      <div v-if="rec.needs_action" class="callout act">
        <p>{{ t('Your state manager approved this request. Add what you did about it.') }}</p>
        <RouterLink :to="{ path: '/add/prelitigation-action', query: { request: rec.name } }" class="button primary">
          {{ t('Add action taken') }}
        </RouterLink>
      </div>

      <section v-for="s in rec.sections" :key="s.title">
        <h2 v-if="s.title" class="section-title">{{ s.title }}</h2>
        <dl class="card">
          <div v-for="row in s.rows" :key="row.label">
            <dt>{{ row.label }}</dt>
            <dd>{{ show(row) }}</dd>
          </div>
        </dl>
      </section>

      <section v-if="rec.documents.length">
        <h2 class="section-title">{{ t('Documentation') }}</h2>
        <ul class="files">
          <li v-for="f in rec.documents" :key="f.url" class="file">
            <Icon name="file" class="muted" />
            <span class="text">
              <strong>{{ f.link ? f.label : f.name }}</strong>
              <span class="small">{{ f.link ? host(f.url) : [f.label, f.size && size(f.size)].filter(Boolean).join(' · ') }}</span>
            </span>
            <a :href="f.url" target="_blank" rel="noopener" class="view">{{ f.link ? t('Open') : t('View') }}</a>
          </li>
        </ul>
      </section>

      <section class="comments">
        <h2 class="section-title">{{ t('Comments') }}</h2>
        <p v-if="commentsError" class="error" role="alert">{{ commentsError }}</p>
        <p v-else-if="!threads.length" class="empty">{{ t('No comments yet. Your state manager’s questions about this record will appear here.') }}</p>
        <ul class="thread">
          <li v-for="c in threads" :key="c.name">
            <Comment :c="c" />
            <ul v-if="c.replies.length" class="replies">
              <li v-for="r in c.replies" :key="r.name"><Comment :c="r" /></li>
            </ul>
          </li>
        </ul>
        <form class="reply" @submit.prevent="send">
          <label class="sr" for="reply">{{ threads.length ? t('Write a reply') : t('Write a comment') }}</label>
          <textarea id="reply" v-model="draft" class="box" rows="1" :placeholder="threads.length ? t('Write a reply') : t('Write a comment')"></textarea>
          <button type="submit" class="link send" :disabled="sending || !draft.trim()">{{ sending ? t('Sending…') : t('Send') }}</button>
        </form>
        <p v-if="sendError" class="error" role="alert">{{ sendError }}</p>
      </section>
    </template>
  </main>
</template>

<script setup>
import { ref, computed, h, onMounted, nextTick } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import BackButton from '../../components/BackButton.vue'
import Icon from '../../components/Icon.vue'
import { getRecord, getComments, addComment } from '../../api'
import { KIND_LABEL, badge } from '../../lib/records'
import { size } from '../../lib/image'
import { t, fmt, day } from '../../i18n'

const route = useRoute()
const router = useRouter()
const rec = ref(null)
const error = ref('')
const comments = ref([])
const commentsError = ref('')
const draft = ref('')
const sending = ref(false)
const sendError = ref('')
const heading = ref(null)

const status = computed(() => rec.value && badge(rec.value))
const long = { day: 'numeric', month: 'short', year: 'numeric' }
const when = (s) => fmt(new Date(String(s).replace(' ', 'T')), { day: 'numeric', month: 'short' })
const checked = computed(() => {
  const r = rec.value
  if (r.validated_by) return t('Checked by {0} · {1}', r.validated_by, when(r.validated_on))
  return r.date ? fmt(day(r.date), long) : ''
})

function show(row) {
  if (row.type === 'Date') return fmt(day(row.value), long)
  if (row.type === 'Datetime') return fmt(new Date(String(row.value).replace(' ', 'T')), { ...long, hour: 'numeric', minute: '2-digit' })
  return row.value
}
const host = (url) => {
  try {
    return new URL(url).hostname.replace(/^www\./, '')
  } catch {
    return url
  }
}

// One level of replies under each comment, as the server stores them.
const threads = computed(() => {
  const top = comments.value.filter((c) => !c.parent_comment).map((c) => ({ ...c, replies: [] }))
  const byName = Object.fromEntries(top.map((c) => [c.name, c]))
  for (const c of comments.value) if (c.parent_comment) (byName[c.parent_comment]?.replies || top).push({ ...c, replies: [] })
  return top
})

const Comment = (props) =>
  h('div', { class: 'comment' }, [
    h('p', { class: 'who' }, [h('strong', props.c.author_name || props.c.author), ' ', h('span', when(props.c.posted_at) + ', ' + fmt(new Date(String(props.c.posted_at).replace(' ', 'T')), { hour: 'numeric', minute: '2-digit' }))]),
    h('p', { class: 'body' }, props.c.comment_text),
  ])
Comment.props = ['c']

async function load() {
  error.value = ''
  try {
    rec.value = await getRecord(route.params.slug, route.params.name)
    await nextTick()
    heading.value?.focus()
    loadComments()
  } catch (e) {
    error.value = e.message
  }
}

async function loadComments() {
  commentsError.value = ''
  try {
    comments.value = await getComments(rec.value.doctype, rec.value.name)
  } catch (e) {
    commentsError.value = e.message
  }
}

// A reply joins the latest conversation; with none yet it starts one.
async function send() {
  const text = draft.value.trim()
  if (!text) return
  sending.value = true
  sendError.value = ''
  try {
    const parent = threads.value.at(-1)?.name
    const posted = await addComment(rec.value.doctype, rec.value.name, text, parent)
    comments.value = [...comments.value, posted]
    draft.value = ''
  } catch (e) {
    sendError.value = e.message
  } finally {
    sending.value = false
  }
}

const back = () => (window.history.state?.back ? router.back() : router.replace('/records'))

onMounted(load)
</script>

<style scoped>
.detail { gap: 1.75rem; padding-bottom: 2.5rem; }
.title { display: flex; flex-direction: column; gap: 0.5rem; }
.title h1:focus { outline: none; }
.meta { display: flex; flex-wrap: wrap; align-items: center; gap: 0.5rem; color: var(--muted-foreground); font-size: 0.875rem; }
.status { padding: 2px 0.5rem; border: 1px solid currentColor; border-radius: 4px; font-weight: 600; line-height: 1.4; }
.status.neutral { color: var(--muted-foreground); }
.status.good { color: var(--success); }
.status.bad { color: var(--danger); }
.status.info { color: var(--primary); }
section { display: flex; flex-direction: column; gap: 0.75rem; }

.card { margin: 0; padding: 1rem; border: 1px solid var(--border); border-radius: 5px; display: flex; flex-direction: column; gap: 0.875rem; }
.card dt { color: var(--muted-foreground); font-size: 0.875rem; line-height: 1.4; }
.card dd { margin: 2px 0 0; font-weight: 600; line-height: 1.45; white-space: pre-line; overflow-wrap: anywhere; }

.act { display: flex; flex-direction: column; gap: 0.75rem; color: var(--foreground); }
.button { display: flex; align-items: center; justify-content: center; min-height: 3.25rem; border-radius: 0.625rem; font-weight: 700; text-decoration: none; }
.button.primary { color: var(--primary-foreground); background: var(--primary); }

.files { list-style: none; margin: 0; padding: 0; display: flex; flex-direction: column; gap: 0.625rem; }
.file { display: flex; align-items: center; gap: 0.75rem; padding: 0.875rem 1rem; border: 1px solid var(--border); border-radius: 5px; }
.file .text { flex: 1; min-width: 0; display: flex; flex-direction: column; gap: 2px; }
.file strong { font-weight: 600; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.small { color: var(--muted-foreground); font-size: 0.875rem; }
.muted { color: var(--muted-foreground); flex: none; }
.view { color: var(--primary); font-weight: 600; text-underline-offset: 3px; padding: 0.5rem 0; flex: none; }

.thread, .replies { list-style: none; margin: 0; padding: 0; display: flex; flex-direction: column; gap: 1rem; }
.replies { margin-top: 0.875rem; padding-left: 1rem; border-left: 3px solid var(--border); }
.comments :deep(.who) { font-size: 0.875rem; color: var(--muted-foreground); }
.comments :deep(.who strong) { color: var(--foreground); font-size: 1rem; }
.comments :deep(.body) { margin-top: 2px; line-height: 1.5; white-space: pre-line; overflow-wrap: anywhere; }
.reply { position: relative; display: flex; }
.reply .box { padding-right: 5rem; min-height: 3.5rem; resize: vertical; }
.send { position: absolute; z-index: 1; right: 1rem; top: 50%; translate: 0 -50%; font-weight: 700; text-decoration: none; }
.empty { color: var(--muted-foreground); }
.sr { position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%); white-space: nowrap; }
</style>
