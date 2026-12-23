<!-- Add fellows from a spreadsheet: download the template, upload it, see every
     row checked, then add the clean ones. Nothing is created until the last
     button; the file itself is never kept. -->
<template>
  <div class="office-page">
    <div class="head">
      <div>
        <router-link to="/office/fellows" class="back">← {{ t('Fellows') }}</router-link>
        <h1>{{ title }}</h1>
        <p class="sub">{{ sub }}</p>
        <ol class="steps" :aria-label="t('Steps')">
          <li v-for="(label, i) in STEPS" :key="label" :aria-current="i + 1 === step ? 'step' : null">{{ i + 1 }} {{ t(label) }}</li>
        </ol>
      </div>
    </div>

    <template v-if="phase === 'upload' || phase === 'checking'">
      <p v-if="problem" class="banner" role="alert"><b>! {{ t('This file can’t be read') }}</b>{{ problem }}</p>

      <section v-if="phase === 'upload'" class="card">
        <h2>{{ t('1. Download the template') }}</h2>
        <p>{{ t('One row for each fellow. The first row has the column names and the second row is an example you can delete.') }}</p>
        <div class="row">
          <a class="btn solid" :href="fellowsTemplateUrl('xlsx')" download>{{ t('Download template (Excel)') }}</a>
          <a class="btn outline" :href="fellowsTemplateUrl('csv')" download>{{ t('Download as CSV') }}</a>
        </div>
        <p>{{ t('Columns: Full name, Mobile number, Email, Bar Council ID, Role, State, District, Language, Coordinator email. Bar Council ID, Email, Language and Coordinator email can be left empty.') }}</p>
        <p class="note">{{ t('Role, State, District and Language are dropdowns in the template, so you pick instead of typing. Type the mobile number as 10 digits, with no +91 and no spaces. One mobile number can belong to only one account.') }}</p>
      </section>

      <section v-if="phase === 'upload'" class="card">
        <h2>{{ t('2. Upload the filled file') }}</h2>
        <div class="drop" :class="{ over }" @dragover.prevent="over = true" @dragleave="over = false" @drop.prevent="onDrop">
          <b>{{ t('Drop the file here') }}</b>
          <span class="note">{{ t('Excel or CSV, up to {0} rows', 500) }}</span>
          <label class="btn outline">
            {{ t('Choose a file') }}
            <input type="file" accept=".xlsx,.csv" class="sr" @change="onPick" />
          </label>
        </div>
      </section>

      <section v-else class="card" role="status" aria-busy="true">
        <h2>{{ t('Checking…') }}</h2>
        <div class="track" aria-hidden="true"><span></span></div>
        <p class="note">{{ t('Nothing has been added yet.') }}</p>
        <div class="row"><button type="button" class="btn outline" @click="cancel">{{ t('Cancel') }}</button></div>
      </section>
    </template>

    <template v-else-if="phase === 'none'">
      <section class="card">
        <p class="note">{{ t('Most common problem') }}</p>
        <h2 class="bad">{{ commonProblem }}</h2>
        <p>{{ t('Fix these in your file, using the dropdowns in the template, then upload it again.') }}</p>
        <div class="row">
          <button type="button" class="btn solid" @click="downloadProblems">{{ t('Download the {0} rows with reasons', report.rows.length) }}</button>
          <button type="button" class="btn outline" @click="reset">{{ t('Upload a corrected file') }}</button>
        </div>
      </section>
    </template>

    <template v-else-if="phase === 'check'">
      <p v-if="problem" class="banner" role="alert">{{ problem }}</p>
      <div class="filters">
        <button v-for="f in filters" :key="f.key" type="button" class="chip" :aria-pressed="filter === f.key" @click="filter = f.key">{{ f.label }}</button>
      </div>
      <div class="scroll">
        <table v-cards class="table">
          <thead><tr><th>{{ t('Row') }}</th><th>{{ t('Full name') }}</th><th>{{ t('Mobile') }}</th><th>{{ t('Bar Council ID') }}</th><th>{{ t('District') }}</th><th>{{ t('Check') }}</th></tr></thead>
          <tbody>
            <tr v-for="r in shown" :key="r.row" :class="{ bad: r.errors.length }">
              <td>{{ r.row }}</td>
              <td class="strong">{{ r.full_name }}</td>
              <td>{{ r.mobile }}</td>
              <td>{{ r.bar_council_id || '—' }}</td>
              <td>{{ tv(r.district) || '—' }}</td>
              <td>
                <span v-if="!r.errors.length" class="ok">✓ {{ t('Ready') }}</span>
                <template v-else>
                  <span v-for="e in r.errors" :key="e" class="fail">! {{ e }}</span>
                  <button v-if="r.suggestion" type="button" class="btn outline small" :disabled="busy" @click="useSuggestion(r)">{{ t('Use {0}', tv(r.suggestion)) }}</button>
                </template>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
      <p class="foot">{{ t('Row numbers are the rows in your file. Nothing is added until you press Add, and the rows that need a fix are skipped.') }}</p>
      <div class="row">
        <button type="button" class="btn solid" :disabled="busy" @click="add">{{ t('Add {0} fellows', report.ready) }}</button>
        <button type="button" class="btn outline" :disabled="busy" @click="reset">{{ t('Upload a corrected file') }}</button>
      </div>
    </template>

    <template v-else>
      <section class="card good">
        <h2 class="ok">✓ {{ t('{0} added', result.added.length) }}</h2>
        <p>{{ summary }}</p>
        <div class="row">
          <router-link to="/office/fellows" class="btn solid">{{ t('Go to Fellows') }}</router-link>
          <button type="button" class="btn outline" @click="downloadAdded">{{ t('Download the list of added fellows') }}</button>
        </div>
        <p class="note">{{ t('The list has names, mobile numbers and districts only. It does not include login codes or Bar Council IDs.') }}</p>
      </section>
      <section v-if="result.skipped.length" class="card">
        <h2 class="bad">{{ t('{0} rows were not added', result.skipped.length) }}</h2>
        <p>{{ skippedNames }}</p>
        <div class="row"><button type="button" class="btn outline" @click="downloadSkipped">{{ t('Download the {0} rows to fix', result.skipped.length) }}</button></div>
      </section>
    </template>
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'
import { checkFellowsFile, recheckFellows, addFellows, fellowsTemplateUrl } from '../../api'
import { downloadCsv } from '../../lib/csv'
import { t, tv } from '../../i18n'

const STEPS = ['Template and upload', 'Check', 'Added']

const phase = ref('upload') // upload | checking | check | none | added
const problem = ref('')
const file = ref(null)
const report = ref(null)
const result = ref(null)
const filter = ref('all')
const over = ref(false)
const busy = ref(false)
let token = 0

const step = computed(() => ({ upload: 1, checking: 2, check: 2, none: 2, added: 3 })[phase.value])
const title = computed(() => ({ checking: t('Checking your file'), check: t('Check before adding'), none: t('No rows can be added yet'),
  added: t('{0} fellows added', result.value?.added.length) })[phase.value] || t('Add fellows'))
const sub = computed(() => {
  const name = file.value?.name
  return {
    upload: t('Download the template, fill in one row for each fellow, then upload it. Every row is checked and shown to you before anything is added.'),
    checking: `${name} · ${t('This can take a few seconds.')}`,
    check: `${name} · ${t('{0} rows', report.value?.rows.length)}. ${t('Fix the rows marked in red in your file and upload it again, or add the ready rows now.')}`,
    none: `${name} · ${t('{0} rows', report.value?.rows.length)}. ${t('Every row needs a fix, so nothing will be added.')}`,
    added: t('They can sign in with their mobile number and the code sent on WhatsApp. They appear in Fellows now.'),
  }[phase.value]
})

const filters = computed(() => [
  { key: 'all', label: t('All {0}', report.value.rows.length) },
  { key: 'ready', label: t('Ready {0}', report.value.ready) },
  { key: 'fix', label: t('Need a fix {0}', report.value.problems) },
])
const shown = computed(() => {
  const rows = report.value.rows.filter((r) => filter.value === 'all' || (filter.value === 'ready') === !r.errors.length)
  // The rows that need attention come first.
  return [...rows].sort((a, b) => !!b.errors.length - !!a.errors.length || a.row - b.row)
})
const commonProblem = computed(() => {
  const count = {}
  for (const r of report.value.rows) for (const e of r.errors) count[e] = (count[e] || 0) + 1
  const [text, n] = Object.entries(count).sort((a, b) => b[1] - a[1])[0] || ['', 0]
  return `${text} (${t(n === 1 ? '1 row' : '{0} rows', n)})`
})
const summary = computed(() => {
  const by = {}
  for (const a of result.value.added) by[a.district] = (by[a.district] || 0) + 1
  const state = [...new Set(result.value.added.map((a) => tv(a.state)))].join(', ')
  return `${state} · ${Object.entries(by).map(([d, n]) => `${tv(d)} ${n}`).join(', ')}`
})
const skippedNames = computed(() => result.value.skipped.map((s) => t('Row {0} {1}', s.row, s.full_name)).join(', ') + '.')

function onPick(e) {
  start(e.target.files[0])
  e.target.value = ''
}
function onDrop(e) {
  over.value = false
  start(e.dataTransfer.files[0])
}

async function start(picked) {
  if (!picked) return
  file.value = picked
  problem.value = ''
  phase.value = 'checking'
  const mine = ++token
  try {
    const res = await checkFellowsFile(picked)
    if (mine !== token) return // cancelled: nothing was created, so the answer is simply dropped
    report.value = res
    filter.value = 'all'
    phase.value = res.ready ? 'check' : 'none'
  } catch (e) {
    if (mine !== token) return
    problem.value = e.message
    phase.value = 'upload'
  }
}

function cancel() {
  token++
  phase.value = 'upload'
}

function reset() {
  problem.value = ''
  report.value = null
  phase.value = 'upload'
}

async function useSuggestion(row) {
  busy.value = true
  problem.value = ''
  try {
    const rows = report.value.rows.map((r) => (r.row === row.row ? { ...r, district: row.suggestion } : r))
    report.value = await recheckFellows(rows)
  } catch (e) {
    problem.value = e.message
  } finally {
    busy.value = false
  }
}

async function add() {
  busy.value = true
  problem.value = ''
  try {
    result.value = await addFellows(report.value.rows.filter((r) => !r.errors.length))
    phase.value = 'added'
  } catch (e) {
    problem.value = e.message
  } finally {
    busy.value = false
  }
}

const withReasons = (rows) => rows.map((r) => [r.row, r.full_name, r.mobile, r.bar_council_id, r.state, r.district, r.errors.join('; ')])
const REASON_HEADER = ['Row', 'Full name', 'Mobile number', 'Bar Council ID', 'State', 'District', 'Reason']
function downloadProblems() {
  downloadCsv('fellows-to-fix.csv', REASON_HEADER, withReasons(report.value.rows))
}
function downloadSkipped() {
  downloadCsv('fellows-not-added.csv', ['Row', 'Full name', 'Reason'], result.value.skipped.map((s) => [s.row, s.full_name, s.reason]))
}
function downloadAdded() {
  downloadCsv('fellows-added.csv', ['Full name', 'Mobile number', 'State', 'District'], result.value.added.map((a) => [a.full_name, a.mobile, a.state, a.district]))
}
</script>

<style scoped src="./office.css"></style>
<style scoped>
.back { color: var(--primary); font-weight: 600; font-size: 0.875rem; text-decoration: none; }
.steps { list-style: none; display: flex; gap: 0.75rem; margin: 0.5rem 0 0; padding: 0; color: var(--muted-foreground); font-size: 0.875rem; }
.steps li + li::before { content: '›'; margin-right: 0.75rem; }
.steps [aria-current] { color: var(--primary); font-weight: 700; }
.card { display: flex; flex-direction: column; gap: 1rem; padding: 1.5rem; border: 1px solid var(--border); border-radius: 0.5rem; }
.card.good { border-color: var(--primary); background: #e7f1f2; }
.card h2 { font-size: 1.25rem; }
.row { display: flex; flex-wrap: wrap; gap: 0.75rem; }
.drop { display: flex; flex-direction: column; align-items: center; gap: 0.5rem; padding: 2.5rem 1rem; border: 1px dashed var(--muted-foreground); border-radius: 0.5rem; background: #f7f7f7; }
.drop.over { border-color: var(--primary); background: #e7f1f2; }
.banner { display: flex; flex-direction: column; gap: 0.25rem; padding: 1.25rem; border: 1px solid var(--danger); border-radius: 0.5rem; background: #fdeceb; }
.banner b, .bad, .fail, .table tr.bad .fail { color: var(--danger); }
.ok { color: var(--primary); font-weight: 600; }
.fail { display: block; font-weight: 600; }
.table tr.bad td { background: #fdeceb; }
.small { min-height: 2.25rem; padding: 0 0.625rem; font-size: 0.875rem; margin-top: 0.5rem; }
.track { height: 0.5rem; border-radius: 0.25rem; background: var(--border); overflow: hidden; }
.track span { display: block; height: 100%; width: 40%; background: var(--primary); animation: slide 1.2s ease-in-out infinite; }
@keyframes slide { from { margin-left: -40%; } to { margin-left: 100%; } }
@media (prefers-reduced-motion: reduce) { .track span { animation: none; width: 100%; } }
</style>
