// An additional activity is an LLP Session whose kind of engagement is not an
// awareness session: a panel discussion, a stakeholder meeting, or something else.
// The kinds come from the Engagement Kind list Nyaaya edits in the desk.

// The same rule the server uses to decide when "who took part" is required.
export const isAwareness = (kind) => /awareness session/i.test(kind || '')

// Used until the phone has fetched the list once (first open with no signal).
export const FALLBACK = [
  { value: 'Panel Discussion Participation', label: 'Panel discussion' },
  { value: 'Stakeholder Meeting/Consultation/Roundtable discussion', label: 'Stakeholder meeting, consultation or roundtable' },
  { value: 'Other', label: 'Other' },
]

export function activityKinds(list) {
  const kinds = (list || []).filter((o) => !isAwareness(o.value)).map((o) => ({ value: o.value, label: o.label || o.value }))
  return kinds.length ? kinds : FALLBACK
}

export function blankDraft() {
  return {
    kind_of_engagement: '',
    kind_of_engagement_other: '',
    date: '',
    venue: '',
    partner_organisation: '',
    topic: '',
    files: [],
  }
}

export function check(step, d) {
  const e = {}
  const need = (field, message) => {
    if (!String(d[field] ?? '').trim()) e[field] = message
  }
  need('kind_of_engagement', 'Choose the type of activity.')
  if (d.kind_of_engagement === 'Other') need('kind_of_engagement_other', 'Describe the activity.')
  need('date', 'Choose the date of the activity.')
  need('venue', 'Enter where it happened.')
  need('topic', 'Describe what happened.')
  return e
}

// Logged after the event, so it is Conducted. State comes from the fellow on the server.
export function toDoc(d, user) {
  return {
    fellow: user,
    status: 'Conducted',
    kind_of_engagement: d.kind_of_engagement,
    kind_of_engagement_other: d.kind_of_engagement === 'Other' ? d.kind_of_engagement_other : '',
    session_date: d.date,
    venue: d.venue,
    partner_organisation: d.partner_organisation || null,
    topic: d.topic,
  }
}
