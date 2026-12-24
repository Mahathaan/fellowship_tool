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

      <div v-if="rec.can_fix" class="callout fixing" role="status">
        <strong>{{ t(rec.flags.length === 1 ? '1 field needs fixing' : '{0} fields need fixing', rec.flags.length) }}</strong>
        <p>{{ t('Fix the fields marked in red, then resubmit.') }}</p>
      </div>
      <div v-else-if="rec.flags.length" class="callout">
        {{ t('Sent back to {0} to fix {1}.', rec.fellow_name || t('the fellow'), rec.flags.map((f) => f.label).join(', ')) }}
      </div>

      <div v-else-if="rec.validation_status === 'Flagged'" class="callout">
        {{ t('Sent back for a correction. The comments below say what to change.') }}
      </div>

      <section v-if="rec.can_fix" class="fixes">
        <FixField v-for="f in rec.flags" :id="'fix-' + f.fieldname" :key="f.fieldname" v-model="fixes[f.fieldname]"
          :flag="f" @update:file="files[f.fieldname] = $event" />
      </section>

      <div v-if="rec.can_report" class="callout act">
        <strong>{{ t('Did this session happen?') }}</strong>
        <p>{{ t('Add how many came, what they asked, and photos.') }}</p>
        <RouterLink :to="reportLink" class="button primary">{{ t('Report this session') }}</RouterLink>
      </div>
      <RouterLink v-if="rec.can_edit" :to="`/records/${rec.slug}/${encodeURIComponent(rec.name)}/edit`" class="button outline">
        {{ rec.can_report ? t('Change the plan') : t('Edit this record') }}
      </RouterLink>

      <RouterLink v-if="rec.can_validate" :to="`/validate/${rec.slug}/${encodeURIComponent(rec.name)}`" class="button primary">
        {{ t('Check this record') }}
      </RouterLink>

      <div v-if="rec.outcome === 'Moved to Litigation' && rec.client" class="callout act">
        <p>{{ t('This request moved to litigation. Take the case to court to keep its hearings and documents together.') }}</p>
        <RouterLink :to="{ path: '/add/onboarding', query: { client: rec.client } }" class="button primary">{{ t('Take the case to court') }}</RouterLink>
      </div>
      <div v-if="rec.client || rec.doctype === 'New Client Onboarding'" class="jumps">
        <RouterLink v-if="rec.doctype === 'New Client Onboarding'" :to="`/cases/${encodeURIComponent(rec.name)}`">{{ t('Open case') }}</RouterLink>
        <RouterLink v-if="rec.client" :to="`/clients/${encodeURIComponent(rec.client)}`">{{ t('Open client') }}</RouterLink>
      </div>

      <div v-if="rec.needs_action" class="callout act">
        <p>{{ t('Your state manager approved this request. Add what you did about it.') }}</p>
        <RouterLink :to="{ path: '/add/prelitigation-action', query: { request: rec.name } }" class="button primary">
          {{ t('Add action taken') }}
        </RouterLink>
      </div>

      <section v-for="s in sections" :key="s.title">
        <h2 v-if="s.title" class="section-title">{{ t(s.title) }}</h2>
        <dl class="card">
          <div v-for="row in s.rows" :key="row.label" :class="{ flagged: flaggedNames.has(row.fieldname) }">
            <dt>{{ t(row.label) }}<span v-if="flaggedNames.has(row.fieldname)"> · {{ t('Flagged') }}</span></dt>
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

      <section v-if="rec.changes.length">
        <h2 class="section-title">{{ t('Changes') }}</h2>
        <ul class="card changes">
          <li v-for="(c, i) in rec.changes" :key="i">
            <strong>{{ c.label }}</strong>
            <span v-if="c.old || c.new">{{ t('{0} → {1}', tv(c.old) || '—', tv(c.new) || '—') }}</span>
            <span class="small">{{ c.by }} · {{ when(c.on) }}</span>
          </li>
        </ul>
      </section>

      <section v-if="rec.can_delete" class="remove">
        <button v-if="!confirming" type="button" class="link danger" @click="confirming = true">{{ t('Delete this record') }}</button>
        <div v-else class="callout" role="alertdialog" aria-labelledby="del-title">
          <strong id="del-title">{{ t('Delete this record?') }}</strong>
          <p>{{ t('It disappears from the app for everyone. Central Team IT can restore it.') }}</p>
          <p v-if="removeError" class="error" role="alert">{{ removeError }}</p>
          <div class="choices">
            <button type="button" class="primary danger-fill" :disabled="removing" @click="remove">{{ removing ? t('Deleting…') : t('Yes, delete') }}</button>
            <button type="button" class="outline" :disabled="removing" @click="confirming = false">{{ t('Keep it') }}</button>
          </div>
        </div>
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
  <footer v-if="rec?.can_fix" class="actions">
    <p v-if="fixError" class="error" role="alert">{{ fixError }}</p>
    <button type="button" class="primary" :disabled="fixing" @click="sendFixes">
      {{ fixing ? t('Sending…') : t('Fix and resubmit') }}
    </button>
  </footer>
</template>

<script setup>
import { ref, computed, h, onMounted, nextTick } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import BackButton from '../../components/BackButton.vue'
import Icon from '../../components/Icon.vue'
import FixField from '../../components/form/FixField.vue'
import { getRecord, getComments, addComment, resubmit, uploadFile, deleteRecord } from '../../api'
import { DOCTYPE_SLUG, KIND_LABEL, badge } from '../../lib/records'
import { size } from '../../lib/image'
import { t, fmt, day, tv } from '../../i18n'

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
const fixes = ref({})
const files = ref({})
const fixing = ref(false)
const fixError = ref('')
const confirming = ref(false)
const removing = ref(false)
const removeError = ref('')

// While the fellow is fixing, the flagged fields are inputs above, not repeated below.
const flaggedNames = computed(() => new Set((rec.value?.flags || []).map((f) => f.fieldname)))
const sections = computed(() =>
  (rec.value?.sections || [])
    .map((s) => ({ ...s, rows: rec.value.can_fix ? s.rows.filter((r) => !flaggedNames.value.has(r.fieldname)) : s.rows }))
    .filter((s) => s.rows.length),
)

async function sendFixes() {
  fixError.value = ''
  // A required field may not be emptied; a file field keeps its old file unless a new one is chosen.
  const isFile = (f) => f.type === 'Attach' || f.type === 'Attach Image'
  const missing = rec.value.flags.find((f) => f.editable && f.required &&
    (isFile(f) ? !files.value[f.fieldname] && !f.value : !String(fixes.value[f.fieldname] ?? '').trim()))
  if (missing) {
    fixError.value = t('Fill in {0}.', missing.label)
    return
  }
  fixing.value = true
  try {
    const values = {}
    for (const f of rec.value.flags) {
      if (!f.editable) continue
      if (files.value[f.fieldname]) {
        const up = await uploadFile(files.value[f.fieldname], files.value[f.fieldname].name, rec.value.doctype, rec.value.name, f.fieldname)
        values[f.fieldname] = up.file_url
      } else if (String(fixes.value[f.fieldname] ?? '') !== String(f.value ?? '')) {
        values[f.fieldname] = fixes.value[f.fieldname]
      }
    }
    await resubmit(rec.value.slug, rec.value.name, values)
    files.value = {}
    await load()
    window.scrollTo(0, 0)
  } catch (e) {
    fixError.value = e.message
  } finally {
    fixing.value = false
  }
}

// The report form works without signal, so it carries what it needs with it.
const reportLink = computed(() => ({
  path: '/add/awareness-report',
  query: { session: rec.value.name, venue: rec.value.title, date: rec.value.scheduled },
}))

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
  return tv(row.value)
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
  loadComments()
  try {
    rec.value = await getRecord(route.params.slug, route.params.name)
    fixes.value = Object.fromEntries((rec.value.flags || []).map((f) => [f.fieldname, f.value ?? '']))
    await nextTick()
    heading.value?.focus()
  } catch (e) {
    error.value = e.message
  }
}

const DOCTYPE = Object.fromEntries(Object.entries(DOCTYPE_SLUG).map(([doctype, slug]) => [slug, doctype]))
async function loadComments() {
  commentsError.value = ''
  try {
    comments.value = await getComments(DOCTYPE[route.params.slug], route.params.name)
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

async function remove() {
  removing.value = true
  removeError.value = ''
  try {
    await deleteRecord(route.params.slug, route.params.name)
    router.replace('/records')
  } catch (e) {
    removeError.value = e.message
    removing.value = false
  }
}

const back = () => (window.history.state?.back ? router.back() : router.replace('/records'))

onMounted(load)
</script>

<style scoped>
.detail { gap: 1.75rem; padding-bottom: 2.5rem; }
.fixing { background: #faece9; color: var(--foreground); display: flex; flex-direction: column; gap: 0.25rem; }
.fixing strong { color: var(--danger); }
.fixes { gap: 1.5rem; }
.remove .danger { color: var(--danger); font-weight: 600; padding: 0.75rem 0; min-height: 3rem; }
.remove .choices { display: flex; gap: 0.75rem; margin-top: 0.75rem; }
.remove .choices button { flex: 1; min-height: 3.25rem; }
.danger-fill { background: var(--danger); color: #fff; }
.jumps { display: flex; gap: 1.25rem; margin-top: -0.5rem; }
.jumps a { color: var(--primary); font-weight: 600; text-underline-offset: 3px; padding: 0.25rem 0; }
.card .flagged dt, .card .flagged dd { color: var(--danger); }
.actions { position: sticky; bottom: 0; z-index: 1; display: flex; flex-direction: column; gap: 0.5rem; max-width: 28rem; margin: 0 auto; padding: 1rem 2.375rem calc(1.5rem + env(safe-area-inset-bottom)); border-top: 1px solid var(--border); background: var(--background); }
.actions .primary { min-height: 3.75rem; }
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
.button.outline { background: var(--background); color: var(--primary); border: 1px solid var(--primary); }
.changes { list-style: none; }
.changes li { display: flex; flex-direction: column; gap: 2px; overflow-wrap: anywhere; }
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
