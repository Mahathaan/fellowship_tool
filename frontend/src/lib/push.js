// Web Push: the phone tells the server where to send, once, from My account.
import { call } from '../api'

const PUSH = 'fellowship_tool.nyaaya_fellowship.push'

export const supported = () => 'serviceWorker' in navigator && 'PushManager' in window && 'Notification' in window

const registration = () => navigator.serviceWorker.ready

// 'on', 'off', or 'blocked' when the person has refused notifications in the browser.
export async function state() {
  if (Notification.permission === 'denied') return 'blocked'
  const sub = await (await registration()).pushManager.getSubscription()
  return sub && Notification.permission === 'granted' ? 'on' : 'off'
}

// The server's key arrives as base64url; the browser wants bytes.
function bytes(b64) {
  const raw = atob((b64 + '='.repeat((4 - (b64.length % 4)) % 4)).replace(/-/g, '+').replace(/_/g, '/'))
  return Uint8Array.from(raw, (c) => c.charCodeAt(0))
}

const b64url = (buf) => btoa(String.fromCharCode(...new Uint8Array(buf))).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '')

export async function enable() {
  if ((await Notification.requestPermission()) !== 'granted') return 'blocked'
  const reg = await registration()
  const key = await call(`${PUSH}.public_key`, null, { get: true })
  const sub =
    (await reg.pushManager.getSubscription()) ||
    (await reg.pushManager.subscribe({ userVisibleOnly: true, applicationServerKey: bytes(key) }))
  await call(`${PUSH}.subscribe`, {
    endpoint: sub.endpoint,
    p256dh: b64url(sub.getKey('p256dh')),
    auth: b64url(sub.getKey('auth')),
    user_agent: navigator.userAgent,
  })
  return 'on'
}

export async function disable() {
  const sub = await (await registration()).pushManager.getSubscription()
  if (!sub) return 'off'
  await call(`${PUSH}.unsubscribe`, { endpoint: sub.endpoint })
  await sub.unsubscribe()
  return 'off'
}
