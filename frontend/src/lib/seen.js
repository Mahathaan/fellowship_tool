// The last answer of each screen, kept on the phone: shown at once while the current
// one is fetched. On a slow line that is the difference between now and seconds.
import * as store from './store'

const PREFIX = 'seen:'
let changes = 0

// Shows what was seen last, then what `load` brings. Resolves true when there was no
// signal and the old answer is what stays on the screen.
export async function seen(key, load, show) {
  const before = changes
  let fresh = false
  const old = store.get(PREFIX + key).catch(() => undefined).then((v) => {
    if (v !== undefined && !fresh) show(v)
    return v !== undefined
  })
  try {
    const v = await load()
    fresh = true
    show(v)
    if (before === changes) store.set(PREFIX + key, v).catch(() => {})
    return false
  } catch (e) {
    if (e.offline && (await old)) return true
    throw e
  }
}

export async function forgetSeen() {
  changes += 1
  await drop(PREFIX)
}

const drop = async (prefix) => {
  for (const key of await store.keys(prefix).catch(() => [])) await store.del(key).catch(() => {})
}

// Signing out: everything read from the server goes. Drafts and unsent records stay.
export async function forgetAll() {
  await forgetSeen()
  for (const prefix of ['calendar:', 'records:last', 'clients:last', 'cases:', 'account', 'resources']) await drop(prefix)
  for (const key of ['finance', 'clients']) try { localStorage.removeItem(key) } catch {}
}
