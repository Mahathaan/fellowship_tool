// Reference lists (partners, districts, recent sessions), kept on the phone for offline forms.
import { ref } from 'vue'
import { getList } from '../api'

export function cachedList(key, doctype, fields, filters, map = (r) => r) {
  const list = ref(read(key))
  getList(doctype, fields, filters)
    .then((rows) => {
      list.value = rows.map(map)
      localStorage.setItem(key, JSON.stringify(list.value))
    })
    .catch(() => {})
  return list
}

function read(key) {
  try {
    return JSON.parse(localStorage.getItem(key) || '[]')
  } catch {
    return []
  }
}

export const partnerList = () => cachedList('partners', 'Partner Organisation', ['name'], null, (r) => r.name)
