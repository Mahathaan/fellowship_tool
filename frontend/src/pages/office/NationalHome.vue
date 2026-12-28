<!-- The central team's home: one state or all of them, for a period, with what
     needs a nudge first and every number opening the records behind it. -->
<template>
  <div class="office-page national">
    <div class="head">
      <div>
        <h1>{{ t(greeting, firstName) }}</h1>
        <p class="sub">{{ intro }}</p>
      </div>
      <div class="actions">
        <div class="period" role="group" :aria-label="t('Period')">
          <button v-for="p in PERIODS" :key="p.value" type="button" :aria-pressed="q.period === p.value" @click="setPeriod(p.value)">{{ t(p.label) }}</button>
        </div>
        <select class="period-select" :value="q.period" :aria-label="t('Period')" @change="setPeriod($event.target.value)">
          <option v-for="p in PERIODS" :key="p.value" :value="p.value">{{ t(p.label) }}</option>
        </select>
        <RouterLink to="/office/reports" class="btn outline">{{ t('Reports') }}</RouterLink>
      </div>
    </div>

    <WhatsAppAsk />

    <div v-if="q.period === 'custom'" class="dates">
      <label>{{ t('From') }} <input type="date" :value="q.from" @change="setDates($event.target.value, q.to)" /></label>
      <label>{{ t('To') }} <input type="date" :value="q.to" @change="setDates(q.from, $event.target.value)" /></label>
    </div>

    <div class="scope">
      <div class="chips" role="group" :aria-label="t('State')">
        <button type="button" class="pill" :aria-pressed="!q.state" @click="setState('')">
          {{ t('All states') }} <small>{{ totalFellows }}</small>
        </button>
        <button v-for="s in d?.states || []" :key="s.state" type="button" class="pill" :aria-pressed="q.state === s.state" @click="setState(s.state)">
          {{ tv(s.state) }} <small>{{ s.fellows }}</small>
        </button>
      </div>
      <div v-if="q.state && d?.districts.length" class="chips districts" role="group" :aria-label="t('District')">
        <span class="label">{{ t('District') }}</span>
        <button type="button" class="chip" :aria-pressed="!q.district" @click="setDistrict('')">{{ t('All districts') }}</button>
        <button v-for="name in d.districts" :key="name" type="button" class="chip" :aria-pressed="q.district === districtKey(name)" @click="setDistrict(districtKey(name))">{{ tv(name) }}</button>
      </div>
    </div>

    <StateBlock v-if="error" kind="error" :message="error" @retry="load" />
    <StateBlock v-else-if="!d" kind="loading" />

    <template v-if="d">
      <section class="block" :aria-busy="loading">
        <h2 class="section-title">{{ t('Needs attention') }}</h2>
        <ul v-if="attentionItems.length" class="attention">
          <li v-for="a in attentionItems" :key="a.key">
            <RouterLink :to="a.to">
              <b :class="a.tone">{{ a.total }}</b>
              <span class="what">{{ a.text }}</span>
              <span v-if="a.detail" class="detail">{{ a.detail }}</span>
            </RouterLink>
          </li>
        </ul>
        <p v-else class="empty">{{ t('Nothing needs attention right now.') }}</p>
      </section>

      <section class="block">
        <h2 class="section-title">{{ t('Numbers for {0}', periodLabel) }}</h2>
        <ul class="kpis">
          <li v-for="k in kpis" :key="k.key">
            <RouterLink :to="k.to">
              <b>{{ k.value }}</b>
              <span>{{ k.label }}</span>
              <small v-if="k.note" :class="k.tone">{{ k.note }}</small>
              <svg class="open" viewBox="0 0 24 24" width="18" height="18" aria-hidden="true"><path d="M7 17 17 7M8 7h9v9" /></svg>
            </RouterLink>
          </li>
        </ul>
        <p class="foot">{{ t('Click a number to open the records behind it.') }}</p>
      </section>

      <div class="split even">
        <section class="block card">
          <h2 class="section-title">{{ t('Where clients are now') }}</h2>
          <ul class="bars">
            <li v-for="j in d.journey" :key="j.layer">
              <span>{{ tv(j.layer) }}</span>
              <i><em :style="{ width: share(j.count, journeyMax) }"></em></i>
              <strong>{{ j.count }}</strong>
            </li>
          </ul>
          <p class="foot">{{ t('{0} clients, each counted once at their current step', d.reach.clients) }}</p>
        </section>

        <section class="block card">
          <h2 class="section-title">{{ t('Who we reach') }}</h2>
          <ul class="reach">
            <li v-for="r in reach" :key="r.label">
              <div><span>{{ r.label }}</span><small>{{ r.note }}</small></div>
              <i><em :style="{ width: share(r.n, r.of) }"></em></i>
            </li>
          </ul>
          <p v-if="d.reach.clients && d.reach.social_missing === d.reach.clients" class="callout warn">{{ t('SC / ST / EWS is not filled in for any client yet.') }}</p>
          <p v-else-if="d.reach.social_missing" class="callout warn">{{ t('SC / ST / EWS is missing for {0} of {1} clients.', d.reach.social_missing, d.reach.clients) }}</p>
        </section>
      </div>

      <section class="block card">
        <h2 class="section-title">{{ t('Month by month') }}</h2>
        <p class="legend"><span class="key a"></span>{{ t('Sessions') }} <span class="key b"></span>{{ t('Counselling') }}</p>
        <ul class="trend">
          <li v-for="m in d.trend" :key="m.month">
            <div class="cols">
              <em class="a" :style="{ height: share(m.sessions, trendMax) }" :title="t('{0} sessions', m.sessions)"></em>
              <em class="b" :style="{ height: share(m.counselling, trendMax) }" :title="t('{0} counselling', m.counselling)"></em>
            </div>
            <span>{{ fmt(day(m.month), { month: 'short' }) }}</span>
          </li>
        </ul>
      </section>

      <section v-if="!q.state" class="block">
        <div class="block-head"><h2 class="section-title">{{ t('States side by side') }}</h2><button type="button" class="link" @click="exportStates">{{ t('Export') }}</button></div>
        <ul class="state-cards">
          <li v-for="s in d.by_state" :key="s.state">
            <button type="button" @click="setState(s.state)">
              <strong>{{ tv(s.state) }} <span v-if="s.waiting" class="tag warn">{{ t('{0} waiting', s.waiting) }}</span></strong>
              <small>{{ t('Fellows active') }}: {{ t('{0} of {1}', s.active, s.fellows) }}</small>
              <small>{{ t('People reached') }} {{ s.reached }} · {{ t('Sessions') }} {{ s.sessions }} · {{ t('Clients') }} {{ s.clients }}</small>
            </button>
          </li>
        </ul>
        <div class="scroll states-table">
          <table class="table">
            <thead><tr><th>{{ t('State') }}</th><th>{{ t('Fellows active') }}</th><th>{{ t('People reached') }}</th><th>{{ t('Sessions') }}</th><th>{{ t('Clients') }}</th><th>{{ t('Cases') }}</th><th>{{ t('Waiting validation') }}</th><th>{{ t('Last record') }}</th><th>{{ t('State manager') }}</th></tr></thead>
            <tbody>
              <tr v-for="s in d.by_state" :key="s.state" class="clickable" @click="setState(s.state)">
                <td class="strong"><button type="button" class="link" @click.stop="setState(s.state)">{{ tv(s.state) }}</button></td>
                <td>{{ t('{0} of {1}', s.active, s.fellows) }}</td><td>{{ s.reached }}</td><td>{{ s.sessions }}</td><td>{{ s.clients }}</td><td>{{ s.cases }}</td>
                <td><span v-if="s.waiting" class="tag warn">{{ t('{0} waiting', s.waiting) }}</span><template v-else>{{ t('All validated') }}</template></td>
                <td>{{ s.last_record ? fmt(day(s.last_record), { day: 'numeric', month: 'short' }) : t('Never') }}</td>
                <td>{{ s.managers.length > 1 ? t('{0} managers', s.managers.length) : s.managers[0] || '—' }}</td>
              </tr>
            </tbody>
          </table>
        </div>
      </section>

      <section v-else class="block">
        <div class="block-head"><h2 class="section-title">{{ t('Fellows in {0}', tv(q.state)) }}</h2><button type="button" class="link" @click="exportFellows">{{ t('Export') }}</button></div>
        <div v-if="d.fellow_rows.length" class="scroll">
          <table class="table">
            <thead><tr><th>{{ t('Fellow') }}</th><th>{{ t('District') }}</th><th>{{ t('Sessions') }}</th><th>{{ t('People reached') }}</th><th>{{ t('Counselling') }}</th><th>{{ t('Clients') }}</th><th>{{ t('Waiting') }}</th><th>{{ t('Last record') }}</th></tr></thead>
            <tbody>
              <tr v-for="f in d.fellow_rows" :key="f.user">
                <td class="strong">{{ f.full_name }}</td><td>{{ tv(f.district) }}</td><td>{{ f.sessions }}</td><td>{{ f.reached }}</td><td>{{ f.counselling }}</td><td>{{ f.clients }}</td>
                <td><span v-if="f.waiting" class="tag warn">{{ t('{0} waiting', f.waiting) }}</span><template v-else>{{ t('All validated') }}</template></td>
                <td><span v-if="quiet(f)" class="tag bad">{{ ago(f) }}</span><template v-else>{{ ago(f) }}</template></td>
              </tr>
            </tbody>
          </table>
        </div>
        <p v-else class="empty">{{ t('No fellows here yet.') }}</p>
      </section>

      <div class="split even">
        <section class="block card">
          <div class="block-head"><h2 class="section-title">{{ t('Systemic issues fellows raised') }}</h2><RouterLink v-if="d.issues.total" to="/office/issues">{{ t('All {0}', d.issues.total) }}</RouterLink></div>
          <ul v-if="d.issues.latest.length" class="quotes">
            <li v-for="i in d.issues.latest" :key="i.name">
              <q>{{ i.systemic_issues }}</q>
              <small>{{ [tv(i.state), tv(i.district), i.session_date && fmt(day(i.session_date), { day: 'numeric', month: 'short' })].filter(Boolean).join(' · ') }}</small>
            </li>
          </ul>
          <p v-else class="empty">{{ t('No systemic issues recorded in this period.') }}</p>
        </section>

        <section class="block card">
          <h2 class="section-title">{{ t('Ask Nyaaya and videos') }}</h2>
          <dl class="counts">
            <div><dt><RouterLink to="/office/ask">{{ t('Questions waiting for an answer') }}</RouterLink></dt><dd>{{ d.ask.open }}</dd></div>
            <div><dt>{{ t('Answers past their due date') }}</dt><dd :class="{ bad: d.ask.overdue }">{{ d.ask.overdue }}</dd></div>
            <div><dt>{{ t('Answers in legal review') }}</dt><dd>{{ d.ask.review }}</dd></div>
            <div><dt><RouterLink to="/office/videos">{{ t('Videos with the editor') }}</RouterLink></dt><dd>{{ d.videos.with_editor }}</dd></div>
            <div><dt>{{ t('Videos published') }}</dt><dd>{{ d.videos.published }}</dd></div>
          </dl>
        </section>
      </div>
    </template>
  </div>
</template>

<script setup>
import { ref, computed, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import StateBlock from '../../components/StateBlock.vue'
import WhatsAppAsk from '../../components/WhatsAppAsk.vue'
import { office } from '../../api'
import { seen } from '../../lib/seen'
import { downloadCsv } from '../../lib/csv'
import { attention } from '../../lib/alerts'
import { session } from '../../session'
import { t, tv, fmt, day } from '../../i18n'

const PERIODS = [
  { value: 'month', label: 'This month' },
  { value: 'quarter', label: 'Last 3 months' },
  { value: 'year', label: 'This year' },
  { value: 'custom', label: 'Pick dates' },
]
const QUIET_DAYS = 10
const SMALL_BASE = 10

const route = useRoute()
const router = useRouter()
const firstName = (session.user.full_name || '').split(' ')[0]
const hour = new Date().getHours()
const greeting = hour < 12 ? 'Good morning, {0}' : hour < 17 ? 'Good afternoon, {0}' : 'Good evening, {0}'

const d = ref(null)
const error = ref('')
const loading = ref(false)

// The choice lives in the address, so Back and a shared link keep it.
const q = computed(() => ({
  state: route.query.state || '',
  district: route.query.district || '',
  period: PERIODS.some((p) => p.value === route.query.period) ? route.query.period : 'month',
  from: route.query.from || '',
  to: route.query.to || '',
}))
const go = (patch) => router.replace({ query: Object.fromEntries(Object.entries({ ...route.query, ...patch }).filter(([, v]) => v)) })
const setState = (state) => go({ state, district: '' })
const setDistrict = (district) => go({ district })
const setPeriod = (period) => go({ period: period === 'month' ? '' : period })
const setDates = (from, to) => go({ from, to })
const districtKey = (name) => `${q.value.state}-${name}`

const totalFellows = computed(() => (d.value?.states || []).reduce((n, s) => n + s.fellows, 0))
const periodLabel = computed(() => {
  if (!d.value) return ''
  const p = d.value.period
  if (q.value.period === 'month') return fmt(day(p.start), { month: 'long', year: 'numeric' })
  return `${fmt(day(p.start), { day: 'numeric', month: 'short' })} – ${fmt(day(p.end), { day: 'numeric', month: 'short', year: 'numeric' })}`
})
const intro = computed(() => {
  const where = q.value.state ? [tv(q.value.state), q.value.district && tv(q.value.district.slice(q.value.state.length + 1))] : [t('All states')]
  const fellows = d.value?.kpis.fellows.total
  return [...where, fellows != null && t(fellows === 1 ? '1 fellow' : '{0} fellows', fellows), periodLabel.value].filter(Boolean).join(' · ')
})

const pct = (n, of) => (of ? Math.round((n / of) * 100) : 0)
const share = (n, max) => `${max ? Math.max(n ? 2 : 0, Math.round((n / max) * 100)) : 0}%`
const sinceLabel = computed(() => (q.value.period === 'month' ? t('last month') : t('the period before')))
function change(k) {
  if (k.previous === k.value) return { note: t('Same as {0}', sinceLabel.value), tone: '' }
  if (!k.previous) return { note: t('None in {0}', sinceLabel.value), tone: '' }
  const up = k.value > k.previous
  const tone = up ? 'good' : 'bad'
  // A percentage on a small base reads as noise ("↑ 1250%"); say the difference instead.
  if (k.previous < SMALL_BASE) return { note: t(up ? '↑ {0} on {1}' : '↓ {0} on {1}', Math.abs(k.value - k.previous), sinceLabel.value), tone }
  return { note: t(up ? '↑ {0}% on {1}' : '↓ {0}% on {1}', Math.abs(pct(k.value - k.previous, k.previous)), sinceLabel.value), tone }
}

const kpis = computed(() => {
  const k = d.value.kpis
  return [
    { key: 'reached', value: k.reached.value, label: t('People reached in sessions'), to: '/office/records?kind=awareness', ...change(k.reached) },
    { key: 'sessions', value: k.sessions.value, label: t('Sessions held'), to: '/office/records?kind=awareness', ...change(k.sessions) },
    { key: 'clients', value: k.clients.value, label: t('Clients helped'), to: '/office/records', note: t('{0} new in this period', k.clients.new), tone: '' },
    { key: 'counselling', value: k.counselling.value, label: t('Counselling sessions'), to: '/office/records?kind=counselling', ...change(k.counselling) },
    { key: 'prelitigation', value: k.prelitigation.value, label: t('Pre-litigation requests'), to: '/office/records?kind=prelitigation', note: k.prelitigation.waiting ? t('{0} waiting for approval', k.prelitigation.waiting) : '', tone: '' },
    { key: 'cases', value: k.cases.value, label: t('Cases in court'), to: '/office/records?kind=onboarding', note: k.cases.hearings ? t('{0} hearings this week', k.cases.hearings) : '', tone: '' },
    { key: 'fellows', value: t('{0} of {1}', k.fellows.value, k.fellows.total), label: t('Fellows active'), to: '/office/fellows', note: t('A record in the last {0} days', QUIET_DAYS), tone: '' },
    { key: 'validated', value: `${pct(k.validated.value, k.validated.total)}%`, label: t('Records validated'), to: '/office/records', note: t('{0} of {1} records', k.validated.value, k.validated.total), tone: k.validated.value < k.validated.total ? 'warn' : '' },
  ]
})

const attentionItems = computed(() => {
  const a = d.value.attention
  return [
    { key: 'waiting', total: a.waiting.total, tone: 'warn', to: '/office/records', text: t('records waiting more than 7 days to be validated'), detail: q.value.state ? '' : a.waiting.by_state.map(([s, n]) => `${tv(s)} ${n}`).join(' · ') },
    { key: 'quiet', total: a.quiet.total, tone: 'bad', to: '/office/fellows', text: t('fellows with no record in 10 days'), detail: a.quiet.names.join(', ') },
    { key: 'overdue', total: a.overdue.total, tone: 'bad', to: '/office/ask', text: t('Ask Nyaaya answers past their due date'), detail: '' },
    { key: 'hearings', total: a.hearings.total, tone: '', to: '/office/calendar', text: t('hearings in the next 7 days'), detail: '' },
    { key: 'late', total: attention.overdue_total, tone: 'bad', to: '/office/hearings-due', text: t('hearings passed with no case update'), detail: '' },
  ].filter((x) => x.total)
})

const journeyMax = computed(() => Math.max(...d.value.journey.map((j) => j.count), 1))
const trendMax = computed(() => Math.max(...d.value.trend.flatMap((m) => [m.sessions, m.counselling]), 1))
const reach = computed(() => {
  const r = d.value.reach
  return [
    { label: t('Women'), n: r.women, of: r.clients, note: t('{0}% · {1} of {2} clients', pct(r.women, r.clients), r.women, r.clients) },
    { label: t('Reached through a partner'), n: r.partner, of: r.clients, note: t('{0}% · {1} of {2} clients', pct(r.partner, r.clients), r.partner, r.clients) },
    { label: t('Persons with disability'), n: r.disability, of: r.counselled, note: t('{0}% · {1} of {2} counselled', pct(r.disability, r.counselled), r.disability, r.counselled) },
  ]
})

const quiet = (f) => f.days_quiet === null || f.days_quiet >= QUIET_DAYS
const ago = (f) => (f.days_quiet === null ? t('Never') : f.days_quiet === 0 ? t('Today') : f.days_quiet === 1 ? t('Yesterday') : t('{0} days ago', f.days_quiet))

function exportStates() {
  downloadCsv(`states-${d.value.period.start}.csv`,
    ['State', 'Fellows', 'Active', 'People reached', 'Sessions', 'Clients', 'Cases', 'Waiting validation'],
    d.value.by_state.map((s) => [s.state, s.fellows, s.active, s.reached, s.sessions, s.clients, s.cases, s.waiting]))
}
function exportFellows() {
  downloadCsv(`fellows-${q.value.state}-${d.value.period.start}.csv`,
    ['Fellow', 'District', 'Sessions', 'People reached', 'Counselling', 'Clients', 'Waiting', 'Days since last record'],
    d.value.fellow_rows.map((f) => [f.full_name, f.district, f.sessions, f.reached, f.counselling, f.clients, f.waiting, f.days_quiet ?? '']))
}

let ticket = 0
async function load() {
  if (q.value.period === 'custom' && !(q.value.from && q.value.to)) return
  const mine = ++ticket
  error.value = ''
  loading.value = true
  try {
    const args = {
      state: q.value.state || null,
      district: q.value.district || null,
      period: q.value.period,
      from_date: q.value.from || null,
      to_date: q.value.to || null,
    }
    // A slower answer to an earlier choice must not overwrite the current one.
    await seen(`national:${Object.values(args).join(':')}`, () => office('national', args), (v) => { if (mine === ticket) d.value = v })
  } catch (e) {
    if (mine === ticket) error.value = e.message
  } finally {
    if (mine === ticket) loading.value = false
  }
}
watch(() => [q.value.state, q.value.district, q.value.period, q.value.from, q.value.to].join('|'), load, { immediate: true })
</script>

<style scoped src="./office.css"></style>
<style scoped>
.national { max-width: 72rem; }
.national > .block[aria-busy='true'], .national [aria-busy='true'] { opacity: 0.6; }
.actions { align-items: center; flex-wrap: wrap; }
.period { display: flex; gap: 0.25rem; padding: 0.25rem; border: 1px solid var(--border); border-radius: 0.5rem; }
.period button { width: auto; min-height: 2.5rem; padding: 0 0.875rem; border: 0; border-radius: 0.375rem; background: none; color: var(--muted-foreground); font-weight: 600; }
.period button[aria-pressed='true'] { background: #e7f1f2; color: var(--primary); }
.period-select { display: none; }
.dates { display: flex; gap: 1rem; flex-wrap: wrap; margin-top: -1rem; }
.dates label { display: flex; align-items: center; gap: 0.5rem; font-weight: 600; }
.dates input { width: auto; min-height: 2.75rem; padding: 0 0.75rem; border: 1px solid var(--input); border-radius: 0.5rem; font: inherit; }
.scope { display: flex; flex-direction: column; gap: 0.75rem; margin-top: -0.75rem; }
.chips { display: flex; gap: 0.625rem; overflow-x: auto; padding-bottom: 2px; scrollbar-width: none; }
.chips .label { align-self: center; color: var(--muted-foreground); font-size: 0.875rem; font-weight: 600; }
.pill { flex: none; width: auto; min-height: 2.75rem; padding: 0 1rem; border: 1px solid var(--border); border-radius: 999px; background: var(--background); color: var(--foreground); font-weight: 600; white-space: nowrap; }
.pill small { margin-left: 0.375rem; color: var(--muted-foreground); font-weight: 400; }
.pill[aria-pressed='true'] { background: var(--primary); border-color: var(--primary); color: var(--primary-foreground); }
.pill[aria-pressed='true'] small { color: #cfe5e8; }
.districts .chip { flex: none; min-height: 2.25rem; padding: 0 0.75rem; font-size: 0.875rem; white-space: nowrap; }
.attention { list-style: none; margin: 0; padding: 0; display: grid; grid-template-columns: repeat(auto-fit, minmax(14rem, 1fr)); gap: 1rem; }
.attention a { height: 100%; display: flex; flex-direction: column; gap: 0.25rem; padding: 1rem 1.125rem; border: 1px solid var(--border); border-radius: 0.5rem; color: var(--foreground); text-decoration: none; }
.attention a:hover { border-color: var(--primary); }
.attention b { font-family: var(--font-serif); font-size: 1.5rem; line-height: 1.2; }
.attention .detail { color: var(--muted-foreground); font-size: 0.875rem; }
.warn { color: var(--warning); }
.bad { color: var(--danger); }
.good { color: var(--success); }
.kpis { list-style: none; margin: 0; padding: 0; display: grid; grid-template-columns: repeat(4, 1fr); gap: 1rem; }
.kpis a { position: relative; height: 100%; display: flex; flex-direction: column; gap: 2px; padding: 1.125rem 1.25rem; border: 1px solid var(--border); border-radius: 0.5rem; color: var(--foreground); text-decoration: none; }
.kpis a:hover { border-color: var(--primary); }
.kpis b { font-family: var(--font-serif); font-size: 1.75rem; line-height: 1.25; }
.kpis span { color: var(--muted-foreground); }
.kpis small { font-size: 0.8125rem; font-weight: 600; color: var(--muted-foreground); }
.kpis small.good { color: var(--success); }
.kpis small.bad { color: var(--danger); }
.kpis small.warn { color: var(--warning); }
.kpis .open { position: absolute; top: 1.125rem; right: 1rem; fill: none; stroke: var(--primary); stroke-width: 2; stroke-linecap: round; stroke-linejoin: round; }
.split.even { grid-template-columns: 1fr 1fr; gap: 1.5rem; align-items: stretch; }
.card { padding: 1.5rem; border: 1px solid var(--border); border-radius: 0.5rem; }
.bars, .reach, .trend, .quotes { list-style: none; margin: 0; padding: 0; }
.bars { display: flex; flex-direction: column; gap: 0.75rem; }
.bars li { display: grid; grid-template-columns: 7.5rem 1fr 2rem; align-items: center; gap: 0.75rem; }
.bars strong { text-align: right; }
i { display: block; height: 0.625rem; border-radius: 4px; background: var(--muted); overflow: hidden; }
i em { display: block; height: 100%; border-radius: 4px; background: var(--primary); }
.reach { display: flex; flex-direction: column; gap: 1rem; }
.reach div { display: flex; justify-content: space-between; gap: 1rem; margin-bottom: 0.375rem; }
.reach small { color: var(--muted-foreground); font-size: 0.875rem; white-space: nowrap; }
.callout.warn { margin: 0; padding: 0.625rem 0.75rem; border-radius: 0.375rem; background: #f6efe3; font-size: 0.875rem; }
.legend { display: flex; align-items: center; gap: 0.5rem; color: var(--muted-foreground); font-size: 0.875rem; }
.key { width: 0.625rem; height: 0.625rem; border-radius: 2px; }
.key.b { margin-left: 0.75rem; }
.key.a, .cols .a { background: var(--primary); }
.key.b, .cols .b { background: var(--input); }
.trend { display: flex; justify-content: space-between; gap: 1rem; height: 9rem; }
.trend li { flex: 1; display: flex; flex-direction: column; align-items: center; gap: 0.5rem; }
.cols { flex: 1; display: flex; align-items: flex-end; gap: 4px; }
.cols em { display: block; width: 1.25rem; border-radius: 3px 3px 0 0; }
.trend span { color: var(--muted-foreground); font-size: 0.875rem; }
.link { width: auto; min-height: 0; padding: 0; border: 0; background: none; color: var(--primary); font-weight: 600; text-decoration: underline; text-underline-offset: 3px; }
.quotes { display: flex; flex-direction: column; gap: 1rem; }
.quotes li { display: flex; flex-direction: column; gap: 0.25rem; padding-left: 0.875rem; border-left: 3px solid var(--border); }
.quotes small { color: var(--muted-foreground); font-size: 0.8125rem; }
.counts { margin: 0; }
.state-cards { display: none; list-style: none; margin: 0; padding: 0; flex-direction: column; gap: 0.5rem; }
.state-cards button { width: 100%; display: flex; flex-direction: column; align-items: flex-start; gap: 0.25rem; padding: 0.875rem 1rem; border: 1px solid var(--border); border-radius: 0.5rem; background: var(--background); color: var(--foreground); text-align: left; font-weight: 400; }
.state-cards strong { display: flex; align-items: center; gap: 0.5rem; font-size: 1.0625rem; }
.state-cards small { color: var(--muted-foreground); font-size: 0.875rem; }
.counts div { display: flex; justify-content: space-between; gap: 1rem; padding: 0.625rem 0; border-bottom: 1px solid var(--border); }
.counts dd { margin: 0; font-weight: 600; }
.counts dt a { color: var(--primary); }
@media (max-width: 1023px) {
  .kpis { grid-template-columns: 1fr 1fr; gap: 0.75rem; }
  .split.even { grid-template-columns: 1fr; }
  .period { display: none; }
  .period-select { display: block; width: auto; flex: 1; min-height: 3rem; padding: 0 0.875rem; border: 1px solid var(--input); border-radius: 0.5rem; background: var(--background); font: inherit; font-weight: 600; }
  .actions { width: 100%; }
  .attention { grid-template-columns: 1fr; gap: 0; border: 1px solid var(--border); border-radius: 0.5rem; overflow: hidden; }
  .attention li + li a { border-top: 1px solid var(--border); }
  .attention a { flex-direction: row; flex-wrap: wrap; align-items: baseline; column-gap: 0.75rem; border: 0; border-radius: 0; }
  .attention .detail { flex-basis: 100%; padding-left: 0; }
  .card { padding: 1.125rem; }
  .state-cards { display: flex; }
  .states-table { display: none; }
}
</style>
