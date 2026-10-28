<template>
  <main class="screen">
    <button class="back secondary" type="button" @click="router.replace('/login')">← Back</button>

    <form class="form" novalidate @submit.prevent="submit()">
      <header>
        <h1>Verification code</h1>
        <p class="lede">
          We sent a {{ session.otpLength }}-digit code {{ where }} to
          <span class="number">{{ pretty(session.mobile) }}</span>.
        </p>
      </header>

      <div>
        <label for="code" class="label">Enter the code</label>
        <OtpBoxes
          id="code"
          v-model="code"
          :length="session.otpLength"
          :invalid="!!error"
          :describedby="error ? 'code-error' : undefined"
          @complete="submit"
          @update:model-value="error = ''"
        />
      </div>
      <p v-if="error" id="code-error" class="error" role="alert">{{ error }}</p>

      <p class="resend" aria-live="polite">
        <span v-if="wait > 0">Didn't get it? You can ask for a new code in {{ wait }}s.</span>
        <template v-else>
          Didn't get it?
          <button class="link" type="button" :disabled="busy" @click="resend">Send a new code</button>
        </template>
      </p>
      <p v-if="sentAgain" class="note" role="status">A new code is on its way.</p>

      <div class="bottom">
        <button class="primary" :disabled="code.length !== session.otpLength || busy">
          {{ busy ? 'Checking…' : 'Confirm' }}
        </button>
      </div>
    </form>
  </main>
</template>

<script setup>
import { ref, computed, onMounted, onBeforeUnmount } from 'vue'
import { useRouter } from 'vue-router'
import OtpBoxes from '../components/OtpBoxes.vue'
import { sendCode, verifyCode } from '../api'
import { session, pretty } from '../session'

const router = useRouter()
const code = ref('')
const error = ref('')
const busy = ref(false)
const sentAgain = ref(false)
const wait = ref(session.resendAfter)
let timer

const where = computed(() => ({ whatsapp: 'on WhatsApp', sms: 'by SMS' })[session.channel] || '')

function tick() {
  clearInterval(timer)
  timer = setInterval(() => {
    if (--wait.value <= 0) clearInterval(timer)
  }, 1000)
}
onMounted(tick)
onBeforeUnmount(() => clearInterval(timer))

async function submit() {
  if (busy.value || code.value.length !== session.otpLength) return
  busy.value = true
  try {
    await verifyCode(session.mobile, code.value)
    // A full load picks up the new session cookie and its CSRF token.
    window.location.replace('/fellowship/welcome')
  } catch (e) {
    error.value = e.message
    code.value = ''
    busy.value = false
  }
}

async function resend() {
  busy.value = true
  error.value = ''
  sentAgain.value = false
  try {
    const res = await sendCode(session.mobile)
    Object.assign(session, { channel: res.channel, otpLength: res.otp_length, resendAfter: res.resend_after })
    code.value = ''
    sentAgain.value = true
    wait.value = res.resend_after
    tick()
  } catch (e) {
    error.value = e.message
  } finally {
    busy.value = false
  }
}
</script>

<style scoped>
.form { flex: 1; display: flex; flex-direction: column; gap: 1.5rem; }
.number { color: var(--foreground); white-space: nowrap; }
.label { display: block; margin-bottom: 0.5rem; font-family: var(--font-label); font-weight: 500; color: var(--primary); }
.resend { color: var(--muted-foreground); margin: 0; }
</style>
