<!-- Every record the fellow has made: drafts and unsent ones from the phone first,
     then what the server holds, searchable and filtered by kind. -->
<template>
  <main class="screen records">
    <header>
      <h1>{{ t('My records') }}</h1>
      <p v-if="total !== null" class="intro">{{ t(total === 1 ? '1 record' : '{0} records', total) }}</p>
    </header>

    <OfflineBanner :waiting="waiting.length" />

    <div class="search">
      <Icon name="search" />
      <input v-model="search" type="search" class="box" :placeholder="t('Search by client, venue or topic')"
        :aria-label="t('Search records')" enterkeyhint="search" />
    </div>

    <div class="chips" role="group" :aria-label="t('Kind of record')">
      <button v-for="k in KINDS" :key="k.value" type="button" class="chip" :aria-pressed="kind === k.value"
        @click="kind = k.value">{{ t(k.label) }}</button>
    </div>
    <div class="chips" role="group" :aria-label="t('Status')">
      <button v-for="s in SHOW" :key="s.value" type="button" class="chip" :aria-pressed="show === s.value"
        @click="show = s.value">{{ t(s.label) }}</button>
    </div>

    <section v-if="(show === 'all' || show === 'drafts') && myDrafts.length">
      <h2 class="section-title">{{ t('Drafts · {0}', myDrafts.length) }}</h2>
      <ul class="rows">
        <li v-for="r in myDrafts" :key="r.id">
          <RecordRow :to="{ path: `/add/${r.kind}`, query: { draft: r.id } }" :title="r.title || t('Untitled')"
            :sub="sub(r)" :status="{ label: 'Draft', tone: 'draft' }" />
        </li>
      </ul>
    </section>

    <section v-if="(show === 'all' || show === 'waiting') && myWaiting.length">
      <h2 class="section-title">{{ t('Waiting to sync · {0}', myWaiting.length) }}</h2>
      <ul class="rows">
        <li v-for="r in myWaiting" :key="r.id">
          <RecordRow :title="r.title || t('Untitled')" :sub="sub(r)" :note="r.error"
            :status="{ label: r.error ? 'Not sent' : 'Waiting to sync', tone: r.error ? 'bad' : 'neutral' }" />
        </li>
      </ul>
    </section>

    <template v-if="show === 'all' || show === 'flagged'">
      <StateBlock v-if="error && !rows.length" kind="error" :title="t('Couldn’t load your records')" :message="error" @retry="load()" />
      <p v-if="stale" class="note">{{ t('No signal. Showing the records loaded last time.') }}</p>

      <section v-for="g in groups" :key="g.title">
        <h2 class="section-title">{{ t(g.title) }}</h2>
        <ul class="rows">
          <li v-for="r in g.rows" :key="r.doctype + r.name">
            <RecordRow :to="`/records/${r.slug}/${encodeURIComponent(r.name)}`" :title="r.title" :sub="sub(r)" :status="badge(r)" />
          </li>
        </ul>
      </section>

      <StateBlock v-if="loading && !rows.length" kind="loading" :message="t('Loading your records…')" />
      <StateBlock v-else-if="!error && !loading && !rows.length && !myDrafts.length && !myWaiting.length" kind="empty"
        :title="search ? t('Nothing matches “{0}”', search) : t(EMPTY[0])"
        :message="search ? t('Check the spelling, or try a client’s name or a venue.') : t(EMPTY[1])">
        <RouterLink v-if="!search && show !== 'flagged' && !overseer" to="/add" class="button primary">+ {{ t('Add new record') }}</RouterLink>
      </StateBlock>
      <button v-if="rows.length < total && !loading" type="button" class="primary outline more" @click="load(true)">
        {{ t('Show more') }}
      </button>
    </template>
  </main>
</template>

<script setup>
import { ref, computed, watch, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import Icon from '../../components/Icon.vue'
import RecordRow from '../../components/RecordRow.vue'
import StateBlock from '../../components/StateBlock.vue'
import OfflineBanner from '../../components/OfflineBanner.vue'
import { listRecords, isOffline } from '../../api'
import * as store from '../../lib/store'
import { KIND_LABEL, badge, draftSummary, outboxSummary, groupByWhen } from '../../lib/records'
import { t, fmt, day } from '../../i18n'
import { session } from '../../session'

const KINDS = [
  { value: '', label: 'All' },
  { value: 'awareness', label: 'Awareness' },
  { value: 'counselling', label: 'Counselling' },
  { value: 'prelitigation', label: 'Pre-litigation' },
  { value: 'onboarding', label: 'Onboarding' },
  { value: 'activity', label: 'Activities' },
  { value: 'video', label: 'Videos' },
]
const SHOW = [
  { value: 'all', label: 'Any status' },
  { value: 'drafts', label: 'Drafts' },
  { value: 'flagged', label: 'Flagged' },
  { value: 'waiting', label: 'Waiting to sync' },
]
const route = useRoute()
const PAGE = 30
// Managers, coordinators and the central team see their fellows' records here, not their own.
const overseer = session.user?.role !== 'Samvidhaan Fellow'
const EMPTY_FOR = {
  fellow: {
    flagged: ['Nothing to fix', 'Records your state manager sends back will appear here.'],
    any: ['No records yet', 'When you plan a session or add a client, it will show here.'],
  },
  overseer: {
    flagged: ['Nothing flagged', 'Records you send back to a fellow stay here until they fix them.'],
    any: ['No records here yet', 'Records your fellows add will show here.'],
  },
}
const EMPTY = computed(() => EMPTY_FOR[overseer ? 'overseer' : 'fellow'][show.value === 'flagged' ? 'flagged' : 'any'])
const CACHE = 'records:last'

const search = ref('')
const kind = ref(KINDS.some((k) => k.value === route.query.kind) ? route.query.kind : '')
const show = ref('all')
const rows = ref([])
const total = ref(null)
const loading = ref(false)
const error = ref('')
const stale = ref(false)
const drafts = ref([])
const waiting = ref([])

// A draft that adds to a record belongs with that kind of record.
const PART_OF = { 'prelitigation-action': 'prelitigation', 'awareness-report': 'awareness' }
const sameKind = (k) => !kind.value || (PART_OF[k] || k) === kind.value
const matches = (r) => !search.value.trim() || (r.title || '').toLowerCase().includes(search.value.trim().toLowerCase())
const myDrafts = computed(() => drafts.value.filter((r) => sameKind(r.kind) && matches(r)))
const myWaiting = computed(() => waiting.value.filter((r) => sameKind(r.kind) && matches(r)))
const groups = computed(() => groupByWhen(rows.value, fmt, day))

const sub = (r) =>
  [t(KIND_LABEL[r.kind] || r.kind), r.date && fmt(day(r.date), { day: 'numeric', month: 'short' })].filter(Boolean).join(' · ')

let ticket = 0
async function load(more = false) {
  const mine = ++ticket
  loading.value = true
  error.value = ''
  const args = {
    kind: kind.value || null,
    search: search.value.trim() || null,
    status: show.value === 'flagged' ? 'flagged' : null,
    start: more ? rows.value.length : 0,
    limit: PAGE,
  }
  const plain = !args.kind && !args.search && !args.status && !args.start
  try {
    const res = await listRecords(args)
    if (mine !== ticket) return
    rows.value = more ? [...rows.value, ...res.records] : res.records
    total.value = res.total
    stale.value = false
    if (plain) store.set(CACHE, res).catch(() => {})
  } catch (e) {
    if (mine !== ticket) return
    const cached = plain && isOffline(e) ? await store.get(CACHE).catch(() => null) : null
    if (cached) {
      rows.value = cached.records
      total.value = cached.total
      stale.value = true
    } else {
      error.value = e.message
      if (!more) rows.value = []
    }
  } finally {
    if (mine === ticket) loading.value = false
  }
}

async function loadLocal() {
  const read = async (prefix) => (await Promise.all((await store.keys(prefix)).map((k) => store.get(k)))).filter(Boolean)
  drafts.value = (await read('draft:')).sort((a, b) => b.updated - a.updated).map(draftSummary)
  waiting.value = (await read('outbox:')).filter((e) => e.doctype !== 'Client').map(outboxSummary)
}

let timer
watch(search, () => {
  clearTimeout(timer)
  timer = setTimeout(() => load(), 350)
})
watch(kind, () => load())
// Only the flagged view asks the server something different.
watch(show, (now, before) => {
  if (now === 'flagged' || before === 'flagged') load()
})

onMounted(() => {
  load()
  loadLocal().catch(() => {})
})
</script>

<style scoped>
.records { gap: 1.5rem; padding-bottom: 2rem; min-height: 0; }
.search { position: relative; display: flex; }
.search .box { padding-left: 3.25rem; font-size: 1rem; }
.search svg { position: absolute; left: 1.125rem; top: 50%; translate: 0 -50%; color: var(--muted-foreground); pointer-events: none; }
.chips { display: flex; flex-wrap: wrap; gap: 0.5rem; margin-top: -0.5rem; }
.chip {
  width: auto;
  min-height: 2.75rem;
  padding: 0.5rem 0.875rem;
  border: 1px solid var(--primary);
  border-radius: 999px;
  background: var(--background);
  color: var(--primary);
  font-family: var(--font-label);
  font-weight: 600;
  font-size: 0.9375rem;
}
.chip[aria-pressed='true'] { background: var(--primary); color: var(--primary-foreground); }
section { display: flex; flex-direction: column; gap: 0.25rem; }
.rows { list-style: none; margin: 0; padding: 0; }
.rows li + li { border-top: 1px solid var(--border); }
.empty { color: var(--muted-foreground); padding: 0.5rem 0; }
.more { min-height: 3.25rem; }
.button { display: flex; align-items: center; justify-content: center; width: 100%; min-height: 3.5rem; margin-top: 0.75rem; border-radius: 0.625rem; background: var(--primary); color: var(--primary-foreground); font-weight: 700; text-decoration: none; }
</style>
