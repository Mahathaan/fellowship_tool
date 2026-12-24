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

    <MonthCalendar v-if="view === 'month'" :key="start" :start="start" />

    <template v-else>
      <p v-if="error" class="error" role="alert">
        {{ error }} <button class="link" type="button" @click="load">{{ t('Try again') }}</button>
      </p>
      <p v-else-if="stale" class="note">{{ t('No signal. Showing what was loaded last time.') }}</p>
      <section v-for="g in agenda" :key="g.iso">
        <h2 class="section-title">{{ g.iso === todayIso ? t('Today') : fmt(day(g.iso), { weekday: 'short', day: 'numeric', month: 'long' }) }}</h2>
        <ul class="rows">
          <li v-for="e in g.events" :key="e.kind + e.doctype + e.name"><EventRow :e="e" who /></li>
        </ul>
      </section>
      <p v-if="!loading && !agenda.length && !error" class="empty">{{ t('Nothing in the next 60 days.') }}</p>
      <p v-if="loading && !agenda.length" class="empty" aria-busy="true">{{ t('Loading…') }}</p>
    </template>

    <RouterLink to="/add/awareness" class="plan"><Icon name="plus" />{{ t('Plan a session') }}</RouterLink>
  </main>
</template>

<script setup>
import { ref, computed, watch } from 'vue'
import { useRoute } from 'vue-router'
import Icon from '../../components/Icon.vue'
import EventRow from '../../components/EventRow.vue'
import MonthCalendar from '../../components/MonthCalendar.vue'
import { iso, loadRange } from '../../lib/calendar'
import { t, fmt, day } from '../../i18n'

const VIEWS = ['month', 'agenda']
const todayIso = iso(new Date())
const route = useRoute()
// A notification opens the calendar on the day it is about.
const start = computed(() => (/^\d{4}-\d\d-\d\d$/.test(route.query.day) ? route.query.day : undefined))

let saved = 'month'
try { saved = localStorage.getItem('calendar:view') || 'month' } catch {}
const view = ref(VIEWS.includes(saved) && !start.value ? saved : 'month')
const events = ref([])
const loading = ref(false)
const error = ref('')
const stale = ref(false)

const agenda = computed(() => {
  const byDay = {}
  for (const e of events.value) if (e.date >= todayIso) (byDay[e.date] ||= []).push(e)
  return Object.keys(byDay).sort().map((d) => ({ iso: d, events: byDay[d] }))
})

// The agenda's 60 days; the month loads its own.
async function load() {
  if (view.value !== 'agenda') return
  const end = new Date()
  end.setDate(end.getDate() + 60)
  loading.value = true
  error.value = ''
  try {
    stale.value = await loadRange(todayIso, iso(end), null, (list) => { events.value = list })
  } catch (e) {
    events.value = []
    error.value = e.message
  } finally {
    loading.value = false
  }
}

function setView(v) {
  view.value = v
  try { localStorage.setItem('calendar:view', v) } catch {}
}
watch(view, load, { immediate: true })
watch(start, (d) => { if (d) view.value = 'month' })
</script>

<style scoped>
.cal { gap: 1.5rem; padding-bottom: 2rem; min-height: 0; }
.switch { display: grid; grid-template-columns: 1fr 1fr; border: 1px solid var(--primary); border-radius: 5px; overflow: hidden; }
.switch button { width: auto; min-height: 2.875rem; border: 0; border-radius: 0; background: var(--background); color: var(--primary); font-weight: 600; }
.switch button[aria-selected='true'] { background: var(--primary); color: var(--primary-foreground); }
.note { color: var(--muted-foreground); font-size: 0.875rem; margin-top: -0.75rem; }
section { display: flex; flex-direction: column; gap: 0.25rem; }
.rows { list-style: none; margin: 0; padding: 0; }
.rows li + li { border-top: 1px solid var(--border); }
.empty { color: var(--muted-foreground); padding: 0.5rem 0; }
.plan { display: flex; align-items: center; justify-content: center; gap: 0.5rem; min-height: 3.75rem; border-radius: 0.625rem; background: var(--primary); color: var(--primary-foreground); font-size: 1.125rem; font-weight: 700; text-decoration: none; }
</style>
