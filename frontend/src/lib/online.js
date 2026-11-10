// Whether the phone thinks it has a connection, kept live for any screen.
import { reactive } from 'vue'

export const online = reactive({ value: typeof navigator === 'undefined' ? true : navigator.onLine })
if (typeof window !== 'undefined') {
  window.addEventListener('online', () => (online.value = true))
  window.addEventListener('offline', () => (online.value = false))
}
