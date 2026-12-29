<template>
  <div class="office-page">
    <div class="head">
      <div>
        <h1>{{ t('Ask Nyaaya') }}</h1>
        <p class="sub">{{ t('Questions from the helpline, website and sessions') }}</p>
      </div>
      <div class="actions">
        <button v-if="canReview" type="button" class="btn solid" @click="adding = !adding">{{ t('Add a question') }}</button>
        <button type="button" class="btn outline" :disabled="!rows?.length" @click="exportCsv">{{ t('Export to Sheets') }}</button>
      </div>
    </div>
    <form v-if="adding" class="panel add" novalidate @submit.prevent="addQuestion">
      <h2 class="section-title">{{ t('Add a question') }}</h2>
      <label for="nq">{{ t('Question') }}</label>
      <textarea id="nq" v-model="nq.question" class="box" rows="3" :aria-invalid="!!nqError.question"></textarea>
      <p v-if="nqError.question" class="error" role="alert">{{ nqError.question }}</p>
      <div class="two">
        <div>
          <label for="nsrc">{{ t('How it came in') }}</label>
          <select id="nsrc" v-model="nq.source" class="box">
            <option value="">{{ t('Choose one') }}</option>
            <option v-for="o in SOURCES" :key="o" :value="o">{{ t(o) }}</option>
          </select>
        </div>
        <div>
          <label for="ntag">{{ t('Topic') }}</label>
          <input id="ntag" v-model="nq.tags" class="box" autocomplete="off" />
        </div>
        <div>
          <label for="nfel">{{ t('Give it to') }}</label>
          <select id="nfel" v-model="nq.fellow" class="box" :aria-invalid="!!nqError.fellow">
            <option value="">{{ t('Choose a fellow') }}</option>
            <option v-for="f in fellows" :key="f.user" :value="f.user">{{ f.full_name }}{{ f.state ? ` · ${tv(f.state)}` : '' }}</option>
          </select>
          <p v-if="nqError.fellow" class="error" role="alert">{{ nqError.fellow }}</p>
        </div>
        <div>
          <label for="ndue">{{ t('Answer by') }}</label>
          <DateBox id="ndue" v-model="nq.due_date" :min="today" />
        </div>
      </div>
      <p v-if="nqFailure" class="error" role="alert">{{ nqFailure }}</p>
      <div class="row">
        <button type="button" class="btn outline" @click="adding = false">{{ t('Cancel') }}</button>
        <button type="submit" class="btn solid" :disabled="busy">{{ busy ? t('Sending…') : t('Assign') }}</button>
      </div>
    </form>
    <StateBlock v-if="error" kind="error" :message="error" @retry="load" />
    <StateBlock v-else-if="!rows" kind="loading" />
    <div v-else-if="rows.length" class="split ask">
      <table v-cards class="table">
        <thead><tr><th>{{ t('Question') }}</th><th>{{ t('Assigned to') }}</th><th>{{ t('Status') }}</th></tr></thead>
        <tbody>
          <tr v-for="q in rows" :key="q.name" class="clickable" :class="{ picked: q.name === picked?.name }" @click="pick(q)">
            <td><button type="button" class="q" @click.stop="pick(q)">“{{ q.question }}”</button></td>
            <td>{{ q.fellow_name || t('Not assigned') }}</td>
            <td><span class="tag" :class="status(q).tone">{{ status(q).label }}</span></td>
          </tr>
        </tbody>
      </table>
      <aside v-if="picked" class="panel" aria-live="polite">
        <p class="meta">{{ [tv(picked.tags), picked.source, tv(picked.answer_language)].filter(Boolean).join(' · ') }}</p>
        <p class="question">“{{ picked.question }}”</p>
        <template v-if="picked.answer">
          <h2 class="section-title">{{ t('Answer from {0}', picked.fellow_name) }}</h2>
          <p class="answer">{{ picked.answer }}</p>
        </template>
        <p v-else class="muted">{{ t('{0} has not answered yet.', picked.fellow_name || t('The fellow')) }}</p>
        <p v-if="picked.review_comment && picked.status !== 'Under Review'" class="muted">{{ t('Last comment: {0}', picked.review_comment) }}</p>
        <template v-if="canReview && picked.status === 'Under Review'">
          <label class="section-title" for="comment">{{ t('Comment for the fellow (optional)') }}</label>
          <textarea id="comment" v-model="comment" class="box" rows="3"></textarea>
          <p v-if="failure" class="error" role="alert">{{ failure }}</p>
          <div class="row">
            <button type="button" class="btn outline" :disabled="busy" @click="decide('Needs Revision')">{{ t('Ask for changes') }}</button>
            <button type="button" class="btn solid" :disabled="busy" @click="decide('Approved')">{{ t('Approve') }}</button>
          </div>
          <p class="foot">{{ t('After approval, the answer is ready to send back to the person who asked.') }}</p>
        </template>
      </aside>
    </div>
    <StateBlock v-else kind="empty" :title="t('No questions yet')" :message="t('Use Add a question to give one to a fellow.')" />
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import StateBlock from '../../components/StateBlock.vue'
import DateBox from '../../components/form/DateBox.vue'
import { office } from '../../api'
import { downloadCsv } from '../../lib/csv'
import { t, fmt, day, tv } from '../../i18n'

const SOURCES = ['Website comment', 'Ask Nyaaya form', 'WhatsApp helpline', 'Social media', 'LLP session', 'Other']
const today = new Date().toLocaleDateString('en-CA')
const adding = ref(false)
const fellows = ref([])
const nq = reactive({ question: '', source: '', tags: '', fellow: '', due_date: '' })
const nqError = reactive({})
const nqFailure = ref('')
const rows = ref(null)
const picked = ref(null)
const canReview = ref(false)
const comment = ref('')
const busy = ref(false)
const failure = ref('')
const error = ref('')
const LABEL = { 'Under Review': ['In review', 'info'], 'Needs Revision': ['Changes asked', 'bad'], Approved: ['Approved', 'good'], 'Sent to Asker': ['Sent', 'good'], Closed: ['Closed', 'good'], 'Draft Answer': ['Draft', 'info'], Assigned: ['New', 'info'] }
function status(q) {
  if (['Assigned', 'Draft Answer'].includes(q.status) && q.due_date) {
    const n = Math.round((day(q.due_date) - day(new Date().toLocaleDateString('en-CA'))) / 864e5)
    if (n < 0) return { label: t(n === -1 ? 'Overdue 1 day' : 'Overdue {0} days', -n), tone: 'bad' }
    if (n === 0) return { label: t('Due today'), tone: 'warn' }
  }
  const [label, tone] = LABEL[q.status] || [q.status, 'info']
  return { label: t(label), tone }
}
function pick(q) {
  picked.value = q
  comment.value = ''
  failure.value = ''
}
async function decide(decision) {
  failure.value = ''
  if (decision === 'Needs Revision' && !comment.value.trim()) {
    failure.value = t('Say what the fellow should change.')
    return
  }
  busy.value = true
  try {
    await office('review_question', { name: picked.value.name, decision, comment: comment.value })
    const name = picked.value.name
    await load()
    picked.value = rows.value.find((q) => q.name === name) || null
  } catch (e) {
    failure.value = e.message
  } finally {
    busy.value = false
  }
}
async function addQuestion() {
  nqFailure.value = ''
  nqError.question = nq.question.trim() ? '' : t('Write the question.')
  nqError.fellow = nq.fellow ? '' : t('Choose the fellow who will answer it.')
  if (nqError.question || nqError.fellow) return
  busy.value = true
  try {
    const { name } = await office('add_question', { ...nq })
    Object.assign(nq, { question: '', source: '', tags: '', fellow: '', due_date: '' })
    adding.value = false
    await load()
    picked.value = rows.value.find((q) => q.name === name) || picked.value
  } catch (e) {
    nqFailure.value = e.message
  } finally {
    busy.value = false
  }
}
function exportCsv() {
  downloadCsv('ask-nyaaya.csv', ['Question', 'Assigned to', 'Status', 'Due', 'Source', 'Tags', 'Answer'],
    rows.value.map((q) => [q.question, q.fellow_name, q.status, q.due_date, q.source, q.tags, q.answer]))
}
async function load() {
  error.value = ''
  try {
    const res = await office('questions')
    rows.value = res.questions
    canReview.value = res.can_review
    if (!picked.value && rows.value.length) picked.value = rows.value[0]
    if (canReview.value && !fellows.value.length) fellows.value = (await office('fellows')).fellows
  } catch (e) {
    error.value = e.message
  }
}
onMounted(load)
</script>

<style scoped src="./office.css"></style>
<style scoped>
.ask { grid-template-columns: 7fr 5fr; }
.add { position: static; margin-bottom: 1.5rem; max-width: 50rem; }
.add label { font-weight: 600; color: var(--primary); }
.two { display: grid; grid-template-columns: 1fr 1fr; gap: 1rem; }
.two > div { display: flex; flex-direction: column; gap: 0.375rem; }
@media (max-width: 700px) { .two { grid-template-columns: 1fr; } }
.q { width: auto; padding: 0; border: 0; background: none; text-align: left; font-weight: 600; color: var(--foreground); }
tr.picked td { background: #e7f1f2; }
.panel { padding: 1.25rem; border: 1px solid var(--border); border-radius: 6px; display: flex; flex-direction: column; gap: 0.875rem; position: sticky; top: 1.5rem; }
.meta { color: var(--primary); font-size: 0.875rem; font-weight: 500; }
.question { font-weight: 700; line-height: 1.45; }
.answer { padding: 0.875rem 1rem; border-radius: 5px; background: var(--secondary); line-height: 1.5; white-space: pre-line; }
.muted { color: var(--muted-foreground); }
.row { display: grid; grid-template-columns: 1fr 1fr; gap: 0.75rem; }
</style>
