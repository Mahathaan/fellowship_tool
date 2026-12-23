import { reactive } from 'vue'
import { whoAmI, isOffline } from './api'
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

// The last answer to "who am I", kept on the phone so the app opens without
// signal. A signed-out answer from the server clears it; no signal keeps it.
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
export const forgetUser = () => {
  keep(null)
  try {
    localStorage.removeItem('finance')
  } catch {}
}

export async function loadUser() {
  if (!session.checked) {
    try {
      session.user = await whoAmI()
      keep(session.user)
    } catch (e) {
      session.user = isOffline(e) ? kept() : null
      if (!session.user) keep(null)
    }
    if (session.user) setLanguage(session.user.lang, session.user.messages)
    session.checked = true
  }
  return session.user
}

export const pretty = (ten) => (ten ? `+91 ${ten.slice(0, 5)} ${ten.slice(5)}` : '')
