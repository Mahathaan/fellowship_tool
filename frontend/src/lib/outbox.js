// Finished records waiting to reach the server. A record is saved here first,
// then sent; with no signal it stays and goes out when the phone is back online.
import { reactive } from 'vue'
import * as store from './store'
import { insertDoc, uploadFile, setValue, isOffline } from '../api'

// `failed` counts waiting records the server or the phone refused; `error` is the latest reason.
export const outbox = reactive({ pending: 0, failed: 0, error: '', sending: false, progress: '' })

// entry: { id, doctype, doc, files: [{ field, key, name }] } — file blobs live at `key`.
// With `update: true` and a `name`, the doc's fields are written onto that existing record.
// Sends this record now if there is signal. Resolves 'sent' or 'queued'; a server
// refusal throws, and a record the server never accepted leaves the outbox.
export async function queue(entry) {
  // Submitting again after a failed send must carry on with the record the server already has.
  const prior = await store.get(`outbox:${entry.id}`)
  if (prior?.name && !entry.name) Object.assign(entry, { name: prior.name, applied: prior.applied })
  await store.set(`outbox:${entry.id}`, entry)
  await count()
  try {
    if (!navigator.onLine) return 'queued'
    await flush(entry.id) // anything this record depends on goes first
    await sendOnce(entry)
    return 'sent'
  } catch (e) {
    if (isOffline(e) || e instanceof Waiting) return 'queued'
    // Refused before the server kept anything: give it back to the form to fix.
    if (!entry.name || (entry.update && !entry.applied)) {
      await store.del(`outbox:${entry.id}`)
      throw e
    }
    // The server has the record and only its files are missing: keep them waiting, never ask for a resend.
    await store.set(`outbox:${entry.id}`, { ...entry, error: e.message })
    return 'queued'
  } finally {
    await count()
  }
}

// Everything still waiting. One refused record does not hold up the rest.
export async function flush(except) {
  if (outbox.sending || !navigator.onLine) return
  outbox.sending = true
  try {
    // Keep going while something got through: a sent client can unblock its counselling.
    for (let progress = true; progress; ) {
      progress = false
      for (const key of await store.keys('outbox:')) {
        const entry = await store.get(key)
        if (!entry || entry.id === except) continue
        try {
          if (entry.error) await store.set(key, { ...entry, error: '' })
          await sendOnce(entry)
          progress = true
        } catch (e) {
          if (isOffline(e)) return
          if (e instanceof Waiting) continue
          await store.set(key, { ...entry, error: e.message })
        }
      }
    }
  } finally {
    outbox.sending = false
    outbox.progress = ''
    await count()
  }
}

const inFlight = new Map()
function sendOnce(entry) {
  if (!inFlight.has(entry.id)) inFlight.set(entry.id, send(entry).finally(() => inFlight.delete(entry.id)))
  return inFlight.get(entry.id)
}

// A record made offline is referred to as "local:<id>" until the server names it,
// e.g. a counselling for a client added in the same trip with no signal.
class Waiting extends Error {}

async function resolve(doc) {
  const out = { ...doc }
  for (const [field, value] of Object.entries(doc)) {
    if (typeof value !== 'string' || !value.startsWith('local:')) continue
    out[field] = await store.get(`name:${value.slice(6)}`)
    if (!out[field]) throw new Waiting(field)
  }
  return out
}

async function send(entry) {
  // Insert once: a retry after a lost reply must not make a second record.
  if (!entry.name) {
    entry.name = (await insertDoc({ doctype: entry.doctype, ...(await resolve(entry.doc)) })).name
    await store.set(`name:${entry.id}`, entry.name)
    await store.set(`outbox:${entry.id}`, entry)
  }
  // Write once, like insert: a retry after a lost reply skips straight to the files.
  if (entry.update && !entry.applied) {
    await setValue(entry.doctype, entry.name, await resolve(entry.doc))
    entry.applied = true
    await store.set(`outbox:${entry.id}`, entry)
  }
  const firstUrl = {}
  for (const [i, f] of entry.files.entries()) {
    outbox.progress = `${i + 1}/${entry.files.length}`
    if (!f.url) {
      const blob = await store.get(f.key)
      f.url = blob ? (await uploadFile(blob, f.name, entry.doctype, entry.name, f.field)).file_url : ''
      await store.set(`outbox:${entry.id}`, entry)
    }
    firstUrl[f.field] ||= f.url
  }
  // Each Attach field holds one file; the rest stay attached to the record.
  const fields = Object.fromEntries(Object.entries(firstUrl).filter(([, url]) => url))
  if (Object.keys(fields).length) await setValue(entry.doctype, entry.name, fields)
  for (const f of entry.files) await store.del(f.key)
  await store.del(`outbox:${entry.id}`)
}

async function count() {
  const entries = await Promise.all((await store.keys('outbox:')).map((k) => store.get(k)))
  const failed = entries.filter((e) => e?.error)
  outbox.pending = entries.length
  outbox.failed = failed.length
  outbox.error = failed[0]?.error || ''
}

window.addEventListener('online', () => flush().catch(() => {}))
count().then(() => flush()).catch(() => {})
