// What the calendar screens share.
import { calendar } from '../api'
import { seen } from './seen'

export const iso = (d) => d.toLocaleDateString('en-CA')

// Resolves true when there is no signal and these are the events loaded last time.
export const loadRange = (from, to, fellow, show) =>
  seen(['calendar', from, to, fellow].filter(Boolean).join(':'), () => calendar(from, to, fellow), show)

// Amber is a hearing, grey a deadline, teal everything else.
export const tone = (kind) => (kind === 'hearing' ? 'amber' : kind === 'video' || kind === 'question' ? 'slate' : 'teal')
