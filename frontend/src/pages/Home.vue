<template>
  <main class="screen home">
    <header>
      <h1>{{ t('Namaste, {0}', firstName) }}</h1>
      <p class="intro">{{ [tv(user.role), tv(user.state)].filter(Boolean).join(' · ') }}</p>
    </header>

    <WhatsAppAsk />

    <ul v-if="attention.approvals.length" class="notices">
      <li v-for="a in attention.approvals" :key="a.name" class="notice" :class="a.approval_status === 'Approved' ? 'good' : 'bad'" role="status">
        <span class="text">
          <strong>{{ a.approval_status === 'Approved' ? t('Request approved') : t('Request not approved') }}</strong>
          <span>{{ t('Pre-litigation support for {0}', a.client_name) }}{{ a.decided_by_name ? ` · ${t('by {0}', a.decided_by_name)}` : '' }}</span>
        </span>
        <RouterLink v-if="a.approval_status === 'Approved'" class="act" :to="actionLink(a.name)" @click="dismissApproval(a.name)">
          {{ t('Add action taken') }}
        </RouterLink>
        <button v-else type="button" class="link" @click="dismissApproval(a.name)">{{ t('OK') }}</button>
      </li>
    </ul>

    <RouterLink to="/add" class="add">
      <Icon name="plus" />
      {{ t('Add new record') }}
    </RouterLink>
    <RouterLink to="/clients" class="clients-link">{{ t('My clients') }}<Icon name="chevron" :size="20" /></RouterLink>

    <OutboxNotice />

    <p v-if="error" class="error" role="alert">
      {{ error }}
      <button class="link" type="button" @click="load">{{ t('Try again') }}</button>
    </p>

    <section v-if="queue">
      <div class="section-head">
        <h2 class="section-title">{{ t('Waiting for validation') }}</h2>
        <RouterLink v-if="queue.length" to="/validate" class="more">{{ t('See all {0}', queue.length) }}</RouterLink>
      </div>
      <ul v-if="queue.length" class="rows">
        <li v-for="r in queue.slice(0, 3)" :key="r.doctype + r.name">
          <RouterLink :to="`/validate/${SLUG[r.doctype]}/${encodeURIComponent(r.name)}`" class="record">
            <span class="text">
              <strong>{{ r.title || r.name }}</strong>
              <span class="muted small">{{ waitingLine(r, t, KIND_LABEL) }}</span>
            </span>
            <span class="status info">{{ t('Review') }}</span>
          </RouterLink>
        </li>
      </ul>
      <p v-else class="empty">{{ t('Nothing is waiting for you.') }}</p>
    </section>

    <section v-if="attention.overdue.length">
      <div class="section-head">
        <h2 class="section-title">{{ t('Case updates due') }}</h2>
        <RouterLink v-if="attention.overdue_total > 3" to="/alerts" class="more">{{ t('See all {0}', attention.overdue_total) }}</RouterLink>
      </div>
      <ul class="rows">
        <li v-for="o in attention.overdue.slice(0, 3)" :key="o.name">
          <RouterLink :to="{ path: '/add/case-update', query: { case: o.name } }" class="record">
            <span class="text">
              <strong>{{ o.client_name }}</strong>
              <span class="muted small">{{ [t('hearing on {0}', fmt(day(o.hearing), { day: 'numeric', month: 'short' })), o.court].filter(Boolean).join(' · ') }}</span>
            </span>
            <span class="status bad">{{ t('Overdue') }}</span>
          </RouterLink>
        </li>
      </ul>
    </section>

    <section v-if="toAct.length">
      <h2 class="section-title">{{ t('Waiting for you') }}</h2>
      <ul class="rows">
        <li v-for="r in toAct" :key="r.name">
          <RouterLink :to="actionLink(r.name)" class="record">
            <span class="text">
              <strong>{{ r.client_name || r.name }}</strong>
              <span class="muted small">{{ t('Approved · add what you did') }}</span>
            </span>
            <Icon name="chevron" class="muted" />
          </RouterLink>
        </li>
      </ul>
    </section>

    <section v-if="!error" :aria-busy="!data">
      <div class="section-head">
        <h2 class="section-title">{{ t('Upcoming · next 7 days') }}</h2>
        <RouterLink to="/calendar" class="more">{{ t('Calendar') }}</RouterLink>
      </div>
      <ul v-if="upcoming.length" class="rows">
        <li v-for="e in upcoming" :key="e.doctype + e.name + e.kind" class="event">
          <span class="date" aria-hidden="true">
            <small>{{ fmt(day(e.date), { weekday: 'short' }) }}</small>
            <b>{{ day(e.date).getDate() }}</b>
          </span>
          <span class="text">
            <span class="kind">{{ t(KINDS[e.kind] || e.kind) }}</span>
            <span class="sr">{{ fmt(day(e.date), { weekday: 'long', day: 'numeric', month: 'long' }) }}</span>
            <strong>{{ e.title }}</strong>
            <span v-if="e.detail" class="muted">{{ e.detail }}</span>
          </span>
        </li>
      </ul>
      <p v-else-if="data" class="empty">{{ t('Nothing planned for the next 7 days.') }}</p>
    </section>

    <section v-if="data">
      <h2 class="section-title">{{ t('This month · {0}', fmt(new Date(), { month: 'long' })) }}</h2>
      <ul class="counts">
        <li v-for="c in counts" :key="c.label">
          <b>{{ c.value }}</b>
          <span>{{ t(c.label) }}</span>
        </li>
      </ul>
    </section>

    <section v-if="data">
      <div class="section-head">
        <h2 class="section-title">{{ t('Recent records') }}</h2>
        <RouterLink to="/records" class="more">{{ t('See all') }}</RouterLink>
      </div>
      <ul v-if="drafts.length || data.recent.length" class="rows">
        <li v-for="r in drafts" :key="r.id">
          <RouterLink :to="{ path: `/add/${r.kind}`, query: { draft: r.id } }" class="record">
            <span class="text">
              <strong>{{ r.title }}</strong>
              <span class="muted small">{{ t(DRAFT_KINDS[r.kind]) }}{{ r.date ? ` · ${fmt(day(r.date), { day: 'numeric', month: 'short' })}` : '' }}</span>
            </span>
            <span class="status draft">{{ t('Draft') }}</span>
          </RouterLink>
        </li>
        <li v-for="r in data.recent.slice(0, Math.max(0, 4 - drafts.length))" :key="r.doctype + r.name">
          <component :is="SLUG[r.doctype] ? 'RouterLink' : 'div'" :to="SLUG[r.doctype] && `/records/${SLUG[r.doctype]}/${encodeURIComponent(r.name)}`" class="record">
            <span class="text">
              <strong>{{ r.title || r.name }}</strong>
              <span class="muted small">{{ t(kindOf(r)) }}{{ r.date ? ` · ${fmt(day(r.date), { day: 'numeric', month: 'short' })}` : '' }}</span>
            </span>
            <span v-if="badge(r)" class="status" :class="badge(r).tone">{{ t(badge(r).label) }}</span>
          </component>
        </li>
      </ul>
      <p v-else class="empty">{{ t('No records yet. Use Add new record to make your first one.') }}</p>
    </section>
  </main>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import Icon from '../components/Icon.vue'
import OutboxNotice from '../components/OutboxNotice.vue'
import WhatsAppAsk from '../components/WhatsAppAsk.vue'
import { dashboard } from '../api'
import { attention, dismissApproval } from '../lib/alerts'
import { seen } from '../lib/seen'
import * as store from '../lib/store'
import { session } from '../session'
import { waitingLine, KIND_LABEL } from '../lib/records'
import { t, fmt, day, tv } from '../i18n'

// Where a recent record opens in the Records tab.
const SLUG = {
  'LLP Session': 'session',
  'Client Counselling': 'counselling',
  'Pre Litigation Support': 'prelitigation',
  'New Client Onboarding': 'onboarding',
  'Video Documentation': 'video',
}
const KINDS = { session: 'Awareness session', hearing: 'Hearing', follow_up: 'Follow-up' }
const DOCTYPES = {
  'LLP Session': 'Awareness session',
  'Client Counselling': 'Client counselling',
  'New Client Onboarding': 'New client onboarding',
  'Pre Litigation Support': 'Pre-litigation',
  'Video Documentation': 'Video',
  'Ask Nyaaya Question': 'Ask Nyaaya question',
}
// A session that is not an awareness session was logged as an additional activity.
const kindOf = (r) =>
  r.doctype === 'LLP Session' && r.kind_of_engagement && !/awareness session/i.test(r.kind_of_engagement)
    ? 'Additional activity'
    : DOCTYPES[r.doctype] || r.doctype
// "Pending" is how the server spells "waiting for the state manager".
const STATUS = {
  Pending: { label: 'Submitted', tone: 'neutral' },
  Flagged: { label: 'Flagged', tone: 'bad' },
  Validated: { label: 'Validated', tone: 'good' },
}

// A pre-litigation request waits for a manager's approval before its validation
// matters; until it is approved (or turned down) that is what the fellow sees.
const APPROVAL = {
  Pending: { label: 'Waiting for approval', tone: 'neutral' },
  Approved: { label: 'Approved', tone: 'good' },
  Rejected: { label: 'Not approved', tone: 'bad' },
}
function badge(r) {
  if (r.validation_status === 'Flagged') return STATUS.Flagged
  if (r.doctype === 'Pre Litigation Support' && r.validation_status !== 'Validated' && APPROVAL[r.approval_status]) {
    return APPROVAL[r.approval_status]
  }
  return STATUS[r.validation_status]
}

const DRAFT_KINDS = {
  awareness: 'Awareness session',
  'awareness-report': 'Session report',
  invoice: 'Invoice',
  reimbursement: 'Reimbursement',
  counselling: 'Client counselling',
  prelitigation: 'Pre-litigation support',
  'prelitigation-action': 'Pre-litigation · action taken',
  onboarding: 'New client onboarding',
  activity: 'Additional activity',
  video: 'Video',
}

const user = session.user
const drafts = ref([])
const firstName = (user.full_name || '').split(' ')[0]
const data = ref(null)
const error = ref('')

const upcoming = computed(() => data.value?.upcoming || [])
// Only State Managers and Coordinators get a queue from the server.
const queue = computed(() => data.value?.pending_validations || null)
// Approved pre-litigation requests whose action the fellow has not added yet,
// less any already filled in on this phone and waiting to send.
const toAct = computed(() => (data.value?.prelitigation_to_act || []).filter((r) => !startedAction.value.includes(r.name)))
const startedAction = ref([])
const actionLink = (name) => {
  const draft = drafts.value.find((x) => x.kind === 'prelitigation-action' && x.request === name)
  return { path: '/add/prelitigation-action', query: draft ? { draft: draft.id } : { request: name } }
}
const counts = computed(() => {
  const s = data.value.stats
  return [
    { label: 'Awareness sessions', value: s.sessions_this_month },
    { label: 'Counselling', value: s.counsellings_this_month },
    { label: 'Pre-litigation', value: s.prelitigation_this_month ?? s.prelitigation_open },
    { label: 'Cases in court', value: s.cases_open },
  ]
})

async function load() {
  error.value = ''
  try {
    await seen('home', dashboard, (v) => { data.value = v })
  } catch (e) {
    error.value = e.message
  }
}
// Unfinished forms live on the phone; they lead the list until submitted.
async function loadDrafts() {
  const all = await Promise.all((await store.keys('draft:')).map((k) => store.get(k)))
  drafts.value = all
    .filter(Boolean)
    .sort((a, b) => b.updated - a.updated)
    .map((x) => ({ id: x.id, kind: x.kind, request: x.d.request, date: x.d.date || x.d.deadline || x.d.date_of_counselling || x.d.date_of_request || x.d.date_of_allotment, title: x.d.venue || x.d.video_title || x.d.topic || x.d.client_name || t('Untitled') }))
  // An action already written and sent from this phone, still in the outbox.
  const waiting = await Promise.all((await store.keys('outbox:')).map((k) => store.get(k)))
  startedAction.value = waiting.filter((e) => e?.update && e.doctype === 'Pre Litigation Support').map((e) => e.name)
}

onMounted(() => {
  load()
  loadDrafts().catch(() => {})
})
</script>

<style scoped>
.home { gap: 2rem; padding-bottom: 2rem; min-height: 0; }

.clients-link { display: flex; align-items: center; justify-content: space-between; min-height: 3.25rem; padding: 0 1rem; margin-top: -1rem; border: 1px solid var(--border); border-radius: 0.625rem; color: var(--foreground); font-weight: 600; text-decoration: none; }
.clients-link svg { color: var(--primary); }
.add {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 0.625rem;
  min-height: 4rem;
  padding: 1.125rem 1.25rem;
  border-radius: 0.625rem;
  background: var(--primary);
  color: var(--primary-foreground);
  font-size: 1.25rem;
  font-weight: 700;
  text-decoration: none;
}
.add:hover { background: #105e6a; }

section { display: flex; flex-direction: column; gap: 0.25rem; }
.section-head { display: flex; align-items: center; justify-content: space-between; }
.more { color: var(--primary); font-weight: 600; text-underline-offset: 3px; padding: 0.5rem 0; }

.rows { list-style: none; margin: 0; padding: 0; }
.rows li + li { border-top: 1px solid var(--border); }
.event, .record { display: flex; gap: 1rem; padding: 0.875rem 0; }
.record { align-items: center; gap: 0.75rem; }

.date {
  flex-shrink: 0;
  width: 3.5rem;
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 0.375rem 0;
  border-radius: 0.5rem;
  background: var(--secondary);
}
.date small { color: var(--muted-foreground); font-size: 0.875rem; font-weight: 600; line-height: 1.3; }
.date b { font-size: 1.25rem; line-height: 1.2; }

.text { flex: 1; min-width: 0; display: flex; flex-direction: column; gap: 2px; line-height: 1.4; }
.text strong { font-weight: 600; }
.record strong { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.kind { font-family: var(--font-label); font-weight: 500; font-size: 0.875rem; line-height: 1.5; color: var(--primary); }
.muted { color: var(--muted-foreground); }
.small { font-size: 0.875rem; }

.counts {
  list-style: none;
  margin: 0.5rem 0 0;
  padding: 0;
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 1rem;
}
.counts li {
  display: flex;
  flex-direction: column;
  gap: 2px;
  padding: 0.875rem 1rem;
  border: 1px solid var(--primary);
  border-radius: 5px;
}
.counts b { font-family: var(--font-serif); font-size: 1.5rem; line-height: 1.3; }
.counts span { color: var(--muted-foreground); font-size: 0.875rem; line-height: 1.4; overflow-wrap: anywhere; }

.status {
  flex-shrink: 0;
  padding: 2px 0.5rem;
  border: 1px solid currentColor;
  border-radius: 4px;
  font-size: 0.875rem;
  font-weight: 600;
  line-height: 1.4;
}
.status.neutral { color: var(--muted-foreground); }
.status.good { color: var(--success); }
.status.bad { color: var(--danger); }
.status.draft { color: var(--warning); }
.status.info { color: var(--primary); }

.rows a.record { color: inherit; text-decoration: none; }

.notices { list-style: none; margin: 0; padding: 0; display: flex; flex-direction: column; gap: 0.5rem; }
.notice {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  padding: 0.75rem 0.75rem 0.75rem 1rem;
  border-radius: 0.625rem;
  border-left: 4px solid currentColor;
  background: var(--muted);
}
.notice.good { color: var(--success); }
.notice.bad { color: var(--danger); }
.notice .text { flex: 1; display: flex; flex-direction: column; gap: 0.125rem; min-width: 0; }
.notice strong { font-size: 1rem; }
.notice .text span { color: var(--foreground); font-size: 0.875rem; }
.notice button, .notice .act { flex: none; }
.notice .act { color: var(--primary); font-weight: 700; text-underline-offset: 3px; padding: 0.5rem 0; }
.empty { color: var(--muted-foreground); padding: 0.875rem 0; }
.sr { position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%); white-space: nowrap; }
</style>
