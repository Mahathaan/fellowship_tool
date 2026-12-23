// How a record is named and badged wherever it appears: home, records, detail.

// Where a record of each DocType opens in the Records tab.
export const DOCTYPE_SLUG = {
  'LLP Session': 'session',
  'Client Counselling': 'counselling',
  'Pre Litigation Support': 'prelitigation',
  'New Client Onboarding': 'onboarding',
  'Video Documentation': 'video',
}
export const recordLink = (doctype, name) =>
  DOCTYPE_SLUG[doctype] && name ? `/records/${DOCTYPE_SLUG[doctype]}/${encodeURIComponent(name)}` : null

// The app's kinds of record. A draft's kind is the form it came from.
export const KIND_LABEL = {
  awareness: 'Awareness session',
  'awareness-report': 'Session report',
  activity: 'Additional activity',
  counselling: 'Client counselling',
  prelitigation: 'Pre-litigation support',
  'prelitigation-action': 'Pre-litigation · action taken',
  onboarding: 'New client onboarding',
  'case-update': 'Case update',
  invoice: 'Invoice',
  reimbursement: 'Reimbursement',
  video: 'Video',
}

// Kind of a record waiting in the outbox, from its DocType.
const OUTBOX_KIND = {
  'Client Counselling': 'counselling',
  'Pre Litigation Support': 'prelitigation',
  'New Client Onboarding': 'onboarding',
  'Video Documentation': 'video',
  'Case Status Update': 'case-update',
  Client: 'client',
}
export function outboxKind(entry) {
  if (entry.doctype === 'Finance Claim') return entry.doc.claim_type.toLowerCase()
  if (entry.update) return entry.doctype === 'LLP Session' ? 'awareness-report' : 'prelitigation-action'
  if (entry.doctype === 'LLP Session') return /awareness session/i.test(entry.doc?.kind_of_engagement || '') ? 'awareness' : 'activity'
  return OUTBOX_KIND[entry.doctype] || entry.doctype
}

// "Pending" is how the server spells "waiting for the state manager".
const VALIDATION = {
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

export function badge(r) {
  if (r.validation_status === 'Flagged') return VALIDATION.Flagged
  if (r.doctype === 'Pre Litigation Support' && r.validation_status !== 'Validated') {
    if (r.needs_action) return { label: 'Add action taken', tone: 'info' }
    if (APPROVAL[r.approval_status]) return APPROVAL[r.approval_status]
  }
  if (r.doctype === 'LLP Session' && r.status === 'Planned') return { label: 'Planned', tone: 'info' }
  return VALIDATION[r.validation_status]
}

// What a draft is about and when, whichever form it came from.
export function draftSummary(x) {
  const d = x.d || {}
  return {
    id: x.id,
    kind: x.kind,
    request: d.request,
    updated: x.updated,
    date: d.date || d.hearing_date || d.deadline || d.date_of_counselling || d.date_of_request || d.date_of_allotment || '',
    title: d.venue || d.video_title || d.topic || d.client_name || '',
  }
}

export function outboxSummary(e) {
  const d = e.doc || {}
  return {
    id: e.id,
    kind: outboxKind(e),
    error: e.error,
    date: d.session_date || d.hearing_date || d.invoice_date || d.deadline || d.date_of_counselling || d.date_of_request || d.date_of_allotment || (d.scheduled_date || '').slice(0, 10),
    title: d.venue || d.video_title || d.client_name || e.name || '',
  }
}

// Headings for the list: what is still to come, this week, this month, then by month.
// Only planned work (a session or video not yet done) is "Coming up"; a record of
// something already done that carries a later date (usually a mistyped date)
// stays with this week's work instead of passing for a plan.
export function groupByWhen(rows, fmt, day) {
  const today = new Date()
  today.setHours(0, 0, 0, 0)
  const weekStart = new Date(today)
  weekStart.setDate(today.getDate() - ((today.getDay() + 6) % 7)) // Monday
  const monthStart = new Date(today.getFullYear(), today.getMonth(), 1)
  const groups = []
  for (const r of rows) {
    const date = r.date ? day(r.date) : null
    const title = !date
      ? 'No date'
      : date > today && r.status === 'Planned'
        ? 'Coming up'
        : date >= weekStart
          ? 'This week'
          : date >= monthStart
            ? 'Earlier this month'
            : fmt(date, { month: 'long', year: 'numeric' })
    const last = groups.at(-1)
    if (last && last.title === title) last.rows.push(r)
    else groups.push({ title, rows: [r] })
  }
  return groups
}

// "Awareness session · Asha Kumari · 5 days" for a record in the check queue.
export function waitingLine(r, t, labels) {
  const slug = r.doctype === 'LLP Session' ? 'awareness' : DOCTYPE_SLUG[r.doctype]
  const since = r.waiting_since || r.creation
  const days = since ? Math.max(0, Math.floor((Date.now() - new Date(String(since).replace(' ', 'T'))) / 864e5)) : null
  return [
    t(labels[slug] || r.doctype),
    r.fellow_name,
    days === null ? '' : days === 0 ? t('today') : t(days === 1 ? '1 day' : '{0} days', days),
  ].filter(Boolean).join(' · ')
}

// A client's stage, as the badge on their row shows it.
export const LAYER_LABEL = {
  Awareness: 'Awareness',
  Counselling: 'Counselling',
  'Pre-Litigation': 'Pre-litigation',
  Litigation: 'In court',
  Closed: 'Closed',
}
