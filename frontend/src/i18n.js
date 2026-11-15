// Every visible string goes through t() so the app can run in Nyaaya's 21 languages.
// Translations come from Frappe (bootstrap returns them for the user's language).
import { reactive } from 'vue'

const messages = reactive({})
let locale = 'en-IN'

export function t(text, ...args) {
  return (messages[text] || text).replace(/\{(\d+)\}/g, (m, i) => args[i] ?? m)
}

// A value saved from a list of options ("Female", "Pending", "Women, Students")
// is shown in the reader's language; free text has no entry and stays as typed.
export function tv(value) {
  if (value == null || value === '') return value
  const s = String(value)
  if (messages[s]) return messages[s]
  for (const sep of [', ', ' · ']) if (s.includes(sep)) return s.split(sep).map(tv).join(sep)
  return s
}

export function setLanguage(lang, dict) {
  Object.assign(messages, dict || {})
  if (lang) {
    locale = lang === 'en' ? 'en-IN' : lang
    document.documentElement.lang = lang
  }
}

// Dates arrive as "YYYY-MM-DD"; read them as local days, not UTC midnights.
export function day(iso) {
  const [y, m, d] = String(iso).slice(0, 10).split('-').map(Number)
  return new Date(y, m - 1, d)
}

// A record without a date (or with a bad one) shows nothing instead of breaking the screen.
export const fmt = (date, opts) => (date instanceof Date && !isNaN(date) ? new Intl.DateTimeFormat(locale, opts).format(date) : '')
