<!-- Everything with a date: sessions, hearings, counselling, follow-ups, deadlines.
     A month to see the shape of the weeks, an agenda to read what comes next. -->
<template>
  <main class="screen cal">
    <h1>{{ t('Calendar') }}</h1>

    <div class="switch" role="tablist" :aria-label="t('View')">
      <button v-for="v in VIEWS" :key="v" type="button" role="tab" :aria-selected="view === v" @click="setView(v)">
        {{ t(v === 'month' ? 'Month' : 'Agenda') }}
      </button>
    </div>

    <template v-if="view === 'month'">
      <div class="month-nav">
        <button type="button" class="link step" @click="shift(-1)">
          <Icon name="left" :size="16" />{{ fmt(addMonths(month, -1), { month: 'long' }) }}
        </button>
        <h2 aria-live="polite">{{ fmt(month, { month: 'long', year: 'numeric' }) }}</h2>
        <button type="button" class="link step" @click="shift(1)">
          {{ fmt(addMonths(month, 1), { month: 'long' }) }}<Icon name="chevron" :size="16" />
        </button>
      </div>

      <div class="grid" role="grid" :aria-label="fmt(month, { month: 'long', year: 'numeric' })">
        <span v-for="w in weekdays" :key="w" class="wd" aria-hidden="true">{{ w }}</span>
        <span v-for="n in lead" :key="'x' + n" aria-hidden="true"></span>
        <button v-for="d in days" :key="d.iso" type="button" class="day"
          :class="{ today: d.iso === todayIso, picked: d.iso === picked }" :aria-pressed="d.iso === picked"
          :aria-label="dayLabel(d)" @click="picked = d.iso">
          <span class="num">{{ d.n }}</span>
          <span class="dots" aria-hidden="true">
            <i v-for="k in d.kinds" :key="k" :class="k"></i>
          </span>
        </button>
      </div>
      <p class="note">{{ t('Dots mark days with something on. Amber is a hearing, grey a deadline. Today is circled.') }}</p>

      <p v-if="error" class="error" role="alert">
        {{ error }} <button class="link" type="button" @click="load">{{ t('Try again') }}</button>
      </p>
      <p v-else-if="stale" class="note">{{ t('No signal. Showing what was loaded last time.') }}</p>

      <section>
        <h2 class="section-title">{{ fmt(day(picked), { weekday: 'short', day: 'numeric', month: 'long' }) }}</h2>
        <ul v-if="pickedEvents.length" class="rows">
          <li v-for="e in pickedEvents" :key="e.kind + e.doctype + e.name"><Event :e="e" /></li>
        </ul>
        <p v-else-if="!loading" class="empty">{{ t('Nothing on this day.') }}</p>
      </section>
    </template>

    <template v-else>
      <p v-if="error" class="error" role="alert">
        {{ error }} <button class="link" type="button" @click="load">{{ t('Try again') }}</button>
      </p>
      <p v-else-if="stale" class="note">{{ t('No signal. Showing what was loaded last time.') }}</p>
      <section v-for="g in agenda" :key="g.iso">
        <h2 class="section-title">{{ g.iso === todayIso ? t('Today') : fmt(day(g.iso), { weekday: 'short', day: 'numeric', month: 'long' }) }}</h2>
        <ul class="rows">
          <li v-for="e in g.events" :key="e.kind + e.doctype + e.name"><Event :e="e" /></li>
        </ul>
      </section>
      <p v-if="!loading && !agenda.length && !error" class="empty">{{ t('Nothing in the next 60 days.') }}</p>
    </template>

    <p v-if="loading" class="empty" aria-busy="true">{{ t('Loading…') }}</p>

    <RouterLink to="/add/awareness" class="plan"><Icon name="plus" />{{ t('Plan a session') }}</RouterLink>
  </main>
</template>

<script setup>
import { ref, computed, watch, onMounted, h } from 'vue'
import { RouterLink } from 'vue-router'
import Icon from '../../components/Icon.vue'
import { calendar, isOffline } from '../../api'
import * as store from '../../lib/store'
import { recordLink } from '../../lib/records'
import { t, fmt, day } from '../../i18n'

const VIEWS = ['month', 'agenda']
const KIND = {
  session: 'Awareness session',
  hearing: 'Hearing',
  follow_up: 'Follow-up due',
  counselling: 'Client counselling',
  prelitigation: 'Pre-litigation',
  video: 'Video due',
  question: 'Question due',
}
const tone = (kind) => (kind === 'hearing' ? 'amber' : kind === 'video' || kind === 'question' ? 'slate' : 'teal')

const iso = (d) => d.toLocaleDateString('en-CA')
const todayIso = iso(new Date())
const addMonths = (d, n) => new Date(d.getFullYear(), d.getMonth() + n, 1)

let saved = 'month'
try { saved = localStorage.getItem('calendar:view') || 'month' } catch {}
const view = ref(VIEWS.includes(saved) ? saved : 'month')
const month = ref(new Date(new Date().getFullYear(), new Date().getMonth(), 1))
const picked = ref(todayIso)
const events = ref([])
const loading = ref(false)
const error = ref('')
const stale = ref(false)

// Monday-first week, labelled in the fellow's language.
const weekdays = Array.from({ length: 7 }, (_, i) => fmt(new Date(2026, 10, 2 + i), { weekday: 'short' }))
const lead = computed(() => (month.value.getDay() + 6) % 7)
const byDay = computed(() => {
  const m = {}
  for (const e of events.value) (m[e.date] ||= []).push(e)
  return m
})
const days = computed(() => {
  const y = month.value.getFullYear(), mo = month.value.getMonth()
  const count = new Date(y, mo + 1, 0).getDate()
  return Array.from({ length: count }, (_, i) => {
    const date = iso(new Date(y, mo, i + 1))
    const list = byDay.value[date] || []
    return { n: i + 1, iso: date, count: list.length, kinds: [...new Set(list.map((e) => tone(e.kind)))].slice(0, 3) }
  })
})
const dayLabel = (d) =>
  [fmt(day(d.iso), { weekday: 'long', day: 'numeric', month: 'long' }), d.count ? t(d.count === 1 ? '1 item' : '{0} items', d.count) : '']
    .filter(Boolean).join(', ')
const pickedEvents = computed(() => byDay.value[picked.value] || [])
const agenda = computed(() =>
  Object.keys(byDay.value).filter((d) => d >= todayIso).sort().map((d) => ({ iso: d, events: byDay.value[d] })),
)

function range() {
  if (view.value === 'agenda') {
    const end = new Date()
    end.setDate(end.getDate() + 60)
    return [todayIso, iso(end)]
  }
  const y = month.value.getFullYear(), mo = month.value.getMonth()
  return [iso(new Date(y, mo, 1)), iso(new Date(y, mo + 1, 0))]
}

let ticket = 0
async function load() {
  const mine = ++ticket
  const [from, to] = range()
  const key = `calendar:${from}:${to}`
  loading.value = true
  error.value = ''
  try {
    const list = await calendar(from, to)
    if (mine !== ticket) return
    events.value = list
    stale.value = false
    store.set(key, list).catch(() => {})
  } catch (e) {
    if (mine !== ticket) return
    const cached = isOffline(e) ? await store.get(key).catch(() => null) : null
    events.value = cached || []
    stale.value = !!cached
    if (!cached) error.value = e.message
  } finally {
    if (mine === ticket) loading.value = false
  }
}

function shift(n) {
  month.value = addMonths(month.value, n)
  const now = new Date()
  picked.value = month.value.getMonth() === now.getMonth() && month.value.getFullYear() === now.getFullYear() ? todayIso : iso(month.value)
}
function setView(v) {
  view.value = v
  try { localStorage.setItem('calendar:view', v) } catch {}
}
watch([month, view], load)
onMounted(load)

// One thing on a day: its kind and time, what it is, where.
const Event = (props) => {
  const e = props.e
  const to = recordLink(e.doctype, e.name)
  const date = day(e.date)
  const body = [
    h('span', { class: 'date', 'aria-hidden': 'true' }, [h('small', fmt(date, { weekday: 'short' })), h('b', date.getDate())]),
    h('span', { class: 'text' }, [
      h('span', { class: ['kind', tone(e.kind)] }, [t(KIND[e.kind] || e.kind), e.time ? ` · ${e.time}` : ''].join('')),
      h('strong', e.title),
      e.detail ? h('span', { class: 'muted' }, e.detail) : null,
    ]),
  ]
  return to ? h(RouterLink, { to, class: 'event' }, () => body) : h('div', { class: 'event' }, body)
}
Event.props = ['e']
</script>

<style scoped>
.cal { gap: 1.5rem; padding-bottom: 2rem; min-height: 0; }
.switch { display: grid; grid-template-columns: 1fr 1fr; border: 1px solid var(--primary); border-radius: 5px; overflow: hidden; }
.switch button { width: auto; min-height: 2.875rem; border: 0; border-radius: 0; background: var(--background); color: var(--primary); font-weight: 600; }
.switch button[aria-selected='true'] { background: var(--primary); color: var(--primary-foreground); }

.month-nav { display: flex; align-items: center; justify-content: space-between; gap: 0.5rem; }
.month-nav h2 { font-family: inherit; font-size: 1.0625rem; font-weight: 700; margin: 0; text-align: center; white-space: nowrap; }
.month-nav button.step { display: inline-flex; align-items: center; gap: 0.125rem; min-height: 2.75rem; padding: 0; font-family: var(--font-label); font-size: 0.9375rem; font-weight: 600; text-decoration: none; }

.grid { display: grid; grid-template-columns: repeat(7, 1fr); row-gap: 0.25rem; text-align: center; margin-top: -0.5rem; }
.wd { font-size: 0.875rem; font-weight: 600; color: var(--muted-foreground); padding: 0.5rem 0; }
.day { width: auto; min-height: 3.25rem; padding: 0.25rem 0; border: 0; background: none; color: var(--foreground); display: flex; flex-direction: column; align-items: center; gap: 3px; font-weight: 400; }
.num { width: 2.25rem; height: 2.25rem; display: grid; place-items: center; border-radius: 50%; font-size: 1rem; }
.day.today .num { border: 1.5px solid var(--primary); font-weight: 700; }
.day.picked .num { background: var(--primary); color: var(--primary-foreground); font-weight: 700; }
.day:focus-visible { outline: 2px solid var(--ring); outline-offset: -2px; border-radius: 6px; }
.dots { display: flex; gap: 3px; height: 6px; }
.dots i { width: 6px; height: 6px; border-radius: 50%; }
/* Also on the event rows, which are drawn from script: hence :deep. */
.cal :deep(.teal) { --tone: var(--primary); }
.cal :deep(.amber) { --tone: var(--warning); }
.cal :deep(.slate) { --tone: #5b6770; }
.dots i { background: var(--tone); }

.note { color: var(--muted-foreground); font-size: 0.875rem; margin-top: -0.75rem; }
section { display: flex; flex-direction: column; gap: 0.25rem; }
.rows { list-style: none; margin: 0; padding: 0; }
.rows li + li { border-top: 1px solid var(--border); }
.empty { color: var(--muted-foreground); padding: 0.5rem 0; }
.cal :deep(.event) { display: flex; gap: 1rem; padding: 0.875rem 0; color: inherit; text-decoration: none; }
.cal :deep(.date) { flex-shrink: 0; width: 3.5rem; display: flex; flex-direction: column; align-items: center; padding: 0.375rem 0; border-radius: 0.5rem; background: var(--secondary); align-self: flex-start; }
.cal :deep(.date small) { color: var(--muted-foreground); font-size: 0.875rem; font-weight: 600; line-height: 1.3; }
.cal :deep(.date b) { font-size: 1.25rem; line-height: 1.2; }
.cal :deep(.text) { flex: 1; min-width: 0; display: flex; flex-direction: column; gap: 2px; line-height: 1.4; }
.cal :deep(.text strong) { font-weight: 600; }
.cal :deep(.kind) { font-family: var(--font-label); font-weight: 500; font-size: 0.875rem; color: var(--tone); }
.cal :deep(.muted) { color: var(--muted-foreground); }

.plan { display: flex; align-items: center; justify-content: center; gap: 0.5rem; min-height: 3.75rem; border-radius: 0.625rem; background: var(--primary); color: var(--primary-foreground); font-size: 1.125rem; font-weight: 700; text-decoration: none; }
</style>
