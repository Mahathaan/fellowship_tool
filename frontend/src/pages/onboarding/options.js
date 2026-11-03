// Values are what the New Client Onboarding DocType stores; labels are what fellows read.
export const MODE = [
  { value: 'In-Person', label: 'In person' },
  { value: 'Mobile/Telephone', label: 'Phone' },
  { value: 'Referral', label: 'Referral' },
  { value: 'Didi Adhikar Kendra', label: 'Didi Adhikaar Kendra' },
  { value: 'CNLU Legal Aid Clinic', label: 'CNLU Legal Aid Clinic' },
  { value: 'Legal Help Desk', label: 'Legal Help Desk' },
  { value: 'Mukta Counselling Centre', label: 'Mukta Counselling Centre' },
  { value: 'Online', label: 'Online' },
  { value: 'Other', label: 'Other' },
]

// ASSUMPTION: the DocType keeps case type as free text and Nyaaya has not given a
// list. These are the kinds of case the programme takes up; "Other" stays free text.
export const CASE_TYPES = [
  'Maintenance (Section 125 CrPC)',
  'Domestic violence (PWDVA)',
  'Divorce or separation',
  'Child custody',
  'Dowry harassment',
  'Property or land dispute',
  'Unpaid wages',
  'Bail',
  'Consumer complaint',
  'Other',
].map((v) => ({ value: v, label: v }))

export function blankDraft() {
  return {
    client: '',
    client_name: '',
    date_of_allotment: '',
    case_referred_by: '',
    district: '',
    block_location: '',
    mode_of_interaction: '',
    mode_other: '',
    case_type: '',
    case_type_other: '',
    cnr_number: '',
    court_name: '',
    parties: '',
    case_stage: '',
    next_hearing_date: '',
    // Filled by the eCourts lookup only; kept so the record has them.
    case_number: '',
    date_of_filing: '',
    fetched: '', // 'found' | message from the lookup
    documents: [],
    consent_form: [],
    vakalatnama: [],
  }
}

export function check(step, d) {
  const e = {}
  const need = (field, message) => {
    if (!String(d[field] ?? '').trim()) e[field] = message
  }
  if (step === 'allotment') {
    need('client', 'Choose the client, or add a new one.')
    need('date_of_allotment', 'Choose the date the case was allotted.')
    need('district', 'Choose the district.')
    need('mode_of_interaction', 'Choose how the client reached you.')
    if (d.mode_of_interaction === 'Other') need('mode_other', 'Describe how the client reached you.')
  }
  if (step === 'court' && d.case_type === 'Other') need('case_type_other', 'Describe the case type.')
  return e
}

// "Sunita Kumari vs Ramesh Paswan" → the DocType's two sides.
export function splitParties(text) {
  const [petitioner, ...rest] = String(text || '').split(/\s+(?:vs\.?|v\.|versus)\s+/i)
  return { petitioner: (petitioner || '').trim(), respondent: rest.join(' vs ').trim() }
}
export const joinParties = (petitioner, respondent) => [petitioner, respondent].filter(Boolean).join(' vs ')

export function toDoc(d, user) {
  const yes = (list) => (list.length ? 'Yes' : '')
  return {
    fellow: user,
    client: d.client,
    client_name: d.client_name,
    date_of_allotment: d.date_of_allotment,
    case_referred_by: d.case_referred_by || '',
    district_block_location: d.district,
    block_location: d.block_location,
    mode_of_interaction: d.mode_of_interaction,
    mode_other: d.mode_of_interaction === 'Other' ? d.mode_other : '',
    case_type: d.case_type === 'Other' ? d.case_type_other : d.case_type,
    cnr_number: d.cnr_number.trim().toUpperCase(),
    court_name: d.court_name,
    case_number: d.case_number,
    date_of_filing: d.date_of_filing || null,
    case_stage: d.case_stage,
    next_hearing_date: d.next_hearing_date || null,
    ...splitParties(d.parties),
    documents_collected: d.documents.map((f) => f.name).join(', '),
    consent_form_signed: yes(d.consent_form),
    vakalatnama_executed: yes(d.vakalatnama),
  }
}
