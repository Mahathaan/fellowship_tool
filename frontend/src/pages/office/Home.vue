<!-- Desktop home. A State Manager or Coordinator sees their fellows' month; the
     central team gets its own dashboard (NationalHome). -->
<template>
  <NationalHome v-if="national" />
  <div v-else class="office-page">
    <div class="head">
      <div>
        <h1>{{ t(greeting, firstName) }}</h1>
        <p class="sub">{{ intro }}</p>
      </div>
      <div class="actions">
        <RouterLink v-if="isManager" to="/add" class="btn solid">{{ t('Add new record') }}</RouterLink>
        <button v-if="d" type="button" class="btn outline" @click="exportFellows">{{ t('Export') }}</button>
      </div>
    </div>

    <WhatsAppAsk />
    <OutboxNotice v-if="isManager" />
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
        <li class="lead"><b>{{ d.stats.waiting }}</b><span>{{ t('Waiting for you to validate') }}</span><RouterLink to="/office/validation">{{ t('View list') }} →</RouterLink></li>
      </ul>
      <p class="foot month">{{ t('Sessions, counselling and pre-litigation count this month; cases in court count all open cases.') }}</p>

      <div class="split">
        <section class="block">
          <div class="block-head"><h2 class="section-title">{{ t('Waiting for validation') }}</h2><RouterLink to="/office/validation">{{ t('Open queue') }}</RouterLink></div>
          <table v-if="d.queue.length" v-cards class="table">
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
          <table v-if="d.hearings.length" v-cards class="table">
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
          <table v-cards class="table">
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
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import StateBlock from '../../components/StateBlock.vue'
import OutboxNotice from '../../components/OutboxNotice.vue'
import WhatsAppAsk from '../../components/WhatsAppAsk.vue'
import NationalHome from './NationalHome.vue'
import { office } from '../../api'
import { DOCTYPE_SLUG } from '../../lib/records'
import { seen } from '../../lib/seen'
import { downloadCsv } from '../../lib/csv'
import { session } from '../../session'
import { t, fmt, day, tv } from '../../i18n'
import { attention } from '../../lib/alerts'

const user = session.user
const firstName = (user.full_name || '').split(' ')[0]
const isManager = user.role === 'State Manager'
const national = ['Central Team', 'Central Team IT', 'Project Manager'].includes(user.role)
const d = ref(null)
const error = ref('')
const SHORT = { awareness: 'Awareness', activity: 'Activity', counselling: 'Counselling', prelitigation: 'Pre-litigation', onboarding: 'Onboarding' }
const hour = new Date().getHours()
const greeting = hour < 12 ? 'Good morning, {0}' : hour < 17 ? 'Good afternoon, {0}' : 'Good evening, {0}'
const month = fmt(new Date(), { month: 'long', year: 'numeric' })
const intro = computed(() =>
  [tv(user.state), d.value ? t(d.value.fellows === 1 ? '1 fellow' : '{0} fellows', d.value.fellows) : '', month]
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
function exportFellows() {
  downloadCsv(`fellows-${new Date().toISOString().slice(0, 7)}.csv`,
    ['Fellow', 'District', 'Sessions', 'Counselling', 'Pre-litigation', 'Cases', 'Videos', 'Days since last record'],
    d.value.fellow_rows.map((f) => [f.full_name, f.district, f.sessions, f.counselling, f.prelitigation, f.cases, f.videos, f.days_quiet ?? '']))
}

async function load() {
  error.value = ''
  try {
    await seen('office', () => office('home'), (v) => { d.value = v })
  } catch (e) {
    error.value = e.message
  }
}
onMounted(() => national || load())
</script>

<style scoped src="./office.css"></style>
<style scoped>
.month { margin-top: -1.25rem; }
.banner { display: flex; align-items: center; justify-content: space-between; gap: 1rem; flex-wrap: wrap; padding: 1rem 1.25rem; border: 1px solid var(--primary); border-radius: 0.5rem; background: #e7f1f2; }
</style>
