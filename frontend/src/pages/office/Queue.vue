<!-- Every record waiting for this manager's check, oldest first. -->
<template>
  <div class="office-page">
    <div class="head">
      <div>
        <h1>{{ t('Waiting for validation') }}</h1>
        <p v-if="kind !== UPDATES" class="sub">{{ t(total === 1 ? '1 record · oldest first' : '{0} records · oldest first', total) }}</p>
      </div>
    </div>
    <p v-if="done" class="callout ok" role="status">
      {{ done === 'validated' ? t('“{0}” validated.', title) : t('“{0}” sent back to the fellow.', title) }}
      <RouterLink v-if="record" :to="`/office/records/${record}`">{{ t('Open the record') }}</RouterLink>
    </p>

    <div class="filters" role="group" :aria-label="t('Kind of record')">
      <button v-for="k in KINDS" :key="k.value" type="button" class="chip" :aria-pressed="kind === k.value" @click="show(k.value)">{{ t(k.label) }}</button>
    </div>

    <StateBlock v-if="error" kind="error" :message="error" @retry="load" />
    <StateBlock v-else-if="kind === UPDATES ? !updates : !rows" kind="loading" />
    <template v-else-if="kind === UPDATES">
      <p class="sub">{{ t('These need no approval. Open a case to read more or leave a comment.') }}</p>
      <table v-if="updates.length" v-cards class="table">
        <thead><tr><th>{{ t('Client') }}</th><th>{{ t('Fellow') }}</th><th>{{ t('Hearing date') }}</th><th>{{ t('What happened in court?') }}</th><th>{{ t('Next date') }}</th><th></th></tr></thead>
        <tbody>
          <tr v-for="u in updates" :key="u.name" class="clickable" @click="$router.push(caseLink(u))">
            <td class="strong">{{ u.client_name }}</td>
            <td>{{ u.fellow_name }}</td>
            <td>{{ date(u.hearing) }}</td>
            <td class="said">{{ u.text }}</td>
            <td>{{ u.next_date ? date(u.next_date) : '—' }}</td>
            <td><RouterLink :to="caseLink(u)" @click.stop>{{ t('Open case') }}</RouterLink></td>
          </tr>
        </tbody>
      </table>
      <StateBlock v-else kind="empty" :title="t('No case updates yet.')" />
    </template>
    <template v-else>
      <table v-if="shown.length" v-cards class="table">
        <thead><tr><th>{{ t('Record') }}</th><th>{{ t('Type') }}</th><th>{{ t('Fellow') }}</th><th>{{ t('District') }}</th><th>{{ t('Submitted') }}</th><th>{{ t('Waiting') }}</th><th></th></tr></thead>
        <tbody>
          <tr v-for="r in shown" :key="r.doctype + r.name" class="clickable" @click="$router.push(checkLink(r))">
            <td class="strong">{{ r.title || r.name }}</td>
            <td>{{ t(TYPE[r.kind]) }}</td>
            <td>{{ r.fellow_name }}</td>
            <td>{{ r.district }}</td>
            <td>{{ fmt(new Date(String(r.creation).replace(' ', 'T')), { day: 'numeric', month: 'short' }) }}</td>
            <td><span v-if="wait(r) >= 5" class="tag warn">{{ waitLabel(r) }}</span><template v-else>{{ waitLabel(r) }}</template></td>
            <td><RouterLink :to="checkLink(r)" @click.stop>{{ t('Review') }}</RouterLink></td>
          </tr>
        </tbody>
      </table>
      <StateBlock v-else kind="empty" icon="check" :title="t('Nothing is waiting for you')" :message="central ? t('Records State Managers file themselves appear here.') : t('Records your fellows submit appear here.')" />
    </template>
    <p v-if="kind !== UPDATES" class="foot">{{ t('Records you send back move to the fellow until they fix and resubmit them.') }}</p>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import StateBlock from '../../components/StateBlock.vue'
import { office, caseUpdates } from '../../api'
import { seen } from '../../lib/seen'
import { DOCTYPE_SLUG } from '../../lib/records'
import { session } from '../../session'
import { t, fmt, day } from '../../i18n'

const route = useRoute()
const router = useRouter()
const central = session.user.role === 'Central Team'
const done = route.query.done
const title = route.query.title
const record = route.query.record
const UPDATES = 'updates'
const KINDS = [
  { value: '', label: 'All types' }, { value: 'awareness', label: 'Awareness' }, { value: 'counselling', label: 'Counselling' },
  { value: 'prelitigation', label: 'Pre-litigation' }, { value: 'onboarding', label: 'Onboarding' }, { value: 'activity', label: 'Activities' },
  { value: UPDATES, label: 'Case updates' },
]
const TYPE = { awareness: 'Awareness session', activity: 'Activity', counselling: 'Counselling', prelitigation: 'Pre-litigation', onboarding: 'Onboarding' }
const rows = ref(null)
const total = ref(0)
const updates = ref(null)
// In the address, so Back from a record returns to the same list.
const kind = ref(route.query.kind || '')
const error = ref('')
const shown = computed(() => (rows.value || []).filter((r) => !kind.value || r.kind === kind.value))
const checkLink = (r) => `/office/validate/${DOCTYPE_SLUG[r.doctype]}/${encodeURIComponent(r.name)}`
const wait = (r) => Math.max(0, Math.floor((Date.now() - new Date(String(r.waiting_since || r.creation).replace(' ', 'T'))) / 864e5))
const waitLabel = (r) => (wait(r) === 0 ? t('Today') : t(wait(r) === 1 ? '1 day' : '{0} days', wait(r)))

const caseLink = (u) => `/office/cases/${encodeURIComponent(u.case)}`
const date = (d) => fmt(day(d), { day: 'numeric', month: 'short', year: 'numeric' })
function show(value) {
  kind.value = value
  router.replace({ query: value ? { kind: value } : {} })
  if (value === UPDATES && !updates.value) load()
}

async function load() {
  error.value = ''
  try {
    if (kind.value === UPDATES) await seen('case-updates', () => caseUpdates('recent'), (res) => { updates.value = res })
    await seen('queue', () => office('queue'), (res) => {
      rows.value = res.records
      total.value = res.total
    })
  } catch (e) {
    error.value = e.message
  }
}
onMounted(load)
</script>

<style scoped src="./office.css"></style>
<style scoped>
.ok { color: var(--success); font-weight: 600; }
.ok a { margin-left: 0.5rem; color: var(--primary); text-underline-offset: 3px; }
.said { max-width: 24rem; }
</style>
