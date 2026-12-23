// Values are what the LLP Session DocType stores; labels are what fellows read.
// Kind of engagement and participants' profile come from the server (lib/formOptions).
export const FOLLOW_UP = [
  { value: 'Connect to Legal Aid', label: 'Connect to legal aid' },
  { value: 'Client counselling', label: 'Client counselling' },
  { value: 'Schedule follow-up session', label: 'Schedule a follow-up session' },
  { value: 'Refer to authority', label: 'Refer to an authority' },
  { value: 'Other', label: 'Other' },
]

export const HELD = [
  { value: 'no', label: "Not yet, I'm planning it" },
  { value: 'yes', label: 'Yes, I held it' },
]

export const YES_NO = [
  { value: 'Yes', label: 'Yes' },
  { value: 'No', label: 'No' },
]

// What a manager picks in "Who is running it" when the session is not their own.
export const RESOURCE = '__resource'

export const labelOf = (list, value) => list.find((o) => o.value === value)?.label || value || ''

export function blankDraft() {
  return {
    held: '',
    runner: '',
    resource_person: '',
    partner_organisation: '',
    point_of_contact: '',
    date: '',
    venue: '',
    topic: '',
    kind_of_engagement: '',
    kind_of_engagement_other: '',
    participants_profile: '',
    participants_profile_other: '',
    number_of_attendees: '',
    participant_learnings: '',
    follow_up_required: '',
    follow_up_steps: '',
    follow_up_steps_other: '',
    challenges_learnings: '',
    systemic_issues: '',
    photos: [],
    feedback_videos: [],
    attendance_sheet: [],
  }
}

// Field-by-field checks per step; the message says what to do, not what is wrong.
export function check(step, d) {
  const e = {}
  const need = (field, message) => {
    if (!String(d[field] ?? '').trim()) e[field] = message
  }
  if (step === 'details') {
    need('held', 'Choose whether the session has happened.')
    if (d.runner === RESOURCE) need('resource_person', 'Enter the name of the resource person.')
    need('date', 'Choose the date of the session.')
    need('venue', 'Enter where the session is held.')
    need('topic', 'Enter the topic of the session.')
  }
  if (step === 'scope') {
    need('kind_of_engagement', 'Choose the kind of engagement.')
    if (d.kind_of_engagement === 'Other') need('kind_of_engagement_other', 'Describe the kind of engagement.')
    need('participants_profile', 'Choose who took part.')
    if (d.participants_profile === 'Other') need('participants_profile_other', 'Describe who took part.')
  }
  if (step === 'outcome') {
    if (!/^\d+$/.test(String(d.number_of_attendees).trim())) e.number_of_attendees = 'Enter how many people attended, as a number.'
    if (d.follow_up_required === 'Yes') need('follow_up_steps', 'Choose the next step.')
    if (d.follow_up_steps === 'Other' && d.follow_up_required === 'Yes') need('follow_up_steps_other', 'Describe the next step.')
  }
  return e
}

// The draft as an LLP Session. State comes from the fellow on the server.
export function toDoc(d, user, state) {
  const held = d.held === 'yes'
  const doc = {
    // A manager planning for someone else names a fellow, or a resource person.
    fellow: d.runner && d.runner !== RESOURCE ? d.runner : user,
    ...(state ? { state } : {}),
    resource_person: d.runner === RESOURCE ? d.resource_person.trim() : '',
    status: held ? 'Conducted' : 'Planned',
    partner_organisation: d.partner_organisation || null,
    point_of_contact: d.point_of_contact,
    venue: d.venue,
    topic: d.topic,
    kind_of_engagement: d.kind_of_engagement,
    kind_of_engagement_other: d.kind_of_engagement === 'Other' ? d.kind_of_engagement_other : '',
    participants_profile: d.participants_profile,
    participants_profile_other: d.participants_profile === 'Other' ? d.participants_profile_other : '',
  }
  if (!held) return { ...doc, scheduled_date: `${d.date} 00:00:00` }
  return { ...doc, ...outcome(d) }
}

function outcome(d) {
  const follow = d.follow_up_required === 'Yes'
  return {
    session_date: d.date,
    number_of_attendees: Number(d.number_of_attendees),
    participant_learnings: d.participant_learnings,
    follow_up_required: d.follow_up_required,
    follow_up_steps: follow ? d.follow_up_steps : '',
    follow_up_steps_other: follow && d.follow_up_steps === 'Other' ? d.follow_up_steps_other : '',
    challenges_learnings: d.challenges_learnings,
    systemic_issues: d.systemic_issues,
  }
}

// Reporting a planned session: only what is new since the plan.
export function blankReport(session, venue, date) {
  const { number_of_attendees, participant_learnings, follow_up_required, follow_up_steps, follow_up_steps_other,
    challenges_learnings, systemic_issues, photos, feedback_videos, attendance_sheet } = blankDraft()
  return { session, venue, date, number_of_attendees, participant_learnings, follow_up_required, follow_up_steps,
    follow_up_steps_other, challenges_learnings, systemic_issues, photos, feedback_videos, attendance_sheet }
}

export function checkReport(step, d, today) {
  const e = check(step, d)
  if (step === 'outcome' && (!d.date || d.date > today)) e.date = 'Choose the day the session was held.'
  return e
}

export const toReportDoc = (d) => ({ status: 'Conducted', ...outcome(d) })
