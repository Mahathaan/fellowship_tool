<!-- What needs the fellow, newest first: decisions on requests, comments, hearings
     today or tomorrow, and records their manager has validated. -->
<template>
  <main class="screen alerts">
    <h1>{{ t('Alerts') }}</h1>

    <p v-if="error" class="error" role="alert">
      {{ error }} <button class="link" type="button" @click="load">{{ t('Try again') }}</button>
    </p>
    <p v-else-if="!attention.loaded" class="empty" aria-busy="true">{{ t('Loading…') }}</p>

    <section v-for="g in groups" :key="g.title">
      <h2 class="section-title">{{ t(g.title) }}</h2>
      <ul class="list">
        <li v-for="a in g.items" :key="a.key">
          <component :is="a.to ? RouterLink : 'div'" :to="a.to" class="alert" @click="a.onOpen && a.onOpen()">
            <Icon :name="a.icon" class="icon" :class="a.tone" />
            <span class="text">
              <span class="head"><strong>{{ a.title }}</strong><span v-if="g.fresh" class="new">{{ t('New') }}</span></span>
              <span class="body">{{ a.body }}</span>
              <span v-if="a.when" class="when">{{ a.when }}</span>
            </span>
          </component>
        </li>
      </ul>
    </section>

    <p v-if="attention.loaded && !error && !groups.length" class="empty">{{ t('Nothing needs your attention right now.') }}</p>
  </main>
</template>

<script setup>
import { ref, computed, onMounted, onBeforeUnmount } from 'vue'
import { RouterLink } from 'vue-router'
import Icon from '../../components/Icon.vue'
import { attention, loadAlerts, dismissApproval } from '../../lib/alerts'
import { KIND_LABEL, DOCTYPE_SLUG, recordLink, waitingLine } from '../../lib/records'
import { session } from '../../session'
import { t, fmt, day } from '../../i18n'

const isFellow = session.user?.role === 'Samvidhaan Fellow'

const SEEN = 'alerts:seen'
const error = ref('')
let lastSeen = ''
try { lastSeen = localStorage.getItem(SEEN) || '' } catch {}
// On a first visit, only the last two days count as new.
const firstVisit = new Date(Date.now() - 2 * 864e5).toISOString().slice(0, 19).replace('T', ' ')
const openedAt = new Date().toISOString().slice(0, 19).replace('T', ' ')

const stamp = (s) => new Date(String(s).replace(' ', 'T'))
const todayIso = new Date().toLocaleDateString('en-CA')
function when(s) {
  if (!s) return ''
  const d = stamp(s)
  const date = d.toLocaleDateString('en-CA')
  const yesterday = new Date(Date.now() - 864e5).toLocaleDateString('en-CA')
  const time = String(s).length > 10 ? fmt(d, { hour: 'numeric', minute: '2-digit' }) : ''
  if (date === todayIso) return [t('Today'), time].filter(Boolean).join(', ')
  if (date === yesterday) return [t('Yesterday'), time].filter(Boolean).join(', ')
  return fmt(d, { day: 'numeric', month: 'short' })
}
// waitingLine looks labels up by the form's slug, and a session's slug there is 'awareness'.
const KIND_LABEL_BY_SLUG = { ...KIND_LABEL, session: KIND_LABEL.awareness }
const kindOf = (doctype) => t(KIND_LABEL[DOCTYPE_SLUG[doctype]] || doctype).toLowerCase()
const quote = (s, n = 90) => (s.length > n ? `${s.slice(0, n - 1)}…` : s)

const items = computed(() => {
  const out = []
  for (const a of attention.approvals) {
    const ok = a.approval_status === 'Approved'
    out.push({
      key: 'a' + a.name, fresh: true, at: a.approval_decided_on,
      icon: ok ? 'check' : 'cross', tone: ok ? 'good' : 'bad',
      title: ok ? t('Request approved') : t('Request not approved'),
      body: [t('Pre-litigation support for {0}', a.client_name), a.decided_by_name && t('by {0}', a.decided_by_name)].filter(Boolean).join(' · ') +
        (ok ? `. ${t('Add what you did.')}` : ''),
      to: ok ? { path: '/add/prelitigation-action', query: { request: a.name } } : recordLink('Pre Litigation Support', a.name),
      onOpen: () => dismissApproval(a.name),
    })
  }
  for (const w of attention.waiting) {
    out.push({
      key: 'w' + w.doctype + w.name, fresh: true, at: w.waiting_since || w.creation, icon: 'alert', tone: 'info',
      title: t('Record waiting for your check'),
      body: waitingLine(w, t, KIND_LABEL_BY_SLUG),
      to: `/validate/${DOCTYPE_SLUG[w.doctype]}/${encodeURIComponent(w.name)}`,
    })
  }
  if (attention.applications) {
    out.push({
      key: 'apps', fresh: true, at: `${todayIso} 00:00:00`, icon: 'alert', tone: 'info',
      title: t(attention.applications === 1 ? '1 person asked to join as a fellow' : '{0} people asked to join as fellows', attention.applications),
      body: t('Approve or reject them under Fellows.'), to: '/office/fellows/applications',
    })
  }
  if (attention.finance.to_approve) {
    out.push({
      key: 'pay', fresh: true, at: `${todayIso} 00:00:00`, icon: 'alert', tone: 'info',
      title: t(attention.finance.to_approve === 1 ? '1 claim to approve' : '{0} claims to approve', attention.finance.to_approve),
      body: t('Invoices and reimbursements waiting for you.'), to: '/office/finance',
    })
  }
  if (attention.finance.sent_back) {
    out.push({
      key: 'back', fresh: true, at: `${todayIso} 00:00:00`, icon: 'flag', tone: 'bad',
      title: t(attention.finance.sent_back === 1 ? '1 claim was sent back to you' : '{0} claims were sent back to you', attention.finance.sent_back),
      body: t('Fix it so it can be paid.'), to: '/finance',
    })
  }
  if (attention.partners) {
    out.push({
      key: 'partners', fresh: true, at: `${todayIso} 00:00:00`, icon: 'alert', tone: 'info',
      title: t(attention.partners === 1 ? '1 new partner name to review' : '{0} new partner names to review', attention.partners),
      body: t('Add them to the list, merge them or remove them.'), to: '/office/partners',
    })
  }
  for (const f of attention.flagged) {
    out.push({
      key: 'f' + f.doctype + f.name, fresh: true, at: f.flagged_on, icon: 'flag', tone: 'bad',
      title: t('Record flagged'),
      body: f.flagged_by_name
        ? t(f.fields === 1 ? '{0} flagged 1 field in “{2}”.' : '{0} flagged {1} fields in “{2}”.', f.flagged_by_name, f.fields, f.title)
        : t('“{0}” needs fixing.', f.title),
      to: recordLink(f.doctype, f.name),
    })
  }
  for (const q of attention.questions) {
    const changes = q.status === 'Needs Revision'
    out.push({
      key: 'q' + q.name, fresh: true, at: q.modified, icon: changes ? 'comment' : 'alert', tone: changes ? 'bad' : 'info',
      title: changes ? t('Changes requested on your answer') : t('New question assigned'),
      body: [q.by_name && (changes ? t('{0} reviewed your answer.', q.by_name) : t('{0} assigned you an Ask Nyaaya question.', q.by_name)),
        q.due_date && t('Due {0}.', fmt(day(q.due_date), { day: 'numeric', month: 'short' }))].filter(Boolean).join(' ') || `“${quote(q.question, 70)}”`,
      to: `/ask/${encodeURIComponent(q.name)}`,
    })
  }
  for (const c of attention.comments) {
    out.push({
      key: 'c' + c.name, fresh: true, at: c.posted_at, icon: 'comment', tone: 'info',
      title: t('New comment'), body: `${c.author_name}: “${quote(c.comment_text)}”`,
      to: recordLink(c.parent_doctype, c.parent_name),
    })
  }
  if (isFellow) {
    for (const o of attention.overdue) {
      out.push({
        key: 'o' + o.name, fresh: true, at: `${todayIso} 00:00:00`, icon: 'calendar', tone: 'bad',
        title: t('Add your case update'),
        body: [o.client_name, t('hearing on {0}', fmt(day(o.hearing), { day: 'numeric', month: 'short' })), o.court].filter(Boolean).join(' · '),
        to: { path: '/add/case-update', query: { case: o.name } },
      })
    }
  } else if (attention.overdue_total) {
    out.push({
      key: 'overdue', fresh: true, at: `${todayIso} 00:00:00`, icon: 'calendar', tone: 'bad',
      title: t(attention.overdue_total === 1 ? '1 hearing without an update' : '{0} hearings without an update', attention.overdue_total),
      body: t('The hearing date has passed and nobody has said what happened.'), to: '/office/hearings-due',
    })
  }
  for (const h of attention.hearings) {
    out.push({
      // Sorted as of this morning, after anything that arrived today.
      key: 'h' + h.doctype + h.name, fresh: true, at: `${todayIso} 00:00:00`, icon: 'calendar', tone: 'amber',
      title: h.date === todayIso ? t('Hearing today') : t('Hearing tomorrow'),
      body: [h.title, h.detail].filter(Boolean).join(' · '),
      to: recordLink(h.doctype, h.name),
    })
  }
  for (const v of attention.validated) {
    out.push({
      key: 'v' + v.doctype + v.name, fresh: v.validated_on > (lastSeen || firstVisit), at: v.validated_on, icon: 'check', tone: 'good',
      title: t('Record validated'),
      body: v.validated_by_name
        ? t('“{0}” ({1}) was validated by {2}.', v.title, kindOf(v.doctype), v.validated_by_name)
        : t('“{0}” ({1}) was validated.', v.title, kindOf(v.doctype)),
      to: recordLink(v.doctype, v.name),
    })
  }
  // What is true all day, like a hearing or a count, has no time it was "posted".
  return out.map((a) => ({ ...a, when: String(a.at).endsWith(' 00:00:00') ? '' : when(a.at) }))
    .sort((x, y) => String(y.at).localeCompare(String(x.at)))
})

const groups = computed(() => {
  const fresh = items.value.filter((a) => a.fresh)
  const earlier = items.value.filter((a) => !a.fresh)
  return [
    fresh.length && { title: 'New', fresh: true, items: fresh },
    earlier.length && { title: 'Earlier', fresh: false, items: earlier },
  ].filter(Boolean)
})

async function load() {
  error.value = ''
  try {
    await loadAlerts()
  } catch (e) {
    error.value = e.message
  }
}

let timer
const refresh = () => document.visibilityState === 'visible' && load()
onMounted(() => {
  load()
  timer = setInterval(refresh, 120000)
  document.addEventListener('visibilitychange', refresh)
})
// What was on screen has been seen; next time it moves to Earlier.
onBeforeUnmount(() => {
  clearInterval(timer)
  document.removeEventListener('visibilitychange', refresh)
  try { localStorage.setItem(SEEN, openedAt) } catch {}
})
</script>

<style scoped>
.alerts { gap: 1.75rem; padding-bottom: 2rem; min-height: 0; }
section { display: flex; flex-direction: column; gap: 0.5rem; }
.list { list-style: none; margin: 0; padding: 0; }
.list li + li { border-top: 1px solid var(--border); }
.alert { display: flex; gap: 0.875rem; padding: 1rem 0; color: inherit; text-decoration: none; }
.icon { flex: none; margin-top: 1px; }
.icon.good { color: var(--success); }
.icon.bad { color: var(--danger); }
.icon.info { color: var(--primary); }
.icon.amber { color: var(--warning); }
.text { flex: 1; min-width: 0; display: flex; flex-direction: column; gap: 3px; line-height: 1.45; }
.head { display: flex; align-items: center; gap: 0.5rem; flex-wrap: wrap; }
.head strong { font-weight: 700; }
.new { padding: 0 0.4rem; border: 1px solid var(--primary); border-radius: 4px; color: var(--primary); font-size: 0.8125rem; font-weight: 600; line-height: 1.5; }
.body { color: var(--muted-foreground); overflow-wrap: anywhere; }
.when { color: var(--muted-foreground); font-size: 0.8125rem; }
.empty { color: var(--muted-foreground); }
</style>
