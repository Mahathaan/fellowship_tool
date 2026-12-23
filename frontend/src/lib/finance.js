// The caller's bank accounts, claims and claimable records. The last answer is
// kept on the phone so an invoice or a claim can be filled in without signal.
import { reactive } from 'vue'
import { finance } from '../api'
import { t, tv, fmt, day } from '../i18n'

const KEY = 'finance'
function kept() {
  try {
    return JSON.parse(localStorage.getItem(KEY) || '{}')
  } catch {
    return {}
  }
}

export const money = reactive({ accounts: [], claims: [], records: {}, ...kept(), fresh: false })

export async function loadMine() {
  Object.assign(money, await finance('mine'), { fresh: true })
  keep()
}
export async function loadRecords() {
  money.records = await finance('my_records')
  keep()
}
export function keep() {
  try {
    localStorage.setItem(KEY, JSON.stringify({ accounts: money.accounts, claims: money.claims, records: money.records }))
  } catch {}
}

// Each kind of thing that can be claimed, and what the second question asks.
export const CATEGORIES = [
  { value: 'Awareness session', label: 'Awareness session', ask: 'Which awareness session?' },
  { value: 'Client counselling', label: 'Client counselling', ask: 'Which counselling?' },
  { value: 'Relocation', label: 'Relocation' },
]

export const TONE = { Submitted: 'neutral', 'Sent back': 'bad', Approved: 'info', Paid: 'good' }

const short = { day: 'numeric', month: 'short' }
export const rupees = (n) => (n ? new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR', maximumFractionDigits: 2, minimumFractionDigits: n % 1 ? 2 : 0 }).format(n) : '')
export const on = (iso) => (iso ? fmt(day(iso), short) : '')
export const accountLabel = (a) => (a?.last_four ? `${a.account_name} ·· ${a.last_four}` : '—')
export const accountOptions = () => money.accounts.map((a) => ({ value: a.name, label: accountLabel(a) }))
export const kindOf = (c) => (c.claim_type === 'Invoice' ? t('Invoice') : tv(c.category))
export const aboutOf = (c) =>
  c.claim_type === 'Invoice' ? t('Dated {0}', fmt(day(c.invoice_date), { ...short, year: 'numeric' })) : c.about || t(c.file_count === 1 ? '1 file' : '{0} files', c.file_count)
