// Values are what the LLP Session DocType stores; labels are what fellows read.
export const KIND = [
  { value: 'Community Legal Awareness Session', label: 'Community legal awareness session' },
  { value: 'Community Champion Legal Awareness Session', label: 'Community champion session (e.g. Jeevika cadres, partner staff)' },
  { value: 'Panel Discussion Participation', label: 'Panel discussion' },
  { value: 'Stakeholder Meeting/Consultation/Roundtable discussion', label: 'Stakeholder meeting, consultation or roundtable' },
  { value: 'Other', label: 'Other' },
]

export const PROFILE = [
  { value: 'Students/Children', label: 'Students or children' },
  { value: "Women's group", label: "Women's group" },
  { value: 'Persons with disability', label: 'Persons with disability' },
  { value: 'Local Authorities', label: 'Local authorities' },
  { value: 'Senior Citizens', label: 'Senior citizens' },
  { value: 'SC/ST/OBC communities', label: 'SC/ST/OBC communities' },
  { value: 'Musahar community', label: 'Musahar community', state: 'Bihar' },
  { value: 'Community (Men, Women, Children- all together)', label: 'Community (men, women and children)' },
  { value: 'Other', label: 'Other' },
]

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

export const labelOf = (list, value) => list.find((o) => o.value === value)?.label || value || ''

export function blankDraft() {
  return {
    held: '',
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
export function toDoc(d, user) {
  const held = d.held === 'yes'
  const doc = {
    fellow: user,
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
  const follow = d.follow_up_required === 'Yes'
  return {
    ...doc,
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
