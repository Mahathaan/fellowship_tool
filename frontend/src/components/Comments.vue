<!-- The conversation about one record: one level of replies, and a box to add to it. -->
<template>
  <section class="comments">
    <h2 class="section-title">{{ t('Comments') }}</h2>
    <p v-if="error" class="error" role="alert">{{ error }}</p>
    <p v-else-if="!threads.length" class="empty">{{ empty }}</p>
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

<script setup>
import { ref, computed, h, onMounted } from 'vue'
import { getComments, addComment } from '../api'
import { t, fmt } from '../i18n'

const props = defineProps({ doctype: String, name: String, empty: String })
const comments = ref([])
const error = ref('')
const draft = ref('')
const sending = ref(false)
const sendError = ref('')

const threads = computed(() => {
  const top = comments.value.filter((c) => !c.parent_comment).map((c) => ({ ...c, replies: [] }))
  const byName = Object.fromEntries(top.map((c) => [c.name, c]))
  for (const c of comments.value) if (c.parent_comment) (byName[c.parent_comment]?.replies || top).push({ ...c, replies: [] })
  return top
})

const posted = (s) => new Date(String(s).replace(' ', 'T'))
const Comment = ({ c }) =>
  h('div', { class: 'comment' }, [
    h('p', { class: 'who' }, [h('strong', c.author_name || c.author), ' ',
      h('span', `${fmt(posted(c.posted_at), { day: 'numeric', month: 'short' })}, ${fmt(posted(c.posted_at), { hour: 'numeric', minute: '2-digit' })}`)]),
    h('p', { class: 'body' }, c.comment_text),
  ])
Comment.props = ['c']

async function load() {
  error.value = ''
  try {
    comments.value = await getComments(props.doctype, props.name)
  } catch (e) {
    error.value = e.message
  }
}

// A reply joins the latest conversation; with none yet it starts one.
async function send() {
  const text = draft.value.trim()
  if (!text) return
  sending.value = true
  sendError.value = ''
  try {
    comments.value = [...comments.value, await addComment(props.doctype, props.name, text, threads.value.at(-1)?.name)]
    draft.value = ''
  } catch (e) {
    sendError.value = e.message
  } finally {
    sending.value = false
  }
}

onMounted(load)
</script>

<style scoped>
.comments { display: flex; flex-direction: column; gap: 0.5rem; }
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
