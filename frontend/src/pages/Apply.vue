<!-- Apply to join as a fellow. The WhatsApp number is proven with a code before
     the form can be sent; the State Manager of the chosen state then decides. -->
<template>
  <main class="screen">
    <BackButton @back="router.replace('/login')" />

    <template v-if="!sent">
      <header>
        <h1>{{ t('Apply to join') }}</h1>
        <p class="lede">{{ t('For Samvidhaan Fellows. Your State Manager checks your details before you can log in.') }}</p>
      </header>

      <form class="form" novalidate @submit.prevent="send">
        <label class="field">{{ t('Full name') }}
          <input v-model="f.full_name" autocomplete="name" required />
        </label>

        <div class="field">
          <label for="mobile">{{ t('WhatsApp number') }}</label>
          <div class="row">
            <span class="plus" aria-hidden="true">+91</span>
            <input id="mobile" v-model="f.mobile" type="tel" inputmode="numeric" autocomplete="tel-national"
              placeholder="98765 43210" :readonly="step !== 'number'" @input="cleanMobile" />
            <span v-if="step === 'verified'" class="tag">✓ {{ t('Verified') }}</span>
            <button v-else-if="step === 'number'" type="button" class="verify" :disabled="f.mobile.length !== 10 || busy"
              @click="sendCode">{{ t('Verify') }}</button>
          </div>
          <p v-if="step === 'number'" class="note">{{ t('We will send a code on WhatsApp. This number is how you will log in.') }}</p>
          <button v-else-if="step === 'code' || taken" type="button" class="link" @click="changeNumber">{{ t('Change number') }}</button>
        </div>

        <div v-if="step === 'code'" class="codebox">
          <label for="code">{{ t('Enter the code sent on WhatsApp to {0}', pretty(f.mobile)) }}</label>
          <OtpBoxes id="code" v-model="code" :length="otpLength" :invalid="!!codeError" @complete="checkCode"
            @update:model-value="codeError = ''" />
          <p v-if="codeError" class="error" role="alert">{{ codeError }}</p>
          <button type="button" class="primary" :disabled="code.length !== otpLength || busy" @click="checkCode">{{ t('Confirm') }}</button>
        </div>

        <p v-if="taken" class="error" role="alert">
          {{ taken === 'account' ? t('This number already has an account. Log in instead.') : t('An application from this number is already waiting.') }}
          <RouterLink v-if="taken === 'account'" to="/login">{{ t('Log in') }}</RouterLink>
        </p>

        <label class="field">
          <span>{{ t('Bar Council ID') }} <small>{{ t('(optional)') }}</small></span>
          <input v-model="f.bar_council_id" autocomplete="off" />
        </label>
        <label class="field">{{ t('State') }}
          <select v-model="f.state" required @change="f.district = ''">
            <option value="" disabled>{{ t('Choose your state') }}</option>
            <option v-for="s in states" :key="s.name" :value="s.name">{{ tv(s.name) }}</option>
          </select>
        </label>
        <label class="field">{{ t('District') }}
          <select v-model="f.district" required :disabled="!f.state">
            <option value="" disabled>{{ t('Choose your district') }}</option>
            <option v-for="d in districts" :key="d" :value="d">{{ tv(d) }}</option>
          </select>
        </label>
        <label class="field">
          <span>{{ t('Email') }} <small>{{ t('(optional)') }}</small></span>
          <input v-model="f.email" type="email" autocomplete="email" />
        </label>
        <label class="field">{{ t('Language for the app') }}
          <select v-model="f.language">
            <option v-for="l in languages" :key="l.code" :value="l.code">{{ l.label }}</option>
          </select>
        </label>

        <p v-if="error" class="error" role="alert">{{ error }}</p>
        <div class="bottom">
          <button class="primary" :disabled="!ready || busy">{{ busy && step === 'verified' ? t('Sending…') : t('Send application') }}</button>
          <p class="note">{{ step === 'verified'
            ? t('Nyaaya keeps these details to run the fellowship. Only your State Manager and the central team see them.')
            : t('Verify your WhatsApp number to send the application.') }}</p>
        </div>
      </form>
    </template>

    <section v-else class="done">
      <span class="badge" aria-hidden="true">✓</span>
      <h1>{{ t('Application sent') }}</h1>
      <p class="lede">{{ t('Your State Manager for {0} will check it. Once it is approved you can log in with {1}.', tv(sent.state), pretty(f.mobile)) }}</p>
      <p class="note">{{ t('If you gave an email, we will email you when it is decided.') }}</p>
      <div class="bottom"><button class="primary" type="button" @click="router.replace('/login')">{{ t('Done') }}</button></div>
    </section>
  </main>
</template>

<script setup>
import { reactive, ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import BackButton from '../components/BackButton.vue'
import OtpBoxes from '../components/OtpBoxes.vue'
import { applyOptions, applySendCode, applyVerifyCode, applySubmit } from '../api'
import { pretty } from '../session'
import { t, tv } from '../i18n'

const router = useRouter()
const f = reactive({ full_name: '', mobile: '', bar_council_id: '', state: '', district: '', email: '', language: 'en' })
const step = ref('number') // number | code | verified
const code = ref('')
const otpLength = ref(6)
const codeError = ref('')
const taken = ref('')
const error = ref('')
const busy = ref(false)
const sent = ref(null)
const states = ref([])
const languages = ref([])

const districts = computed(() => states.value.find((s) => s.name === f.state)?.districts || [])
const ready = computed(() => step.value === 'verified' && !taken.value && f.full_name.trim() && f.state && f.district)

function cleanMobile() {
  let d = f.mobile.replace(/\D/g, '')
  if (d.length > 10) d = d.slice(-10)
  f.mobile = d
}

async function sendCode() {
  error.value = ''
  if (!/^[6-9]\d{9}$/.test(f.mobile)) {
    error.value = t('Enter a valid 10-digit mobile number.')
    return
  }
  busy.value = true
  try {
    const res = await applySendCode(f.mobile)
    otpLength.value = res.otp_length
    code.value = ''
    step.value = 'code'
  } catch (e) {
    error.value = e.message
  } finally {
    busy.value = false
  }
}

async function checkCode() {
  if (busy.value || code.value.length !== otpLength.value) return
  busy.value = true
  try {
    const res = await applyVerifyCode(f.mobile, code.value)
    taken.value = res.taken
    step.value = 'verified'
  } catch (e) {
    codeError.value = e.message
    code.value = ''
  } finally {
    busy.value = false
  }
}

function changeNumber() {
  step.value = 'number'
  taken.value = ''
  code.value = ''
  codeError.value = ''
}

async function send() {
  if (!ready.value || busy.value) return
  busy.value = true
  error.value = ''
  try {
    sent.value = await applySubmit({ ...f })
  } catch (e) {
    error.value = e.message
  } finally {
    busy.value = false
  }
}

onMounted(async () => {
  try {
    const o = await applyOptions()
    states.value = o.states
    languages.value = o.languages
  } catch (e) {
    error.value = e.message
  }
})
</script>

<style scoped>
.form { display: flex; flex-direction: column; gap: 1.25rem; }
.field { display: flex; flex-direction: column; gap: 0.5rem; font-weight: 600; }
.field small { color: var(--muted-foreground); font-weight: 400; }
.field input, .field select { font-size: 1.125rem; min-height: 3.25rem; }
.row { display: flex; align-items: center; gap: 0.625rem; }
.row input { flex: 1; letter-spacing: 0.04em; font-variant-numeric: tabular-nums; }
.row input[readonly] { background: var(--muted); }
.plus { font-size: 1.125rem; font-weight: 600; }
.verify { min-height: 3.25rem; padding: 0 1.125rem; border: 1px solid var(--primary); border-radius: 0.5rem; background: none; color: var(--primary); font-weight: 700; }
.verify:disabled { border-color: var(--border); color: var(--muted-foreground); }
.tag { padding: 0.125rem 0.5rem; border-radius: 0.25rem; background: #e7f1f2; color: var(--primary); font-weight: 700; white-space: nowrap; }
.codebox { display: flex; flex-direction: column; gap: 0.75rem; padding: 1rem; border-radius: 0.5rem; background: #e7f1f2; }
.codebox label { font-weight: 600; }
.done { flex: 1; display: flex; flex-direction: column; justify-content: center; gap: 1rem; }
.badge { display: grid; place-items: center; width: 4.5rem; height: 4.5rem; border-radius: 50%; background: #e7f1f2; color: var(--primary); font-size: 2rem; font-weight: 700; }
</style>
