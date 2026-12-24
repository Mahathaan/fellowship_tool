<!-- A month of dots, and below it what the picked day holds. `fellow` keeps it to one person. -->
<template>
  <div class="month">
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
        <li v-for="e in pickedEvents" :key="e.kind + e.doctype + e.name"><EventRow :e="e" :who="!fellow" /></li>
      </ul>
      <p v-else-if="!loading" class="empty">{{ t('Nothing on this day.') }}</p>
    </section>

    <p v-if="loading && !events.length" class="empty" aria-busy="true">{{ t('Loading…') }}</p>
  </div>
</template>

<script setup>
import { ref, computed, watch, onMounted } from 'vue'
import Icon from './Icon.vue'
import EventRow from './EventRow.vue'
import { iso, loadRange, tone } from '../lib/calendar'
import { t, fmt, day } from '../i18n'

const props = defineProps({ fellow: String, start: String })
const todayIso = iso(new Date())
const addMonths = (d, n) => new Date(d.getFullYear(), d.getMonth() + n, 1)

const picked = ref(props.start || todayIso)
const month = ref(addMonths(day(picked.value), 0))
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

let ticket = 0
async function load() {
  const mine = ++ticket
  events.value = []
  loading.value = true
  error.value = ''
  try {
    const end = new Date(month.value.getFullYear(), month.value.getMonth() + 1, 0)
    const old = await loadRange(iso(month.value), iso(end), props.fellow, (list) => { if (mine === ticket) events.value = list })
    if (mine === ticket) stale.value = old
  } catch (e) {
    if (mine !== ticket) return
    events.value = []
    stale.value = false
    error.value = e.message
  } finally {
    if (mine === ticket) loading.value = false
  }
}

function shift(n) {
  month.value = addMonths(month.value, n)
  const now = new Date()
  picked.value = month.value.getMonth() === now.getMonth() && month.value.getFullYear() === now.getFullYear() ? todayIso : iso(month.value)
}
watch(month, load)
onMounted(load)
</script>

<style scoped>
.month { display: flex; flex-direction: column; gap: 1.5rem; }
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
.dots i { background: var(--primary); }
.dots i.amber { background: var(--warning); }
.dots i.slate { background: #5b6770; }
.note { color: var(--muted-foreground); font-size: 0.875rem; margin-top: -0.75rem; }
section { display: flex; flex-direction: column; gap: 0.25rem; }
.rows { list-style: none; margin: 0; padding: 0; }
.rows li + li { border-top: 1px solid var(--border); }
.empty { color: var(--muted-foreground); padding: 0.5rem 0; }
</style>
