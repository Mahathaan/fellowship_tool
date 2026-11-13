<!-- Ask Nyaaya questions assigned to the fellow, by where each one stands. -->
<template>
  <main class="screen ask">
    <BackButton @back="back" />
    <header>
      <h1>{{ t('Ask Nyaaya') }}</h1>
      <p class="intro">{{ t('Questions assigned to you') }}</p>
    </header>
    <div class="chips" role="group" :aria-label="t('Status')">
      <button v-for="b in BUCKETS" :key="b.value" type="button" class="chip" :aria-pressed="bucket === b.value" @click="bucket = b.value">
        {{ t(b.label) }} · {{ count(b.value) }}
      </button>
    </div>
    <StateBlock v-if="error" kind="error" :message="error" @retry="load" />
    <StateBlock v-else-if="!rows" kind="loading" />
    <template v-else>
      <ul v-if="shown.length" class="rows">
        <li v-for="q in shown" :key="q.name">
          <RecordRow :to="`/ask/${encodeURIComponent(q.name)}`" :title="`“${q.question}”`" :sub="sub(q)" :status="badge(q)" />
        </li>
      </ul>
      <StateBlock v-else kind="empty" icon="comment"
        :title="bucket === 'answer' ? t('Nothing to answer') : bucket === 'review' ? t('Nothing in review') : t('Nothing sent yet')"
        :message="bucket === 'answer' ? t('New questions from Nyaaya will appear here.') : ''" />
    </template>
  </main>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import BackButton from '../../components/BackButton.vue'
import RecordRow from '../../components/RecordRow.vue'
import StateBlock from '../../components/StateBlock.vue'
import { myQuestions } from '../../api'
import { dueBadge } from '../../lib/due'
import { t } from '../../i18n'

const router = useRouter()
const BUCKETS = [{ value: 'answer', label: 'To answer' }, { value: 'review', label: 'In review' }, { value: 'sent', label: 'Sent' }]
const rows = ref(null)
const bucket = ref('answer')
const error = ref('')
const count = (b) => (rows.value || []).filter((q) => q.bucket === b).length
const shown = computed(() => (rows.value || []).filter((q) => q.bucket === bucket.value))
function badge(q) {
  if (q.status === 'Needs Revision') return { label: t('Changes requested'), tone: 'bad' }
  if (q.status === 'Under Review') return { label: t('In review'), tone: 'neutral' }
  if (q.bucket === 'sent') return { label: t(q.status === 'Approved' ? 'Approved' : 'Sent'), tone: 'good' }
  return dueBadge(q.due_date, t) || { label: t(q.status === 'Draft Answer' ? 'Draft' : 'Assigned'), tone: 'info' }
}
const sub = (q) =>
  [q.topic, q.status === 'Needs Revision' && q.reviewer_name ? t('Changes requested by {0}', q.reviewer_name) : q.source && t('From {0}', q.source)]
    .filter(Boolean).join(' · ')

async function load() {
  error.value = ''
  try {
    rows.value = (await myQuestions()).questions
    if (!count('answer') && count('review')) bucket.value = 'review'
  } catch (e) {
    error.value = e.message
  }
}
const back = () => (window.history.state?.back ? router.back() : router.replace('/profile'))
onMounted(load)
</script>

<style scoped>
.ask { gap: 1.5rem; padding-bottom: 2rem; }
.chips { display: flex; flex-wrap: wrap; gap: 0.5rem; }
.chip { width: auto; min-height: 2.75rem; padding: 0.5rem 0.875rem; border: 1px solid var(--primary); border-radius: 999px; background: var(--background); color: var(--primary); font-family: var(--font-label); font-weight: 600; }
.chip[aria-pressed='true'] { background: var(--primary); color: var(--primary-foreground); }
.rows { list-style: none; margin: 0; padding: 0; }
.rows li + li { border-top: 1px solid var(--border); }
</style>
