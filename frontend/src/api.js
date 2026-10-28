// Frappe's REST API. Same origin in production (served by Frappe) and in dev (Vite proxy).

export class ApiError extends Error {}

function csrf() {
  const t = window.csrf_token
  return t && !t.startsWith('{{') ? t : ''
}

// Frappe puts user-facing errors in _server_messages: a JSON list of JSON strings.
function message(body) {
  try {
    const first = JSON.parse(JSON.parse(body._server_messages)[0])
    return first.message
  } catch {
    return ''
  }
}

export async function call(method, args, { get = false } = {}) {
  let res
  try {
    res = await fetch(`/api/method/${method}`, {
      method: get ? 'GET' : 'POST',
      headers: {
        Accept: 'application/json',
        ...(get ? {} : { 'Content-Type': 'application/json' }),
        ...(csrf() ? { 'X-Frappe-CSRF-Token': csrf() } : {}),
      },
      body: get ? undefined : JSON.stringify(args || {}),
    })
  } catch {
    throw new ApiError('No connection. Check your signal and try again.')
  }
  const body = await res.json().catch(() => ({}))
  if (!res.ok) {
    throw new ApiError(
      message(body) ||
        (res.status === 429 ? 'Too many tries. Wait a minute and try again.' : 'Something went wrong. Try again.'),
    )
  }
  return body.message
}

const OTP = 'fellowship_tool.nyaaya_fellowship.otp'
export const sendCode = (mobile) => call(`${OTP}.send_otp`, { mobile })
export const verifyCode = (mobile, otp) => call(`${OTP}.verify_otp`, { mobile, otp })
export const whoAmI = () => call('fellowship_tool.nyaaya_fellowship.pwa.bootstrap', null, { get: true })
export const logout = () => call('logout')
