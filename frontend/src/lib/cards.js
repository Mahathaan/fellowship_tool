// v-cards on a table: gives every cell its column's name, so office.css can lay
// the rows out as cards on a phone without a second copy of the markup.
const label = (table) => {
  table.dataset.cards = ''
  const names = [...table.querySelectorAll('thead th')].map((th) => th.textContent.trim())
  for (const row of table.querySelectorAll('tbody tr'))
    [...row.children].forEach((td, i) => { if (td.dataset.label !== names[i]) td.dataset.label = names[i] || '' })
}
export const cards = { mounted: label, updated: label }
