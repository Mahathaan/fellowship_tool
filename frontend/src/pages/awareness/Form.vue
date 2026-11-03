<template>
  <div class="form-page">
    <main class="screen form">
      <div class="nav">
        <BackButton @back="back" />
        <button v-if="!reviewing" type="button" class="link" @click="saveAndExit">{{ t('Save and exit') }}</button>
      </div>

      <header class="title">
        <p class="section-title">{{ t('Awareness session') }}</p>
        <h1 ref="heading" tabindex="-1">{{ reviewing ? t('Check before you submit') : t(current.title) }}</h1>
        <template v-if="!reviewing">
          <p class="step-of">{{ t('Step {0} of {1}', index + 1, steps.length) }}</p>
          <div class="progress" aria-hidden="true"><span :style="{ width: `${((index + 1) / steps.length) * 100}%` }"></span></div>
        </template>
        <p v-else class="intro">{{ t('Your state manager will check this record.') }}</p>
      </header>

      <Review v-if="reviewing" :d="d" :steps="steps" @edit="go" />
      <component :is="current.component" v-else :d="d" :errors="errors" :partners="partners"
        :fellow-name="user.full_name" />

      <p v-if="failure" class="field-error" role="alert">{{ failure }}</p>
    </main>

    <footer class="actions">
      <button type="button" class="primary outline" @click="back">{{ t('Back') }}</button>
      <button type="button" class="primary" :disabled="busy" @click="next">{{ busy ? t('Sending…') : t(nextLabel) }}</button>
    </footer>
  </div>
</template>

<script setup>
import { reactive, ref, computed, watch, nextTick, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import BackButton from '../../components/BackButton.vue'
import StepDetails from './StepDetails.vue'
import StepScope from './StepScope.vue'
import StepOutcome from './StepOutcome.vue'
import StepDocs from './StepDocs.vue'
import Review from './Review.vue'
import { blankDraft, check, toDoc } from './options'
import * as store from '../../lib/store'
import { queue } from '../../lib/outbox'
import { getList } from '../../api'
import { loadFormOptions } from '../../lib/formOptions'
import { session } from '../../session'
import { t } from '../../i18n'

const ALL_STEPS = [
  { step: 'details', title: 'Session details', component: StepDetails },
  { step: 'scope', title: 'Scope of engagement', component: StepScope },
  { step: 'outcome', title: 'Outcome and feedback', component: StepOutcome },
  { step: 'docs', title: 'Documentation', component: StepDocs },
]

const route = useRoute()
const router = useRouter()
const user = session.user
const id = route.query.draft || store.uid()
const key = `draft:awareness:${id}`

const d = reactive(blankDraft())
const errors = ref({})
const partners = ref([])
const failure = ref('')
const busy = ref(false)
const heading = ref(null)

// A planned session stops after its scope; the outcome comes once it is held.
const steps = computed(() => (d.held === 'no' ? ALL_STEPS.slice(0, 2) : ALL_STEPS).map((s) => ({ ...s, title: t(s.title) })))
const reviewing = computed(() => route.query.step === 'review')
const index = computed(() => Math.max(0, steps.value.findIndex((s) => s.step === route.query.step)))
const current = computed(() => steps.value[index.value])
const nextLabel = computed(() => (reviewing.value ? 'Submit' : index.value === steps.value.length - 1 ? 'Review' : 'Next'))

onMounted(async () => {
  const saved = await store.get(key).catch(() => null)
  if (saved) Object.assign(d, saved.d)
  if (!route.query.draft) router.replace({ query: { ...route.query, draft: id } })
  loadPartners()
  loadFormOptions()
})

// Every change is kept on the phone, so a closed app or a dead battery loses nothing.
// An error clears as soon as its field is put right.
let timer
watch(d, () => {
  if (Object.keys(errors.value).length && !reviewing.value) {
    const still = check(current.value.step, d)
    errors.value = Object.fromEntries(Object.keys(errors.value).filter((k) => still[k]).map((k) => [k, still[k]]))
  }
  clearTimeout(timer)
  timer = setTimeout(() => store.set(key, { id, kind: 'awareness', updated: Date.now(), d: JSON.parse(JSON.stringify(d)) }), 300)
})

watch(() => route.query.step, async () => {
  errors.value = {}
  failure.value = ''
  window.scrollTo(0, 0)
  await nextTick()
  heading.value?.focus()
})

async function loadPartners() {
  const cached = JSON.parse(localStorage.getItem('partners') || '[]')
  partners.value = cached
  try {
    partners.value = (await getList('Partner Organisation', ['name'], null)).map((p) => p.name)
    localStorage.setItem('partners', JSON.stringify(partners.value))
  } catch {
    // Offline: the cached list is the best there is.
  }
}

const go = (step) => router.push({ query: { ...route.query, step } })

async function next() {
  if (reviewing.value) return submit()
  errors.value = check(current.value.step, d)
  if (Object.keys(errors.value).length) {
    await nextTick()
    const first = document.querySelector('.field.invalid')
    first?.scrollIntoView({ block: 'center' })
    first?.querySelector('input, textarea, select')?.focus({ preventScroll: true })
    return
  }
  const following = steps.value[index.value + 1]
  go(following ? following.step : 'review')
}

function back() {
  if (reviewing.value) return go(steps.value.at(-1).step)
  if (index.value > 0) return go(steps.value[index.value - 1].step)
  saveAndExit()
}

async function saveAndExit() {
  clearTimeout(timer)
  const empty = JSON.stringify(d) === JSON.stringify(blankDraft())
  if (empty) await store.del(key)
  else await store.set(key, { id, kind: 'awareness', updated: Date.now(), d: JSON.parse(JSON.stringify(d)) })
  router.replace('/')
}

async function submit() {
  busy.value = true
  failure.value = ''
  const held = d.held === 'yes'
  const files = held
    ? [['photos', d.photos], ['feedback_videos', d.feedback_videos], ['attendance_sheet', d.attendance_sheet]]
        .flatMap(([field, list]) => list.map((f) => ({ field, key: f.key, name: f.name })))
    : []
  try {
    const result = await queue({ id, doctype: 'LLP Session', doc: toDoc(d, user.user), files })
    clearTimeout(timer)
    await store.del(key)
    router.replace({ path: '/add/awareness/done', query: { queued: result === 'queued' ? 1 : undefined, planned: held ? undefined : 1 } })
  } catch (e) {
    failure.value = e.message
  } finally {
    busy.value = false
  }
}
</script>

<style scoped>
.form-page { min-height: 100dvh; display: flex; flex-direction: column; }
.form { flex: 1; min-height: 0; gap: 1.75rem; padding-bottom: 2.5rem; }
.nav { display: flex; align-items: center; justify-content: space-between; }
.nav .link { min-height: 3rem; }
.title { display: flex; flex-direction: column; gap: 0.5rem; }
.title h1:focus { outline: none; }
.step-of { font-size: 0.875rem; color: var(--muted-foreground); line-height: 1.4; }
.progress { height: 4px; border-radius: 2px; background: var(--border); overflow: hidden; }
.progress span { display: block; height: 100%; border-radius: 2px; background: var(--primary); transition: width 0.2s; }

.actions {
  position: sticky;
  bottom: 0;
  display: flex;
  gap: 0.75rem;
  width: 100%;
  max-width: 28rem;
  margin: 0 auto;
  padding: 1rem 2.375rem calc(1.5rem + env(safe-area-inset-bottom));
  border-top: 1px solid var(--border);
  background: var(--background);
}
.actions .primary { min-height: 3.75rem; }
.actions .outline { flex: 1; border-width: 1.2px; }
.actions .primary:not(.outline) { flex: 2; }
</style>
