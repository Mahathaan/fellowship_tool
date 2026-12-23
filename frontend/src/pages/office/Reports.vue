<template>
  <div class="office-page">
    <div class="head">
      <div>
        <h1>{{ t('Reports') }}</h1>
        <p class="sub">{{ t('What fellows have done, against targets where Nyaaya has set them') }}</p>
      </div>
      <div class="actions">
        <button type="button" class="btn outline" :disabled="!r" @click="exportCsv">{{ t('Export to Sheets') }}</button>
        <button type="button" class="btn solid" :disabled="!r" @click="print">{{ t('Download PDF') }}</button>
      </div>
    </div>
    <div class="filters">
      <label class="sr" for="state">{{ t('State') }}</label>
      <select v-if="states.length > 1" id="state" v-model="state">
        <option value="">{{ t('State: All') }}</option>
        <option v-for="s in states" :key="s" :value="s">{{ tv(s) }}</option>
      </select>
      <label class="dates">{{ t('From') }} <input v-model="from" type="date" /></label>
      <label class="dates">{{ t('To') }} <input v-model="to" type="date" /></label>
    </div>
    <StateBlock v-if="error" kind="error" :message="error" @retry="load" />
    <StateBlock v-else-if="!r" kind="loading" />
    <template v-else>
      <section class="block">
        <h2 class="section-title">{{ t('{0} to {1}', long(r.from_date), long(r.to_date)) }}</h2>
        <table v-cards class="table">
          <thead><tr><th>{{ t('Measure') }}</th><th>{{ t('Done') }}</th><th>{{ t('Target') }}</th><th>{{ t('Progress') }}</th></tr></thead>
          <tbody>
            <tr v-for="m in r.measures" :key="m.key">
              <td class="strong">{{ t(m.label) }}</td>
              <td>{{ m.target ? t('{0} of {1}', n(m.done), n(m.target)) : n(m.done) }}</td>
              <td>{{ m.target ? n(m.target) : '—' }}</td>
              <td>
                <span v-if="m.target" class="bar" :aria-label="t('{0} percent', pct(m))">
                  <span class="track"><span class="fill" :class="{ over: pct(m) >= 100 }" :style="{ width: Math.min(100, pct(m)) + '%' }"></span></span>
                  <b>{{ pct(m) }}%</b>
                </span>
                <span v-else class="muted">{{ t('No target set') }}</span>
              </td>
            </tr>
          </tbody>
        </table>
      </section>
      <p class="foot">{{ r.targets_set ? t('Targets come from the site settings (fellowship_targets).') : t('No targets are set yet. Nyaaya’s targets go in the site settings as fellowship_targets; funders will follow once Nyaaya confirms the list.') }}</p>
    </template>
  </div>
</template>

<script setup>
import { ref, watch, onMounted } from 'vue'
import StateBlock from '../../components/StateBlock.vue'
import { office } from '../../api'
import { downloadCsv } from '../../lib/csv'
import { t, fmt, day, tv } from '../../i18n'

// The fellowship year runs April to March.
const now = new Date()
const fyStart = now.getMonth() >= 3 ? now.getFullYear() : now.getFullYear() - 1
const r = ref(null)
const states = ref([])
const state = ref('')
const from = ref(`${fyStart}-04-01`)
const to = ref(now.toLocaleDateString('en-CA'))
const error = ref('')
const n = (x) => Number(x || 0).toLocaleString('en-IN')
const pct = (m) => Math.round((m.done / m.target) * 100)
const long = (d) => fmt(day(d), { day: 'numeric', month: 'short', year: 'numeric' })
function exportCsv() {
  downloadCsv(`report-${from.value}-to-${to.value}.csv`, ['Measure', 'Done', 'Target', 'Progress %'],
    r.value.measures.map((m) => [t(m.label), m.done, m.target ?? '', m.target ? pct(m) : '']))
}
const print = () => window.print()
async function load() {
  error.value = ''
  try {
    r.value = await office('report', { state: state.value || null, from_date: from.value, to_date: to.value })
    states.value = r.value.states
  } catch (e) {
    error.value = e.message
  }
}
watch([state, from, to], load)
onMounted(load)
</script>

<style scoped src="./office.css"></style>
<style scoped>
.dates { display: inline-flex; align-items: center; gap: 0.5rem; font-weight: 600; }
.bar { display: inline-flex; align-items: center; gap: 0.75rem; }
.track { width: 9rem; height: 6px; border-radius: 3px; background: var(--border); overflow: hidden; }
.fill { display: block; height: 100%; background: var(--primary); }
.fill.over { background: var(--success); }
.muted { color: var(--muted-foreground); }
.sr { position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%); }
</style>
