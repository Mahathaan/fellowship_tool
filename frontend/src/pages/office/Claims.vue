<!-- Invoices and reimbursements: a State Manager's and the central team's to
     approve, and the finance team's to pay. Same list, different verb. -->
<template>
  <div class="office-page">
    <div class="head">
      <div>
        <h1>{{ payer ? t('Payments') : t('Finance') }}</h1>
        <p class="sub">{{ payer ? t('Only what a state manager or the central team has approved') : national ? t('Approve what state managers send. Follow everything else.') : t('Invoices and reimbursements from fellows in {0}', tv(user.state)) }}</p>
      </div>
      <div class="actions">
        <RouterLink v-if="manager" to="/office/my-finance" class="btn outline">{{ t('Add my own') }}</RouterLink>
        <button type="button" class="btn solid" :disabled="busy || !data?.rows.length" @click="save()">{{ t('Download all shown') }}</button>
      </div>
    </div>

    <div class="tabs-row" role="group">
      <button v-for="v in views" :key="v.value" type="button" class="chip" :aria-pressed="view === v.value" @click="open(v.value)">
        {{ t(v.label) }}<template v-if="v.value === views[0].value && data?.waiting"> · {{ data.waiting }}</template>
      </button>
    </div>

    <div class="filters">
      <select v-if="payer || national" v-model="f.state" :aria-label="t('State')"><option value="">{{ t('State: All') }}</option><option v-for="s in data?.states" :key="s" :value="s">{{ tv(s) }}</option></select>
      <select v-model="f.person" :aria-label="t('From')"><option value="">{{ t('Everyone') }}</option><option v-for="p in data?.people" :key="p.value" :value="p.value">{{ p.label }}</option></select>
      <select v-model="f.claim_type" :aria-label="t('Type')"><option value="">{{ t('Type: All') }}</option><option value="Invoice">{{ t('Invoice') }}</option><option value="Reimbursement">{{ t('Reimbursement') }}</option></select>
      <select v-model="f.category" :aria-label="t('What it was for')"><option value="">{{ t('Category: All') }}</option><option v-for="x in CATEGORIES" :key="x.value" :value="x.value">{{ t(x.label) }}</option></select>
      <select v-if="view === 'all'" v-model="f.status" :aria-label="t('Status')"><option value="">{{ t('Status: All') }}</option><option v-for="s in Object.keys(TONE)" :key="s" :value="s">{{ t(s) }}</option></select>
      <label class="month">{{ payer ? t('Approved in') : t('Sent in') }} <input v-model="f.month" type="month" /></label>
      <button v-if="filtered" type="button" class="link" @click="clear">{{ t('Clear') }}</button>
    </div>

    <StateBlock v-if="error" kind="error" :message="error" @retry="load" />
    <StateBlock v-else-if="!data" kind="loading" />
    <template v-else-if="data.rows.length">
      <div class="picked">
        <label><input type="checkbox" :checked="picked.size === data.rows.length" :indeterminate="picked.size > 0 && picked.size < data.rows.length" @change="all" />
          {{ picked.size ? [t('{0} selected', picked.size), rupees(total)].filter(Boolean).join(' · ') : t('Select all') }}</label>
        <div v-if="picked.size" class="does">
          <button type="button" class="btn outline" :disabled="busy" @click="save([...picked])">{{ t('Download') }}</button>
          <button v-if="verb" type="button" class="btn solid" :disabled="busy" @click="doing(verb.method, [...picked])">{{ t(verb.many, picked.size) }}</button>
        </div>
      </div>
      <p v-if="failure" class="error" role="alert">{{ failure }}</p>

      <ul class="claims">
        <li v-for="c in data.rows" :key="c.name" :class="{ on: picked.has(c.name) }">
          <input type="checkbox" :checked="picked.has(c.name)" :aria-label="t('Select {0}', `${c.person_name}, ${kindOf(c)}`)" @change="toggle(c.name)" />
          <div class="who"><strong>{{ c.person_name }}</strong><span>{{ tv(c.state) }}{{ c.from_manager ? ` · ${t('State manager')}` : '' }}</span></div>
          <div class="what"><strong>{{ kindOf(c) }}</strong><span>{{ aboutOf(c) }}</span></div>
          <div v-if="payer && !c.account.name" class="bank"><span>{{ t('No bank account added yet.') }}</span></div>
          <div v-else-if="payer" class="bank"><strong>{{ c.account.account_number }}</strong><span>{{ c.account.account_name }} · {{ c.account.ifsc }}</span></div>
          <div class="when"><strong>{{ rupees(c.amount) || t('See the file') }}</strong>
            <span>{{ view === 'paid' ? t('paid {0}', on(c.paid_on)) : payer ? t('approved {0}', on(c.decided_on)) : t('sent {0}', on(c.submitted_on)) }}</span></div>
          <span v-if="view === 'all'" class="tag" :class="{ good: 'good', bad: 'bad', info: 'info' }[TONE[c.status]]">{{ t(c.status) }}</span>
          <div class="acts">
            <RouterLink :to="`/office/finance/${encodeURIComponent(c.name)}`">{{ t('View') }}</RouterLink>
            <button type="button" class="link" :disabled="busy" @click="save([c.name])">{{ t('Download') }}</button>
            <button v-if="verb" type="button" class="link" :disabled="busy" @click="doing(verb.method, [c.name])">{{ t(verb.one) }}</button>
          </div>
        </li>
      </ul>
      <p v-if="data.total > data.rows.length" class="foot">{{ t('Showing the newest {0} of {1}. Filter to see the rest.', data.rows.length, data.total) }}</p>
      <p class="foot">{{ t('A download has every file and a sheet listing them.') }}</p>
    </template>
    <StateBlock v-else kind="empty" :title="filtered ? t('Nothing matches') : view === 'pay' ? t('Nothing to pay') : view === 'approve' ? t('Nothing to approve') : t('Nothing here yet')" />
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import StateBlock from '../../components/StateBlock.vue'
import { finance, financeZip } from '../../api'
import { saveBlob } from '../../lib/csv'
import { loadAlerts } from '../../lib/alerts'
import { CATEGORIES, TONE, rupees, on, kindOf, aboutOf } from '../../lib/finance'
import { session } from '../../session'
import { t, tv } from '../../i18n'

const route = useRoute()
const router = useRouter()
const user = session.user
const payer = user.role === 'Finance Team'
const manager = user.role === 'State Manager'
const national = !payer && !manager
const views = payer ? [{ value: 'pay', label: 'To pay' }, { value: 'paid', label: 'Paid' }]
  : [{ value: 'approve', label: national ? 'State managers to approve' : 'To approve' }, { value: 'all', label: national ? 'All states' : 'All' }]
const VERB = { approve: { method: 'approve', one: 'Approve', many: 'Approve {0}' }, pay: { method: 'mark_paid', one: 'Mark as paid', many: 'Mark {0} as paid' } }

// The tab lives in the address, so Back from a claim returns to the same list.
const view = computed(() => (views.some((v) => v.value === route.query.view) ? route.query.view : views[0].value))
const verb = computed(() => VERB[view.value])
const BLANK = { state: '', person: '', claim_type: '', category: '', status: '', month: '' }
const f = reactive({ ...BLANK })
const filtered = computed(() => Object.values(f).some(Boolean))
const args = () => ({ view: view.value, ...Object.fromEntries(Object.entries(f).filter(([, v]) => v)) })

const data = ref(null)
const error = ref('')
const failure = ref('')
const busy = ref(false)
const picked = ref(new Set())
const total = computed(() => data.value.rows.filter((r) => picked.value.has(r.name)).reduce((n, r) => n + r.amount, 0))

const open = (v) => router.replace({ query: { view: v } })
const clear = () => Object.assign(f, BLANK)
const toggle = (name) => {
  const next = new Set(picked.value)
  next.has(name) ? next.delete(name) : next.add(name)
  picked.value = next
}
const all = (e) => (picked.value = new Set(e.target.checked ? data.value.rows.map((r) => r.name) : []))

let ticket = 0
async function load() {
  const mine = ++ticket
  error.value = ''
  try {
    const fresh = await finance('claims', args())
    if (mine !== ticket) return
    data.value = fresh
    picked.value = new Set()
  } catch (e) {
    if (mine === ticket) error.value = e.message
  }
}

async function run(work) {
  busy.value = true
  failure.value = ''
  try {
    await work()
  } catch (e) {
    failure.value = e.message
  } finally {
    busy.value = false
  }
}
const doing = (method, names) => run(async () => {
  // What was on screen when they approved: a claim changed since is refused.
  const seen = Object.fromEntries(data.value.rows.filter((r) => names.includes(r.name)).map((r) => [r.name, r.modified]))
  await finance(method, method === 'approve' ? { names, seen } : { names })
  await load()
  if (!payer) loadAlerts().catch(() => {})
})
const save = (names) => run(async () =>
  saveBlob(`claims-${new Date().toLocaleDateString('en-CA')}.zip`, await financeZip({ ...args(), ...(names ? { names: JSON.stringify(names) } : {}) })))

watch(view, () => {
  clear()
  data.value = null
  load()
})
watch(f, load)
onMounted(load)
</script>

<style scoped src="./office.css"></style>
<style scoped>
.office-page { gap: 1.25rem; }
.tabs-row { display: flex; gap: 0.5rem; flex-wrap: wrap; }
.month { display: flex; align-items: center; gap: 0.5rem; }
.month input { min-width: 0; font-weight: 600; }
.picked { display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 0.75rem; min-height: 4rem; padding: 0.5rem 1rem; border-radius: 0.5rem; background: #f6f6f6; }
.picked label { display: flex; align-items: center; gap: 0.75rem; min-height: 2.75rem; font-weight: 600; }
.does { display: flex; gap: 0.75rem; }
input[type='checkbox'] { width: 1.375rem; height: 1.375rem; min-height: 0; margin: 0; flex: none; }
.claims { list-style: none; margin: 0; padding: 0; border: 1px solid var(--border); border-radius: 0.5rem; }
.claims li { display: flex; align-items: center; gap: 1rem; padding: 0.875rem 1rem; }
.claims li + li { border-top: 1px solid var(--border); }
.claims li.on { background: #e7f1f2; }
.claims li > div:not(.acts) { min-width: 0; display: flex; flex-direction: column; line-height: 1.4; overflow-wrap: anywhere; }
.who, .bank { flex: 1.1; }
.what { flex: 1.4; }
.when { flex: 0.8; }
.claims strong { font-weight: 600; }
.claims div > span { color: var(--muted-foreground); font-size: 0.875rem; }
.acts { display: flex; align-items: center; gap: 1rem; flex: none; }
.acts a, .acts .link { width: auto; min-height: 2.75rem; display: inline-flex; align-items: center; padding: 0; color: var(--primary); font-weight: 600; text-underline-offset: 3px; }
@media (max-width: 1100px) {
  .claims li { display: grid; grid-template-columns: auto 1fr auto; gap: 0.25rem 0.875rem; align-items: start; }
  .claims .who { grid-column: 2; }
  .claims .when { grid-column: 3; grid-row: 1; text-align: right; }
  .claims .what, .claims .bank, .claims .acts { grid-column: 2 / -1; }
  .claims .tag { grid-column: 2; justify-self: start; }
  .acts { gap: 0 1.5rem; flex-wrap: wrap; }
}
@media (max-width: 700px) { .does { width: 100%; } .does .btn { flex: 1; } }
</style>
