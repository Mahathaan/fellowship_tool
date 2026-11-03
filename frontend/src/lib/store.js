// A tiny key-value store on IndexedDB. Drafts and unsent records live here,
// files included, so a fellow's work survives no signal and a closed tab.
const DB = 'fellowship'
const STORE = 'kv'

let opening
function db() {
  opening ||= new Promise((resolve, reject) => {
    const req = indexedDB.open(DB, 1)
    req.onupgradeneeded = () => req.result.createObjectStore(STORE)
    req.onsuccess = () => resolve(req.result)
    req.onerror = () => reject(req.error)
  })
  return opening
}

async function run(mode, fn) {
  const tx = (await db()).transaction(STORE, mode)
  const req = fn(tx.objectStore(STORE))
  return new Promise((resolve, reject) => {
    tx.oncomplete = () => resolve(req?.result)
    tx.onerror = () => reject(tx.error)
  })
}

export const get = (key) => run('readonly', (s) => s.get(key))
export const set = (key, value) => run('readwrite', (s) => s.put(value, key))
export const del = (key) => run('readwrite', (s) => s.delete(key))
export const keys = (prefix) =>
  run('readonly', (s) => s.getAllKeys(IDBKeyRange.bound(prefix, prefix + '￿')))

// crypto.randomUUID exists only on https and localhost; the app also runs over plain http on a LAN.
export const uid = () => Date.now().toString(36) + Math.random().toString(36).slice(2, 10)
