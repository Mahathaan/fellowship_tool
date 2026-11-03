// The design asks one "status" question; the Pre Litigation Support DocType keeps it
// as two fields: where the work stands (task_status) and how it ended (outcome).
export const STATUS = [
  { value: 'open', label: 'Open', task_status: 'Open', outcome: 'Ongoing' },
  { value: 'progress', label: 'In progress', task_status: 'In Progress', outcome: 'Ongoing' },
  { value: 'resolved', label: 'Resolved', task_status: 'Completed', outcome: 'Closed' },
  { value: 'litigation', label: 'Moved to litigation', task_status: 'Completed', outcome: 'Moved to Litigation' },
]

export const YES_NO = [
  { value: 'Yes', label: 'Yes' },
  { value: 'No', label: 'No' },
]

// The request goes first and waits for a State Manager's approval; the action
// taken is added to the same record once it is approved.
export function blankDraft() {
  return {
    client: '',
    client_name: '',
    support_requested: '',
    partner_organisation: '',
    date_of_request: '',
  }
}

export function blankAction(request = '') {
  return {
    request, // the approved Pre Litigation Support this action belongs to
    client_name: '',
    support_requested: '',
    action_taken: '',
    documents: [],
    status: '',
    follow_up_required: '',
    follow_up_date: '',
  }
}

export function check(step, d) {
  const e = {}
  const need = (field, message) => {
    if (!String(d[field] ?? '').trim()) e[field] = message
  }
  if (step === 'request') {
    need('client', 'Choose the client, or add a new one.')
    need('support_requested', 'Describe the help the client asked for.')
    need('date_of_request', 'Choose the date the client asked for help.')
  }
  if (step === 'action') {
    need('action_taken', 'Describe what you did.')
    need('status', 'Choose where this stands.')
  }
  return e
}

export function toDoc(d, user) {
  return {
    fellow: user,
    client: d.client,
    client_name: d.client_name,
    date_of_request: d.date_of_request,
    partner_organisation: d.partner_organisation || null,
    support_requested: d.support_requested,
  }
}

export function toActionDoc(d) {
  const status = STATUS.find((s) => s.value === d.status) || STATUS[0]
  const follow = d.follow_up_required === 'Yes'
  return {
    action_taken: d.action_taken,
    task_status: status.task_status,
    outcome: status.outcome,
    follow_up_required: d.follow_up_required || '',
    follow_up_date: follow ? d.follow_up_date || null : null,
  }
}
