export const blankUpdate = (onboarding = '') => ({
  onboarding,
  hearing_date: '',
  update_comment: '',
  next_date: '',
  client_informed: '',
  documents: [],
})

export function checkUpdate(step, d) {
  const e = {}
  if (!d.onboarding) e.onboarding = 'Choose the case.'
  if (!d.hearing_date) e.hearing_date = 'Choose the date of the hearing.'
  if (!d.update_comment.trim()) e.update_comment = 'Describe what happened in court.'
  if (d.next_date && d.hearing_date && d.next_date <= d.hearing_date) e.next_date = 'The next date must be after this hearing.'
  return e
}

export const updateEntry = (user) => (d) => ({
  doctype: 'Case Status Update',
  doc: {
    fellow: user,
    onboarding: d.onboarding,
    hearing_date: d.hearing_date,
    update_comment: d.update_comment.trim(),
    next_date: d.next_date || null,
    client_informed: d.client_informed,
  },
  // The first file fills the record's Attach field; the rest stay attached to it.
  files: d.documents.map((f) => ({ field: 'document', key: f.key, name: f.name })),
  done: {},
})
