import { reactive } from 'vue'
import { whoAmI } from './api'
import { forgetAll } from './lib/seen'
import { setLanguage } from './i18n'

// Login-flow state, and who is signed in.
export const session = reactive({
  mobile: '',
  channel: 'whatsapp',
  otpLength: 6,
  resendAfter: 30,
  user: null,
  checked: false,
})

// The last answer to "who am I", kept on the phone so the app opens at once, with
// or without signal. A signed-out answer from the server clears it.
const KEPT = 'fellowship.user'
const kept = () => {
  try {
    return JSON.parse(localStorage.getItem(KEPT) || 'null')
  } catch {
    return null
  }
}
const keep = (user) => {
  try {
    if (user) localStorage.setItem(KEPT, JSON.stringify(user))
    else localStorage.removeItem(KEPT)
  } catch {}
}
export async function forgetUser() {
  keep(null)
  await forgetAll()
}

function enter(user) {
  session.user = user
  session.checked = true
  setLanguage(user.lang, user.messages)
}

// The app opens as whoever used it last, and the server confirms it meanwhile.
export async function loadUser() {
  if (session.checked) return session.user
  const known = kept()
  if (known) {
    enter(known)
    confirm(known)
    return known
  }
  const user = await whoAmI().catch(() => null)
  if (user) {
    remember(user)
    enter(user)
  }
  session.checked = true
  return user
}

// They answered: not asked again, even before the server is next reached.
export function asked() {
  session.user.ask_whatsapp = false
  keep({ ...session.user })
}

function remember({ csrf_token, ...user }) {
  window.csrf_token = csrf_token
  keep(user)
}

async function confirm(known) {
  try {
    const user = await whoAmI(known.version)
    user.messages ??= known.messages
    if (user.user !== known.user) await forgetUser()
    remember(user)
    // Someone else, a new role or another language: start again as that.
    if (['user', 'role', 'state', 'lang'].some((k) => user[k] !== known[k])) window.location.reload()
    else {
      Object.assign(session.user, user)
      setLanguage(user.lang, user.messages)
    }
  } catch (e) {
    if (e.status !== 401 && e.status !== 403) return // no signal, or the server is busy
    await forgetUser()
    window.location.replace('/fellowship/login')
  }
}

export const pretty = (ten) => (ten ? `+91 ${ten.slice(0, 5)} ${ten.slice(5)}` : '')
