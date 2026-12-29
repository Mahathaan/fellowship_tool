<!-- My account: who the app thinks you are, the language it speaks, and the way
     to your videos, training and Ask Nyaaya (fellows) or your calendar (managers). -->
<template>
  <main class="screen account">
    <h1>{{ t('My account') }}</h1>

    <p v-if="error" class="error" role="alert">
      {{ error }} <button class="link" type="button" @click="load">{{ t('Try again') }}</button>
    </p>
    <p v-if="calendarNote" class="callout" :class="calendarNote.tone" role="status">{{ calendarNote.text }}</p>

    <template v-if="me">
      <form v-if="me.is_fellow" class="mine" @submit.prevent="saveDetails">
        <Field :label="t('Name')" id="name" required><input id="name" v-model="mine.full_name" class="box" autocomplete="name" /></Field>
        <Field :label="t('Bar Council ID')" id="bar"><input id="bar" v-model="mine.bar_council_id" class="box" autocomplete="off" /></Field>
        <p v-if="detailsError" class="error" role="alert">{{ detailsError }}</p>
        <button v-if="edited" type="submit" class="primary" :disabled="savingDetails || !mine.full_name.trim()">{{ savingDetails ? t('Saving…') : t('Save changes') }}</button>
      </form>
      <div v-for="f in fields" :key="f.label" class="field">
        <span class="label">{{ t(f.label) }}</span>
        <p class="box readonly">{{ tv(f.value) || '—' }}</p>
        <p class="hint">{{ me.is_fellow ? t('Ask your state manager to change this') : t('Ask Nyaaya’s IT team to change this') }}</p>
      </div>

      <div class="field">
        <label class="label" for="lang">{{ t('Language') }}</label>
        <SelectBox id="lang" no-blank :model-value="me.language" :options="me.languages" :disabled="saving" @update:model-value="setLanguage" />
        <p v-if="langError" class="error" role="alert">{{ langError }}</p>
      </div>

      <div v-if="pushState" class="field">
        <span class="label">{{ t('Notifications') }}</span>
        <p v-if="pushState === 'blocked'" class="hint">{{ t('Notifications are blocked. Allow them for this app in your browser settings.') }}</p>
        <template v-else>
          <p class="hint">{{ t('Get a message on this phone when a record, a comment or a hearing needs you.') }}</p>
          <button type="button" class="primary outline" :disabled="pushBusy" @click="togglePush">
            {{ pushState === 'on' ? t('Turn off notifications') : t('Turn on notifications') }}
          </button>
        </template>
        <p v-if="pushError" class="error" role="alert">{{ pushError }}</p>
      </div>

      <div v-if="me.whatsapp !== null && me.whatsapp !== undefined" class="field">
        <span class="label">{{ t('WhatsApp alerts') }}</span>
        <p class="hint">{{ t('We message you when a hearing or a record needs you. We never name a client.') }}</p>
        <button type="button" class="primary outline" :disabled="waBusy" @click="toggleWhatsapp">
          {{ me.whatsapp === 'On' ? t('Turn off WhatsApp alerts') : t('Turn on WhatsApp alerts') }}
        </button>
        <p v-if="waError" class="error" role="alert">{{ waError }}</p>
      </div>

      <ul v-if="session.user?.role === 'State Manager'" class="links">
        <li><RouterLink to="/finance">{{ t('Finance') }}<Icon name="chevron" :size="20" /></RouterLink></li>
        <li><RouterLink to="/lists">{{ t('Lists for {0}', tv(me.state)) }}<Icon name="chevron" :size="20" /></RouterLink></li>
      </ul>

      <ul v-if="me.is_fellow" class="links">
        <li><RouterLink to="/finance">{{ t('Finance') }}<Icon name="chevron" :size="20" /></RouterLink></li>
        <li><RouterLink to="/training">{{ t('Resources') }}<Icon name="chevron" :size="20" /></RouterLink></li>
        <li><RouterLink to="/videos">{{ t('My videos') }}<Icon name="chevron" :size="20" /></RouterLink></li>
        <li><RouterLink to="/ask">{{ t('Ask Nyaaya') }}<Icon name="chevron" :size="20" /></RouterLink></li>
      </ul>

      <div v-else-if="me.calendar?.can_connect" class="calendar">
        <template v-if="me.calendar.connected">
          <p class="connected"><Icon name="calendar" :size="20" />{{ t('Google Calendar connected') }}</p>
          <p class="hint">{{ t('Hearings and sessions of your fellows appear in {0}.', me.calendar.calendar || t('your calendar')) }}</p>
          <button type="button" class="link" :disabled="calBusy" @click="disconnect">{{ t('Disconnect') }}</button>
        </template>
        <button v-else type="button" class="primary outline cal" :disabled="calBusy" @click="connect">
          <Icon name="calendar" :size="20" /><span>{{ t('Connect Google Calendar') }}</span><Icon name="chevron" :size="18" />
        </button>
        <p v-if="calError" class="error" role="alert">{{ calError }}</p>
      </div>
    </template>
    <p v-else-if="!error" class="empty" aria-busy="true">{{ t('Loading…') }}</p>

    <button class="primary outline out" :disabled="busy" @click="out">{{ busy ? t('Logging out…') : t('Log out') }}</button>
  </main>
</template>

<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import Icon from '../components/Icon.vue'
import Field from '../components/form/Field.vue'
import SelectBox from '../components/form/SelectBox.vue'
import { logout, call, chooseWhatsapp, isOffline } from '../api'
import * as store from '../lib/store'
import * as push from '../lib/push'
import { t, tv } from '../i18n'
import { session, asked, forgetUser } from '../session'

const ACCOUNT = 'fellowship_tool.nyaaya_fellowship.account'
const GCAL = 'fellowship_tool.nyaaya_fellowship.gcal'
const route = useRoute()
const me = ref(null)
const error = ref('')
const busy = ref(false)
const saving = ref(false)
const langError = ref('')
const calBusy = ref(false)
const calError = ref('')
const pushState = ref('') // '' = this browser cannot, else on / off / blocked
const pushBusy = ref(false)
const pushError = ref('')

// Google sends the manager back here with ?google=connected or ?google=failed.
const calendarNote = computed(() =>
  route.query.google === 'connected'
    ? { tone: 'good', text: t('Google Calendar is connected.') }
    : route.query.google === 'failed'
      ? { tone: 'bad', text: t('Google Calendar could not be connected. Try again.') }
      : null,
)

const fields = computed(() => {
  const m = me.value
  return [
    ...(m.is_fellow ? [] : [{ label: 'Name', value: m.full_name }]),
    { label: 'Phone number', value: m.mobile_no },
    { label: 'Role', value: m.role },
    { label: m.is_fellow ? 'State and district' : 'State', value: [m.state, m.is_fellow && m.district].filter(Boolean).join(' · ') },
  ]
})

// Their own to correct. The rest is set for them: the number is how they log in.
const mine = reactive({ full_name: '', bar_council_id: '' })
const savingDetails = ref(false)
const detailsError = ref('')
const edited = computed(() => mine.full_name.trim() !== me.value.full_name || mine.bar_council_id.trim() !== me.value.bar_council_id)
function show(account) {
  me.value = account
  Object.assign(mine, { full_name: account.full_name, bar_council_id: account.bar_council_id || '' })
}
async function saveDetails() {
  savingDetails.value = true
  detailsError.value = ''
  try {
    const saved = await call(`${ACCOUNT}.set_details`, { ...mine })
    session.user.full_name = saved.full_name
    show({ ...me.value, ...saved, bar_council_id: saved.bar_council_id || '' })
    store.set('account', { ...me.value }).catch(() => {})
  } catch (e) {
    detailsError.value = e.message
  } finally {
    savingDetails.value = false
  }
}

async function togglePush() {
  pushBusy.value = true
  pushError.value = ''
  try {
    pushState.value = pushState.value === 'on' ? await push.disable() : await push.enable()
  } catch (e) {
    pushError.value = e.message
  } finally {
    pushBusy.value = false
  }
}

async function load() {
  error.value = ''
  try {
    show(await call(`${ACCOUNT}.me`))
    store.set('account', me.value).catch(() => {})
  } catch (e) {
    const cached = isOffline(e) ? await store.get('account').catch(() => null) : null
    if (cached) show(cached)
    else error.value = e.message
  }
}

// The app's words come with the page, so a new language needs a reload.
async function setLanguage(lang) {
  if (!lang || lang === me.value.language) return
  saving.value = true
  langError.value = ''
  try {
    await call(`${ACCOUNT}.set_language`, { lang })
    window.location.reload()
  } catch (e) {
    langError.value = e.message
    saving.value = false
  }
}

async function connect() {
  calBusy.value = true
  calError.value = ''
  try {
    const { url } = await call(`${GCAL}.connect_google_calendar`)
    window.location.assign(url)
  } catch (e) {
    calError.value = e.message
    calBusy.value = false
  }
}
async function disconnect() {
  calBusy.value = true
  calError.value = ''
  try {
    await call(`${GCAL}.disconnect_google_calendar`)
    await load()
  } catch (e) {
    calError.value = e.message
  } finally {
    calBusy.value = false
  }
}

const waBusy = ref(false)
const waError = ref('')
async function toggleWhatsapp() {
  waBusy.value = true
  waError.value = ''
  try {
    me.value.whatsapp = await chooseWhatsapp(me.value.whatsapp !== 'On')
    asked()
  } catch (e) {
    waError.value = e.message
  } finally {
    waBusy.value = false
  }
}

async function out() {
  busy.value = true
  await logout().catch(() => {})
  await forgetUser()
  window.location.replace('/fellowship/login')
}

onMounted(() => {
  load()
  if (push.supported()) push.state().then((v) => (pushState.value = v)).catch(() => {})
})
</script>

<style scoped>
.account { gap: 1.5rem; padding-bottom: 2rem; min-height: 0; }
.field { display: flex; flex-direction: column; gap: 0.5rem; }
.mine { display: flex; flex-direction: column; gap: 1.5rem; }
.label { font-family: var(--font-label); font-weight: 500; color: var(--primary); line-height: 1.5; }
.readonly { margin: 0; background: var(--secondary); border-color: var(--border); color: var(--foreground); }
.hint { font-size: 0.875rem; color: var(--muted-foreground); line-height: 1.4; }
.links { list-style: none; margin: 0; padding: 0; }
.links li + li { border-top: 1px solid var(--border); }
.links a { display: flex; align-items: center; justify-content: space-between; min-height: 3.25rem; color: var(--foreground); font-weight: 600; text-decoration: none; }
.links svg { color: var(--primary); }
.calendar { display: flex; flex-direction: column; gap: 0.5rem; align-items: flex-start; }
.cal { display: flex; align-items: center; gap: 0.625rem; justify-content: flex-start; min-height: 3.5rem; padding: 0 1rem; }
.cal span { flex: 1; text-align: left; }
.connected { display: flex; align-items: center; gap: 0.5rem; font-weight: 600; color: var(--success); }
.callout.good { color: var(--success); }
.callout.bad { color: var(--danger); }
.out { min-height: 3.5rem; }
.empty { color: var(--muted-foreground); }
</style>
