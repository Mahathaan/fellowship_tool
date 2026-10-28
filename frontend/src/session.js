import { reactive } from 'vue'
import { whoAmI } from './api'

// Login-flow state, and who is signed in.
export const session = reactive({
  mobile: '',
  channel: 'whatsapp',
  otpLength: 6,
  resendAfter: 30,
  user: null,
  checked: false,
})

export async function loadUser() {
  if (!session.checked) {
    session.user = await whoAmI().catch(() => null)
    session.checked = true
  }
  return session.user
}

export const pretty = (ten) => (ten ? `+91 ${ten.slice(0, 5)} ${ten.slice(5)}` : '')
