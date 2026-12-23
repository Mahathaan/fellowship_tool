<template>
  <div class="form-page">
    <main class="screen form">
      <div class="nav"><BackButton @back="leave" /></div>
      <header class="title">
        <p class="section-title">{{ t('Client') }}</p>
        <h1>{{ t('Add a new client') }}</h1>
        <p class="intro">{{ t('Only people who need more help after a session or referral.') }}</p>
      </header>

      <Field :label="t('Name')" id="name" required :error="t(errors.client_name || '')">
        <input id="name" v-model="c.client_name" class="box" autocomplete="off" :aria-invalid="!!errors.client_name" />
      </Field>
      <Field :label="t('Age')" id="age" :error="t(errors.age || '')">
        <input id="age" v-model="c.age" class="box" inputmode="numeric" pattern="[0-9]*" :aria-invalid="!!errors.age" />
      </Field>
      <p v-if="minor" class="hint">{{ t('Clients aged 18 or younger are shown by initials, never by name.') }}</p>
      <label v-else class="hide">
        <input v-model="c.hide_name" type="checkbox" />
        <span>{{ t('Sensitive case: show initials instead of the name') }}</span>
      </label>
      <Field :label="t('Gender')" id="gender" group>
        <Choices v-model="c.gender" name="gender" :options="local(GENDER)" />
      </Field>
      <Field :label="t('Contact number')" id="phone">
        <input id="phone" v-model="c.contact_number" class="box" type="tel" inputmode="tel" autocomplete="off" />
      </Field>
      <Field :label="t('Occupation')" id="occupation">
        <input id="occupation" v-model="c.occupation" class="box" />
      </Field>
      <Field :label="t('State')" id="state">
        <div class="with-icon">
          <select id="state" v-model="c.state" class="box" @change="c.district = ''">
            <option v-for="s in states" :key="s" :value="s">{{ tv(s) }}</option>
          </select>
          <Icon name="down" />
        </div>
      </Field>
      <Field :label="t('District')" id="district">
        <div class="with-icon">
          <select id="district" v-model="c.district" class="box">
            <option value="">{{ t('Choose one') }}</option>
            <option v-for="x in districts" :key="x.name" :value="x.name">{{ tv(x.district_name) }}</option>
          </select>
          <Icon name="down" />
        </div>
      </Field>
      <Field :label="t('How did they come to you?')" id="reached" required group :error="t(errors.how_they_reached_us || '')">
        <Choices v-model="c.how_they_reached_us" name="reached" :options="local(REACHED)" />
      </Field>
      <div v-if="c.how_they_reached_us === 'Awareness Session'" class="reveal">
        <Field :label="t('Which session')" id="session">
          <div class="with-icon">
            <select id="session" v-model="c.created_from_awareness" class="box">
              <option value="">{{ t('Choose one') }}</option>
              <option v-for="s in sessions" :key="s.name" :value="s.name">{{ sessionLabel(s) }}</option>
            </select>
            <Icon name="down" />
          </div>
        </Field>
      </div>
      <p v-if="failure" class="field-error" role="alert">{{ failure }}</p>
    </main>
    <footer class="actions">
      <button type="button" class="primary outline" @click="leave">{{ t('Back') }}</button>
      <button type="button" class="primary" :disabled="busy" @click="save">{{ busy ? t('Saving…') : t('Save client') }}</button>
    </footer>
  </div>
</template>

<script setup>
import { reactive, ref, computed, watch, nextTick } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import BackButton from '../../components/BackButton.vue'
import Field from '../../components/form/Field.vue'
import Choices from '../../components/form/Choices.vue'
import Icon from '../../components/Icon.vue'
import { cachedList } from '../../lib/lists'
import * as store from '../../lib/store'
import { queue } from '../../lib/outbox'
import { session } from '../../session'
import { t, fmt, day, tv } from '../../i18n'

const GENDER = [
  { value: 'Female', label: 'Woman' },
  { value: 'Male', label: 'Man' },
  { value: 'Other', label: 'Other' },
  { value: 'Prefer not to say', label: 'Prefer not to say' },
]
const REACHED = [
  { value: 'Awareness Session', label: 'At an awareness session' },
  { value: 'Partner Referral', label: 'Referred by a partner organisation' },
  { value: 'Walk-in', label: 'Walked in' },
  { value: 'Phone', label: 'By phone' },
  { value: 'Online', label: 'Online' },
  { value: 'Other', label: 'Other' },
]
const local = (list) => list.map((o) => ({ value: o.value, label: t(o.label) }))

const route = useRoute()
const router = useRouter()
const user = session.user

const c = reactive({
  client_name: '', hide_name: false, age: '', gender: '', contact_number: '', occupation: '',
  state: user.state || '', district: '',
  how_they_reached_us: route.query.session ? 'Awareness Session' : '',
  created_from_awareness: route.query.session || '',
})
const minor = computed(() => Number(c.age) > 0 && Number(c.age) <= 18)
const errors = ref({})
const failure = ref('')
const busy = ref(false)

const states = cachedList('states', 'State', ['name'], null, (r) => r.name)
const districtsByState = ref({})
const districts = computed(() => districtsByState.value[c.state] || [])
watch(() => c.state, (state) => {
  if (state && !districtsByState.value[state]) {
    const list = cachedList(`districts:${state}`, 'District', ['name', 'district_name'], { state })
    districtsByState.value[state] = list
  }
}, { immediate: true })
const sessions = cachedList('my-sessions', 'LLP Session', ['name', 'session_date', 'scheduled_date', 'topic', 'venue'], null)
const sessionLabel = (s) => {
  const date = s.session_date || String(s.scheduled_date || '').slice(0, 10)
  return [date && fmt(day(date), { day: 'numeric', month: 'short' }), s.topic, s.venue].filter(Boolean).join(' · ').slice(0, 80)
}

function check() {
  const e = {}
  if (!c.client_name.trim()) e.client_name = 'Enter the client’s name.'
  if (c.age && !/^\d{1,3}$/.test(String(c.age).trim())) e.age = 'Enter the age as a number, or leave it empty.'
  if (!c.how_they_reached_us) e.how_they_reached_us = 'Choose how they came to you.'
  return e
}

async function save() {
  errors.value = check()
  if (Object.keys(errors.value).length) {
    await nextTick()
    document.querySelector('.field.invalid input, .field.invalid textarea')?.focus()
    return
  }
  busy.value = true
  failure.value = ''
  const id = store.uid()
  const doc = { ...c, hide_name: c.hide_name ? 1 : 0, age: c.age ? Number(c.age) : null, first_fellow: user.user }
  try {
    const result = await queue({ id, doctype: 'Client', doc, files: [] })
    const name = result === 'sent' ? await store.get(`name:${id}`) : `local:${id}`
    leave(name)
  } catch (e) {
    failure.value = e.message
  } finally {
    busy.value = false
  }
}

// Back to the form that asked for a client, with the new client chosen.
function leave(client) {
  const back = route.query.back
  if (!back) return router.replace('/')
  const [path, qs] = back.split('?')
  const query = Object.fromEntries(new URLSearchParams(qs || ''))
  router.replace({ path, query: typeof client === 'string' ? { ...query, client } : query })
}
</script>

<style scoped>
.form-page { min-height: 100dvh; display: flex; flex-direction: column; }
.form { flex: 1; gap: 1.75rem; padding-bottom: 2.5rem; }
.hide { display: flex; align-items: center; gap: 0.75rem; font-weight: 600; cursor: pointer; }
.hide input { width: 1.5rem; height: 1.5rem; margin: 0; flex: none; }
.hint { color: var(--muted-foreground); }
.title { display: flex; flex-direction: column; gap: 0.5rem; }
.actions {
  position: sticky; bottom: 0; z-index: 1; display: flex; gap: 0.75rem; width: 100%; max-width: 28rem; margin: 0 auto;
  padding: 1rem 2.375rem calc(1.5rem + env(safe-area-inset-bottom)); border-top: 1px solid var(--border); background: var(--background);
}
.actions .primary { min-height: 3.75rem; }
.actions .outline { flex: 1; border-width: 1.2px; }
.actions .primary:not(.outline) { flex: 2; }
</style>
