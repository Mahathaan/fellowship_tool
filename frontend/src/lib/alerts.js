// What needs the fellow's attention, shared by the tab bar (the red dot) and Home
// (the notices), so clearing a notice clears the dot too.
import { reactive } from 'vue'
import { alerts, markApprovalSeen } from '../api'
import { seen } from './seen'

export const attention = reactive({ count: 0, approvals: [], comments: [], hearings: [], validated: [], flagged: [], questions: [], waiting: [], overdue: [], overdue_total: 0, validations: 0, partners: 0, applications: 0, finance: { to_approve: 0, sent_back: 0 }, loaded: false })

export const loadAlerts = () => (attention.loaded ? alerts().then(show) : seen('alerts', alerts, show))

function show(a) {
  attention.count = a.count
  attention.approvals = a.approvals || []
  attention.comments = a.comments || []
  attention.hearings = a.hearings || []
  attention.validated = a.validated || []
  attention.flagged = a.flagged || []
  attention.questions = a.questions || []
  attention.waiting = a.validations || []
  attention.validations = attention.waiting.length
  attention.partners = a.partners || 0
  attention.applications = a.applications || 0
  attention.finance = a.finance || { to_approve: 0, sent_back: 0 }
  attention.overdue = a.overdue || []
  attention.overdue_total = a.overdue_total || 0
  attention.loaded = true
}

// The fellow has read a decision on their pre-litigation request.
export async function dismissApproval(name) {
  const before = attention.approvals
  attention.approvals = before.filter((a) => a.name !== name)
  attention.count = Math.max(0, attention.count - 1)
  try {
    await markApprovalSeen(name)
  } catch {
    // Offline or refused: show it again rather than lose it.
    attention.approvals = before
    attention.count += 1
  }
}
