<template>
  <main class="screen">
    <BackButton @back="router.replace('/login')" />

    <section v-if="application" class="status">
      <span class="badge" :class="application.status === 'Rejected' ? 'bad' : ''" aria-hidden="true">{{ application.status === 'Rejected' ? '!' : '…' }}</span>
      <template v-if="application.status === 'Rejected'">
        <h1>{{ t('Application not approved') }}</h1>
        <p class="lede">{{ t('Reason from your State Manager:') }}</p>
        <p class="reason">{{ application.reason }}</p>
        <p class="note">{{ t('If you think this is a mistake, contact the Nyaaya state office.') }}</p>
        <div class="bottom"><RouterLink to="/apply" class="primary outline as-button">{{ t('Apply again') }}</RouterLink></div>
      </template>
      <template v-else>
        <h1>{{ t('Waiting for approval') }}</h1>
        <p class="lede">{{ t('Your application was sent on {0}. Your State Manager has not decided yet. Try again later. If you gave an email, we will write to you.', applied) }}</p>
        <div class="bottom"><button class="primary" type="button" @click="router.replace('/login')">{{ t('OK') }}</button></div>
      </template>
    </section>

    <form v-else class="form" novalidate @submit.prevent="submit()">
      <header>
        <h1>{{ t('Verification code') }}</h1>
        <p class="lede">
          {{ t(sentTo, session.otpLength) }}
          <span class="number">{{ pretty(session.mobile) }}</span>.
        </p>
      </header>

      <div>
        <label for="code" class="label">{{ t('Enter the code') }}</label>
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
        <span v-if="wait > 0">{{ t("Didn't get it? You can ask for a new code in {0}s.", wait) }}</span>
        <template v-else>
          {{ t("Didn't get it?") }}
          <button class="link" type="button" :disabled="busy" @click="resend">{{ t('Send a new code') }}</button>
        </template>
      </p>
      <p v-if="sentAgain" class="note" role="status">{{ t('A new code is on its way.') }}</p>

      <div class="bottom">
        <button class="primary" :disabled="code.length !== session.otpLength || busy">
          {{ busy ? t('Checking…') : t('Confirm') }}
        </button>
      </div>
    </form>
  </main>
</template>

<script setup>
import { t, fmt, day } from '../i18n'
import { ref, computed, onMounted, onBeforeUnmount } from 'vue'
import { useRouter } from 'vue-router'
import OtpBoxes from '../components/OtpBoxes.vue'
import BackButton from '../components/BackButton.vue'
import { sendCode, verifyCode } from '../api'
import { session, pretty, forgetUser } from '../session'

const router = useRouter()
const code = ref('')
const error = ref('')
const busy = ref(false)
const sentAgain = ref(false)
// Someone who applied but is not approved yet: verify_otp says where it stands.
const application = ref(null)
const applied = computed(() => application.value && fmt(day(application.value.applied_on), { day: 'numeric', month: 'short' }))
const wait = ref(session.resendAfter)
let timer

// Whole sentences per channel, so translators never assemble grammar from fragments.
const sentTo = computed(() => ({
  whatsapp: 'We sent a {0}-digit code on WhatsApp to',
  sms: 'We sent a {0}-digit code by SMS to',
})[session.channel] || 'We sent a {0}-digit code to')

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
    const res = await verifyCode(session.mobile, code.value)
    if (res?.application) {
      application.value = res.application
      busy.value = false
      return
    }
    // Whoever used this phone before leaves nothing behind but their unsent work.
    await forgetUser()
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
.status { flex: 1; display: flex; flex-direction: column; justify-content: center; gap: 1rem; }
.badge { display: grid; place-items: center; width: 4.5rem; height: 4.5rem; border-radius: 50%; background: var(--muted); color: var(--muted-foreground); font-size: 2rem; font-weight: 700; }
.badge.bad { background: #fdeceb; color: var(--danger); }
.reason { padding: 1rem; border: 1px solid var(--danger); border-radius: 0.5rem; background: #fdeceb; }
.as-button { display: grid; place-items: center; min-height: 4rem; border: 2px solid var(--primary); border-radius: 0.625rem; color: var(--primary); font-size: 1.25rem; font-weight: 700; text-decoration: none; }
</style>
