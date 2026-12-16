<!-- Desktop home. A State Manager or Coordinator sees their fellows' month; the
     central team sees every state side by side. -->
<template>
  <div class="office-page">
    <div class="head">
      <div>
        <h1>{{ t(greeting, firstName) }}</h1>
        <p class="sub">{{ intro }}</p>
      </div>
      <div class="actions">
        <RouterLink v-if="isManager" to="/add" class="btn solid">{{ t('Add new record') }}</RouterLink>
        <button v-if="d && !d.national" type="button" class="btn outline" @click="exportFellows">{{ t('Export') }}</button>
        <RouterLink v-if="d?.national" to="/office/reports" class="btn outline">{{ t('Reports') }}</RouterLink>
      </div>
    </div>

    <StateBlock v-if="error" kind="error" :message="error" @retry="load" />
    <StateBlock v-else-if="!d" kind="loading" />

    <template v-if="d">
      <div v-if="attention.applications" class="banner">
        <strong>{{ attention.applications === 1 ? t('1 fellow application is waiting for you') : t('{0} fellow applications are waiting for you', attention.applications) }}</strong>
        <RouterLink to="/office/fellows/applications" class="btn solid">{{ t('Review applications') }}</RouterLink>
      </div>
      <ul class="cards">
        <li><b>{{ d.stats.sessions }}</b><span>{{ t('Awareness sessions') }}</span><RouterLink to="/office/records?kind=awareness">{{ t('View list') }} →</RouterLink></li>
        <li><b>{{ d.stats.counselling }}</b><span>{{ t('Counselling') }}</span><RouterLink to="/office/records?kind=counselling">{{ t('View list') }} →</RouterLink></li>
        <li><b>{{ d.stats.prelitigation }}</b><span>{{ t('Pre-litigation') }}</span><RouterLink to="/office/records?kind=prelitigation">{{ t('View list') }} →</RouterLink></li>
        <li><b>{{ d.stats.cases }}</b><span>{{ t('Cases in court') }}</span><RouterLink to="/office/records?kind=onboarding">{{ t('View list') }} →</RouterLink></li>
        <li v-if="d.national" class="lead"><b>{{ d.stats.questions_open }}</b><span>{{ t('Ask Nyaaya unanswered') }}</span><RouterLink to="/office/ask">{{ t('View list') }} →</RouterLink></li>
        <li v-else class="lead"><b>{{ d.stats.waiting }}</b><span>{{ t('Waiting for you to validate') }}</span><RouterLink to="/office/validation">{{ t('View list') }} →</RouterLink></li>
      </ul>
      <p class="foot month">{{ t('Sessions, counselling and pre-litigation count this month; cases in court count all open cases.') }}</p>

      <!-- State Manager / Coordinator -->
      <template v-if="!d.national">
        <div class="split">
          <section class="block">
            <div class="block-head"><h2 class="section-title">{{ t('Waiting for validation') }}</h2><RouterLink to="/office/validation">{{ t('Open queue') }}</RouterLink></div>
            <table v-if="d.queue.length" class="table">
              <thead><tr><th>{{ t('Record') }}</th><th>{{ t('Fellow') }}</th><th>{{ t('Waiting') }}</th></tr></thead>
              <tbody>
                <tr v-for="r in d.queue" :key="r.doctype + r.name" class="clickable" @click="$router.push(checkLink(r))">
                  <td><RouterLink :to="checkLink(r)">{{ r.title || r.name }}</RouterLink> · {{ t(SHORT[r.kind]) }}</td>
                  <td>{{ r.fellow_name }}</td>
                  <td>{{ waited(r) }}</td>
                </tr>
              </tbody>
            </table>
            <p v-else class="empty">{{ t('Nothing is waiting for you.') }}</p>
          </section>
          <section class="block">
            <div class="block-head"><h2 class="section-title">{{ t('Hearings this week') }}</h2><RouterLink to="/office/calendar">{{ t('Calendar') }}</RouterLink></div>
            <table v-if="d.hearings.length" class="table">
              <thead><tr><th>{{ t('Date') }}</th><th>{{ t('Case') }}</th></tr></thead>
              <tbody>
                <tr v-for="h in d.hearings" :key="h.doctype + h.name + h.date">
                  <td class="strong">{{ fmt(day(h.date), { weekday: 'short', day: 'numeric' }) }}</td>
                  <td>{{ [h.case_title || h.case_number, h.court].filter(Boolean).join(' · ') }}</td>
                </tr>
              </tbody>
            </table>
            <p v-else class="empty">{{ t('No hearings in the next 7 days.') }}</p>
          </section>
        </div>

        <section class="block">
          <div class="block-head"><h2 class="section-title">{{ t('Fellows this month') }}</h2><RouterLink to="/office/fellows">{{ t('All fellows') }}</RouterLink></div>
          <div class="scroll">
            <table class="table">
              <thead><tr><th>{{ t('Fellow') }}</th><th>{{ t('District') }}</th><th>{{ t('Sessions') }}</th><th>{{ t('Counselling') }}</th><th>{{ t('Pre-lit.') }}</th><th>{{ t('Cases') }}</th><th>{{ t('Videos') }}</th><th>{{ t('Last active') }}</th></tr></thead>
              <tbody>
                <tr v-for="f in d.fellow_rows" :key="f.user">
                  <td class="strong">{{ f.full_name }}</td><td>{{ tv(f.district) }}</td><td>{{ f.sessions }}</td><td>{{ f.counselling }}</td>
                  <td>{{ f.prelitigation }}</td><td>{{ f.cases }}</td><td>{{ t('{0} of {1}', f.videos, 4) }}</td>
                  <td><span v-if="f.inactive" class="tag bad">{{ ago(f) }}</span><template v-else>{{ ago(f) }}</template></td>
                </tr>
              </tbody>
            </table>
          </div>
          <p v-if="!d.fellow_rows.length" class="empty">{{ t('No fellows are assigned to you yet.') }}</p>
        </section>
      </template>

      <!-- Central team -->
      <template v-else>
        <section class="block">
          <h2 class="section-title">{{ t('By state · this month') }}</h2>
          <div class="scroll">
            <table class="table">
              <thead><tr><th>{{ t('State') }}</th><th>{{ t('Fellows') }}</th><th>{{ t('Sessions') }}</th><th>{{ t('Counselling') }}</th><th>{{ t('Pre-lit.') }}</th><th>{{ t('Cases') }}</th><th>{{ t('Validation') }}</th><th>{{ t('State manager') }}</th></tr></thead>
              <tbody>
                <tr v-for="s in d.by_state" :key="s.state">
                  <td class="strong">{{ tv(s.state) }}</td><td>{{ s.fellows }}</td><td>{{ s.sessions }}</td><td>{{ s.counselling }}</td><td>{{ s.prelitigation }}</td><td>{{ s.cases }}</td>
                  <td><span v-if="s.waiting" class="tag warn">{{ t('{0} waiting', s.waiting) }}</span><template v-else>{{ t('All validated') }}</template></td>
                  <td>{{ s.managers.length > 1 ? t('{0} managers', s.managers.length) : s.managers[0] || '—' }}</td>
                </tr>
              </tbody>
            </table>
          </div>
        </section>
        <div class="split">
          <section class="block">
            <div class="block-head"><h2 class="section-title">{{ t('Ask Nyaaya') }}</h2><RouterLink to="/office/ask">{{ t('Manage') }}</RouterLink></div>
            <table v-if="d.questions.length" class="table">
              <thead><tr><th>{{ t('Question') }}</th><th>{{ t('Status') }}</th></tr></thead>
              <tbody>
                <tr v-for="q in d.questions" :key="q.name">
                  <td class="strong">“{{ q.question }}”</td>
                  <td><span class="tag" :class="due(q).tone">{{ due(q).label }}</span></td>
                </tr>
              </tbody>
            </table>
            <p v-else class="empty">{{ t('No open questions.') }}</p>
          </section>
          <section class="block">
            <div class="block-head"><h2 class="section-title">{{ t('Videos this month') }}</h2><RouterLink to="/office/videos">{{ t('Pipeline') }}</RouterLink></div>
            <table class="table">
              <thead><tr><th>{{ t('Stage') }}</th><th>{{ t('Videos') }}</th></tr></thead>
              <tbody><tr v-for="v in d.videos" :key="v.status"><td class="strong">{{ t(v.label) }}</td><td>{{ v.count }}</td></tr></tbody>
            </table>
          </section>
        </div>
      </template>
    </template>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import StateBlock from '../../components/StateBlock.vue'
import { office } from '../../api'
import { DOCTYPE_SLUG } from '../../lib/records'
import { downloadCsv } from '../../lib/csv'
import { session } from '../../session'
import { t, fmt, day, tv } from '../../i18n'
import { attention } from '../../lib/alerts'

const user = session.user
const firstName = (user.full_name || '').split(' ')[0]
const isManager = user.role === 'State Manager'
const d = ref(null)
const error = ref('')
const SHORT = { awareness: 'Awareness', activity: 'Activity', counselling: 'Counselling', prelitigation: 'Pre-litigation', onboarding: 'Onboarding' }
const hour = new Date().getHours()
const greeting = hour < 12 ? 'Good morning, {0}' : hour < 17 ? 'Good afternoon, {0}' : 'Good evening, {0}'
const month = fmt(new Date(), { month: 'long', year: 'numeric' })
const intro = computed(() =>
  [d.value?.national ? t('All states') : tv(user.state), d.value ? t(d.value.fellows === 1 ? '1 fellow' : '{0} fellows', d.value.fellows) : '', month]
    .filter(Boolean).join(' · '),
)

const checkLink = (r) => `/office/validate/${DOCTYPE_SLUG[r.doctype]}/${encodeURIComponent(r.name)}`
const daysSince = (s) => Math.max(0, Math.floor((Date.now() - new Date(String(s).replace(' ', 'T'))) / 864e5))
const waited = (r) => {
  const n = daysSince(r.waiting_since || r.creation)
  return n === 0 ? t('Today') : t(n === 1 ? '1 day' : '{0} days', n)
}
const ago = (f) =>
  f.days_quiet === null ? t('Never') : f.days_quiet === 0 ? t('Today') : f.days_quiet === 1 ? t('Yesterday') : t('{0} days ago', f.days_quiet)
function due(q) {
  if (q.status === 'Under Review') return { label: t('In review'), tone: 'info' }
  if (q.status === 'Needs Revision') return { label: t('Changes asked'), tone: 'bad' }
  if (!q.due_date) return { label: t('Assigned'), tone: 'info' }
  const n = Math.round((day(q.due_date) - day(new Date().toLocaleDateString('en-CA'))) / 864e5)
  if (n < 0) return { label: t(n === -1 ? 'Overdue 1 day' : 'Overdue {0} days', -n), tone: 'bad' }
  if (n === 0) return { label: t('Due today'), tone: 'warn' }
  return { label: t('Due {0}', fmt(day(q.due_date), { day: 'numeric', month: 'short' })), tone: 'info' }
}

function exportFellows() {
  downloadCsv(`fellows-${new Date().toISOString().slice(0, 7)}.csv`,
    ['Fellow', 'District', 'Sessions', 'Counselling', 'Pre-litigation', 'Cases', 'Videos', 'Days since last record'],
    d.value.fellow_rows.map((f) => [f.full_name, f.district, f.sessions, f.counselling, f.prelitigation, f.cases, f.videos, f.days_quiet ?? '']))
}

async function load() {
  error.value = ''
  try {
    d.value = await office('home')
  } catch (e) {
    error.value = e.message
  }
}
onMounted(load)
</script>

<style scoped src="./office.css"></style>
<style scoped>
.month { margin-top: -1.25rem; }
.banner { display: flex; align-items: center; justify-content: space-between; gap: 1rem; flex-wrap: wrap; padding: 1rem 1.25rem; border: 1px solid var(--primary); border-radius: 0.5rem; background: #e7f1f2; }
</style>
