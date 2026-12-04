<template>
  <main class="screen">
    <img class="logo" :src="logo" alt="Nyaaya" width="142" height="134" />

    <form class="form" novalidate @submit.prevent="submit">
      <header>
        <h1>{{ t('Login') }}</h1>
        <p class="lede">{{ t('Enter your phone number to get a one-time code.') }}</p>
      </header>

      <fieldset class="phone" :class="{ invalid: error }">
        <legend><label for="phone">{{ t('Phone number') }}</label></legend>
        <span aria-hidden="true">+91</span>
        <input
          id="phone"
          v-model="mobile"
          type="tel"
          inputmode="numeric"
          autocomplete="tel-national"
          placeholder="98765 43210"
          :aria-invalid="!!error"
          :aria-describedby="error ? 'phone-error' : undefined"
          @input="clean"
        />
      </fieldset>
      <p v-if="error" id="phone-error" class="error" role="alert">{{ error }}</p>

      <div class="bottom">
        <p class="note">{{ t('Having trouble? Contact your coordinator.') }}</p>
        <p class="apply">{{ t('New Samvidhaan Fellow?') }} <RouterLink to="/apply">{{ t('Apply to join') }}</RouterLink></p>
        <button class="primary" :disabled="mobile.length !== 10 || busy">
          {{ busy ? t('Sending code…') : t('Continue') }}
        </button>
      </div>
    </form>
  </main>
</template>

<script setup>
import { t } from '../i18n'
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { sendCode } from '../api'
import { session } from '../session'
import logo from '../assets/nyaaya-logo.svg'

const router = useRouter()
const mobile = ref(session.mobile)
const error = ref('')
const busy = ref(false)

function clean() {
  let d = mobile.value.replace(/\D/g, '')
  if (d.length > 10) d = d.slice(-10) // pasted with +91 or a leading 0
  mobile.value = d
  error.value = ''
}

async function submit() {
  if (!/^[6-9]\d{9}$/.test(mobile.value)) {
    error.value = t('Enter a valid 10-digit mobile number.')
    return
  }
  busy.value = true
  try {
    const res = await sendCode(mobile.value)
    Object.assign(session, {
      mobile: mobile.value,
      channel: res.channel,
      otpLength: res.otp_length,
      resendAfter: res.resend_after,
    })
    router.push('/login/code')
  } catch (e) {
    error.value = e.message
  } finally {
    busy.value = false
  }
}
</script>

<style scoped>
.logo { width: 142px; height: auto; margin: 2.5rem auto 3.5rem; }
.apply { text-align: center; color: var(--muted-foreground); }
.apply a { color: var(--primary); font-weight: 700; text-underline-offset: 3px; }
.form { flex: 1; display: flex; flex-direction: column; gap: 1.5rem; }

.phone {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  margin: 0;
  padding: 0.25rem 1.125rem 0.75rem;
  border: 1px solid var(--input);
  border-radius: 0.375rem;
}
/* A thicker border, not an inset shadow: only the border leaves a gap for the label. */
.phone:focus-within, .phone.invalid { border-width: 2px; padding: 0.25rem calc(1.125rem - 1px) calc(0.75rem - 1px); }
.phone:focus-within { border-color: var(--primary); }
.phone.invalid { border-color: var(--danger); }
.phone legend { padding: 0 0.375rem; margin-left: -0.375rem; }
.phone label { font-family: var(--font-label); font-weight: 500; font-size: 1rem; color: var(--primary); }
.phone.invalid label { color: var(--danger); }
.phone span, .phone input { font-size: 1.375rem; font-weight: 600; color: var(--foreground); }
.phone input {
  margin: 0;
  padding: 0;
  border: 0;
  box-shadow: none;
  background: none;
  letter-spacing: 0.04em;
  font-variant-numeric: tabular-nums;
}
.phone input:focus { box-shadow: none; outline: none; }
.phone input::placeholder { color: #a2a6a7; font-weight: 400; }
</style>
