// Install prompt + offline shell. The service worker is served by Frappe at
// /fellowship-sw.js (www/fellowship-sw.js) so it can control the whole /fellowship scope.
import { ref } from 'vue'

export const canInstall = ref(false) // browser offered a native install prompt
export const hint = ref('') // browsers with no install event (iPhone, Firefox...): how-to text

let deferred = null
const KEY = 'install-prompt-dismissed'
const WEEK = 7 * 24 * 3600 * 1000

const standalone = () =>
  window.matchMedia('(display-mode: standalone)').matches || window.navigator.standalone === true

export function dismissed() {
  try {
    return Date.now() - Number(localStorage.getItem(KEY) || 0) < WEEK
  } catch {
    return false
  }
}

export function dismissInstall() {
  canInstall.value = false
  hint.value = ''
  try {
    localStorage.setItem(KEY, String(Date.now()))
  } catch {}
}

export async function install() {
  if (!deferred) return
  deferred.prompt()
  await deferred.userChoice.catch(() => {})
  deferred = null
  canInstall.value = false
}

export function setupPwa() {
  if (standalone()) return
  window.addEventListener('beforeinstallprompt', (e) => {
    e.preventDefault()
    deferred = e
    if (!dismissed()) canInstall.value = true
  })
  window.addEventListener('appinstalled', () => {
    deferred = null
    canInstall.value = false
  })
  // Only Chromium browsers send the install event. Anywhere else on a phone, after a
  // moment, say how to install from the browser's own menu.
  const ua = navigator.userAgent
  const ios = /iPad|iPhone|iPod/.test(ua) || (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1)
  const android = /Android/.test(ua)
  if (!ios && !android) return
  setTimeout(() => {
    if (canInstall.value || dismissed()) return
    hint.value = ios ? 'ios' : 'android'
  }, 3000)
}

// A newer build has taken over since this page was opened.
export let updated = false

export function registerServiceWorker() {
  if (!('serviceWorker' in navigator)) return
  // The very first worker also "takes over", from nothing.
  if (navigator.serviceWorker.controller) navigator.serviceWorker.addEventListener('controllerchange', () => { updated = true })
  window.addEventListener('load', () => {
    navigator.serviceWorker.register('/fellowship-sw.js', { scope: '/fellowship' }).catch(() => {})
  })
}
