// The fellow's clients: the server's list kept on the phone, plus any added offline
// that are still waiting in the outbox (named "local:<id>" until the server names them).
import { ref } from 'vue'
import * as store from './store'
import { cachedList } from './lists'

const FIELDS = ['name', 'client_name', 'full_name', 'age', 'occupation', 'district', 'contact_number']

export function useClients() {
  const saved = cachedList('clients', 'Client', FIELDS, null)
  const pending = ref([])
  ;(async () => {
    for (const key of await store.keys('outbox:')) {
      const e = await store.get(key)
      if (e?.doctype === 'Client' && !e.name) pending.value.push({ name: `local:${e.id}`, ...e.doc })
    }
  })().catch(() => {})
  return { saved, pending }
}

// "34 · Brick kiln worker · Vaishali": districts are named "Bihar-Vaishali".
export const describe = (c) =>
  [c.age, c.occupation, (c.district || '').split('-').slice(1).join('-')].filter(Boolean).join(' · ')
