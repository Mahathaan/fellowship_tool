// "Due in 2 days", "Due today", "Overdue" — the badge on a question with a due date.
export function dueBadge(due, t) {
  if (!due) return null
  const today = new Date(new Date().toLocaleDateString('en-CA'))
  const n = Math.round((new Date(due) - today) / 864e5)
  if (n < 0) return { label: t('Overdue'), tone: 'bad' }
  if (n === 0) return { label: t('Due today'), tone: 'draft' }
  if (n <= 3) return { label: t(n === 1 ? 'Due tomorrow' : 'Due in {0} days', n), tone: 'draft' }
  return { label: t('Assigned'), tone: 'info' }
}
