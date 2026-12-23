// Cases of the fellow's state, kept on the phone so an update can be written in court without signal.
import { ref } from 'vue'
import { caseUpdates } from '../api'
import * as store from './store'

const KEY = 'cases:state'

export function useCases() {
  const cases = ref([])
  store.get(KEY).then((kept) => { if (kept && !cases.value.length) cases.value = kept }).catch(() => {})
  caseUpdates('cases').then((rows) => {
    cases.value = rows
    store.set(KEY, rows).catch(() => {})
  }).catch(() => {})
  return cases
}
