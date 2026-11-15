<!-- One Ask Nyaaya question: what was asked, the fellow's answer, and sending it
     to Nyaaya's team for review. -->
<template>
  <div class="q-page">
    <main class="screen question">
      <BackButton @back="back" />
      <StateBlock v-if="error" kind="error" :message="error" @retry="load" />
      <StateBlock v-else-if="!q" kind="loading" />
      <template v-if="q">
        <header class="title">
          <p class="section-title">{{ [t('Ask Nyaaya'), tv(q.topic)].filter(Boolean).join(' · ') }}</p>
          <h1 ref="heading" tabindex="-1">{{ headingText }}</h1>
          <p class="meta">
            <span v-if="badge" class="status" :class="badge.tone">{{ badge.label }}</span>
            <span>{{ [q.assigned_by_name && t('Assigned by {0}', q.assigned_by_name), short(q.assigned_on)].filter(Boolean).join(' · ') }}</span>
          </p>
        </header>

        <blockquote class="asked">
          <p>“{{ q.question }}”</p>
          <footer v-if="q.source || q.answer_language">{{ [q.source && t('From {0}', q.source), tv(q.answer_language)].filter(Boolean).join(' · ') }}</footer>
        </blockquote>

        <p v-if="q.status === 'Needs Revision' && q.review_comment" class="callout changes">
          <strong>{{ t('{0} asked for changes', q.reviewer_name || t('The reviewer')) }}</strong>
          <span>{{ q.review_comment }}</span>
        </p>

        <div class="field">
          <label class="section-title" for="answer">{{ t('Your answer') }}</label>
          <textarea v-if="q.can_edit" id="answer" v-model="answer" class="box" rows="6" :aria-invalid="!!failure"></textarea>
          <p v-else class="box readonly">{{ q.answer || t('No answer yet.') }}</p>
          <p class="hint">{{ q.can_edit ? t('Write in simple words. Nyaaya’s team will check it for accuracy before it goes to the person.') : statusNote }}</p>
        </div>

        <section v-if="q.follow_ups.length">
          <h2 class="section-title">{{ t('Follow-up questions') }}</h2>
          <ul class="follow">
            <li v-for="f in q.follow_ups" :key="f.name">
              <RouterLink :to="`/ask/${encodeURIComponent(f.name)}`"><strong>“{{ f.question }}”</strong></RouterLink>
              <span class="hint">{{ t('Asked {0}', short(f.asked_on)) }} · {{ f.answered ? t('Answered') : t('Not answered yet') }}</span>
            </li>
          </ul>
        </section>
        <p v-if="saved" class="saved" role="status">{{ saved }}</p>
        <p v-if="failure" class="error" role="alert">{{ failure }}</p>
      </template>
    </main>
    <footer v-if="q?.can_edit" class="actions">
      <button type="button" class="primary outline" :disabled="busy" @click="save(false)">{{ t('Save') }}</button>
      <button type="button" class="primary" :disabled="busy" @click="save(true)">{{ busy ? t('Sending…') : t('Send for review') }}</button>
    </footer>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, nextTick } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import BackButton from '../../components/BackButton.vue'
import StateBlock from '../../components/StateBlock.vue'
import { getQuestion, saveAnswer } from '../../api'
import { dueBadge } from '../../lib/due'
import { loadAlerts } from '../../lib/alerts'
import { t, fmt, day, tv } from '../../i18n'

const route = useRoute()
const router = useRouter()
const q = ref(null)
const answer = ref('')
const error = ref('')
const failure = ref('')
const saved = ref('')
const busy = ref(false)
const heading = ref(null)

const short = (d) => (d ? fmt(day(d), { day: 'numeric', month: 'short' }) : '')
// The question's first sentence is its title; the full text is quoted below.
const headingText = computed(() => {
  const first = (q.value?.question || '').split(/(?<=[?.!])\s/)[0]
  return first.length > 70 ? `${first.slice(0, 67)}…` : first
})
const badge = computed(() => {
  const s = q.value?.status
  if (s === 'Needs Revision') return { label: t('Changes requested'), tone: 'bad' }
  if (s === 'Under Review') return { label: t('In review'), tone: 'neutral' }
  if (['Approved', 'Sent to Asker', 'Closed'].includes(s)) return { label: t(s === 'Approved' ? 'Approved' : 'Sent'), tone: 'good' }
  return dueBadge(q.value?.due_date, t)
})
const statusNote = computed(() =>
  q.value?.status === 'Under Review' ? t('With Nyaaya’s team for review. You can edit it again if they ask for changes.') : t('This answer has been approved.'),
)

async function load() {
  error.value = ''
  try {
    q.value = await getQuestion(route.params.name)
    answer.value = q.value.answer
    await nextTick()
    heading.value?.focus()
  } catch (e) {
    error.value = e.message
  }
}
async function save(submit) {
  failure.value = ''
  saved.value = ''
  if (submit && !answer.value.trim()) {
    failure.value = t('Write the answer before sending it for review.')
    return
  }
  busy.value = true
  try {
    await saveAnswer(q.value.name, answer.value, submit)
    if (submit) {
      loadAlerts().catch(() => {})
      router.replace('/ask')
    } else {
      saved.value = t('Saved. Send it for review when it’s ready.')
      await load()
    }
  } catch (e) {
    failure.value = e.message
  } finally {
    busy.value = false
  }
}
const back = () => (window.history.state?.back ? router.back() : router.replace('/ask'))
onMounted(load)
</script>

<style scoped>
.q-page { min-height: 100dvh; display: flex; flex-direction: column; }
.question { flex: 1; gap: 1.5rem; padding-bottom: 2.5rem; }
.title { display: flex; flex-direction: column; gap: 0.5rem; }
.title h1:focus { outline: none; }
.meta { display: flex; flex-wrap: wrap; align-items: center; gap: 0.5rem; color: var(--muted-foreground); font-size: 0.875rem; }
.status { padding: 2px 0.5rem; border: 1px solid currentColor; border-radius: 4px; font-weight: 600; }
.status.bad { color: var(--danger); } .status.good { color: var(--success); } .status.neutral { color: var(--muted-foreground); }
.status.draft { color: var(--warning); } .status.info { color: var(--primary); }
.asked { margin: 0; padding: 1rem 1.125rem; border: 0; border-radius: 5px; background: var(--secondary); color: var(--foreground); font-style: normal; display: flex; flex-direction: column; gap: 0.5rem; }
.asked p { font-weight: 700; line-height: 1.45; white-space: pre-line; }
.asked footer { color: var(--muted-foreground); font-size: 0.875rem; }
.changes { display: flex; flex-direction: column; gap: 0.25rem; background: #faece9; }
.changes strong { color: var(--danger); }
.field { display: flex; flex-direction: column; gap: 0.5rem; }
.readonly { margin: 0; background: var(--secondary); white-space: pre-line; }
.hint { color: var(--muted-foreground); font-size: 0.875rem; line-height: 1.45; }
section { display: flex; flex-direction: column; gap: 0.5rem; }
.follow { list-style: none; margin: 0; padding: 0 0 0 1rem; border-left: 3px solid var(--border); display: flex; flex-direction: column; gap: 0.75rem; }
.follow li { display: flex; flex-direction: column; gap: 2px; }
.follow a { color: inherit; text-decoration: none; }
.saved { color: var(--success); font-weight: 600; }
.actions { position: sticky; bottom: 0; z-index: 1; display: flex; gap: 0.75rem; width: 100%; max-width: 28rem; margin: 0 auto; padding: 1rem 2.375rem calc(1.5rem + env(safe-area-inset-bottom)); border-top: 1px solid var(--border); background: var(--background); }
.actions .outline { flex: 1; min-height: 3.75rem; }
.actions .primary:not(.outline) { flex: 1.6; min-height: 3.75rem; }
</style>
