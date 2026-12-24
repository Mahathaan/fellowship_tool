// What the calendar screens share: one range of events, kept for when there is no signal.
import { calendar, isOffline } from '../api'
import * as store from './store'

export const iso = (d) => d.toLocaleDateString('en-CA')

export async function loadRange(from, to, fellow) {
  const key = ['calendar', from, to, fellow].filter(Boolean).join(':')
  try {
    const events = await calendar(from, to, fellow)
    store.set(key, events).catch(() => {})
    return { events, stale: false }
  } catch (e) {
    const events = isOffline(e) ? await store.get(key).catch(() => null) : null
    if (!events) throw e
    return { events, stale: true }
  }
}

// Amber is a hearing, grey a deadline, teal everything else.
export const tone = (kind) => (kind === 'hearing' ? 'amber' : kind === 'video' || kind === 'question' ? 'slate' : 'teal')
