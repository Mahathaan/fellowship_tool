// Values are what the Client Counselling DocType stores; labels are what fellows read.
export const VENUE = [
  'CNLU Legal Aid Clinic', 'Didi Adhikaar Kendra', 'Legal Help Desk', 'Mukta Counselling Centre',
  'Court', 'Chamber/Office', 'Awareness Session', 'Field visit', 'Other',
].map((v) => ({ value: v, label: v }))

export const MODE = [
  { value: 'In-Person', label: 'In person' },
  { value: 'Phone', label: 'Phone' },
  { value: 'Online', label: 'Online' },
  { value: 'Other', label: 'Other' },
]

// The layer the client goes to next; stored as the follow-up the fellow chose.
export const NEXT = [
  { value: 'none', label: 'No further help needed' },
  { value: 'Follow-up counselling', label: 'Follow-up counselling' },
  { value: 'Pre-litigation support', label: 'Pre-litigation support' },
  { value: 'Take the case to court', label: 'Take the case to court' },
]

export function blankDraft() {
  return {
    client: '',
    client_name: '',
    date_of_counselling: '',
    partner_organisation: '',
    venue_location: '',
    venue_other: '',
    mode_of_interaction: '',
    mode_other: '',
    subject_matter: '',
    advice_given: '',
    next: '',
    follow_up_date: '',
  }
}

export function check(step, d) {
  const e = {}
  const need = (field, message) => {
    if (!String(d[field] ?? '').trim()) e[field] = message
  }
  if (step === 'details') {
    need('client', 'Choose the client, or add a new one.')
    need('date_of_counselling', 'Choose the date of the counselling.')
    if (d.venue_location === 'Other') need('venue_other', 'Describe where it happened.')
    if (d.mode_of_interaction === 'Other') need('mode_other', 'Describe how you met.')
  }
  if (step === 'advice') {
    need('subject_matter', 'Describe the problem.')
    need('advice_given', 'Describe the advice you gave.')
    need('next', 'Choose what happens next.')
  }
  return e
}

export function toDoc(d, user) {
  const follow = d.next && d.next !== 'none'
  return {
    fellow: user,
    client: d.client,
    client_name: d.client_name,
    date_of_counselling: d.date_of_counselling,
    partner_organisation: d.partner_organisation || null,
    venue_location: d.venue_location,
    venue_other: d.venue_location === 'Other' ? d.venue_other : '',
    mode_of_interaction: d.mode_of_interaction,
    mode_other: d.mode_of_interaction === 'Other' ? d.mode_other : '',
    subject_matter: d.subject_matter,
    advice_given: d.advice_given,
    follow_up_required: follow ? 'Yes' : 'No',
    follow_up_steps: follow ? d.next : '',
    follow_up_date: follow ? d.follow_up_date || null : null,
  }
}
