import { CATEGORIES } from '../../lib/finance'

const today = () => new Date().toLocaleDateString('en-CA')

export const blankInvoice = (account) => ({ invoice_date: '', files: [], account })
export const blankClaim = (account) => ({ category: '', record_name: '', files: [], amount: '', account })

const common = (d, what) => ({
  ...(d.files.length ? {} : { files: what }),
  ...(d.account ? {} : { account: 'Choose where to pay you.' }),
})

export const checkInvoice = (_step, d) => ({
  ...(!d.invoice_date ? { invoice_date: 'Enter the date on the invoice.' } : d.invoice_date > today() ? { invoice_date: 'The invoice date cannot be in the future.' } : {}),
  ...common(d, 'Add the invoice.'),
})

export const askOf = (category) => CATEGORIES.find((c) => c.value === category)?.ask
export const checkClaim = (_step, d) => ({
  ...(d.category ? {} : { category: 'Choose what the bills were for.' }),
  ...(askOf(d.category) && !d.record_name ? { record_name: 'Choose the record.' } : {}),
  ...(Number(d.amount) > 0 ? {} : { amount: 'Enter the total of the bills.' }),
  ...common(d, 'Add at least one bill.'),
})

const files = (d) => d.files.map((f) => ({ field: 'bills', key: f.key, name: f.name }))
export const invoiceEntry = (d) => ({
  doctype: 'Finance Claim', doc: { claim_type: 'Invoice', invoice_date: d.invoice_date, account: d.account }, files: files(d), done: {},
})
export const claimEntry = (d) => ({
  doctype: 'Finance Claim',
  doc: {
    claim_type: 'Reimbursement', category: d.category, amount: Number(d.amount), account: d.account,
    record_name: askOf(d.category) ? d.record_name : null,
  },
  files: files(d),
  done: {},
})
