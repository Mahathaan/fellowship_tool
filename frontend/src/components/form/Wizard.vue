<!-- The frame every multi-step record form shares: steps, progress, a draft kept on
     the phone, review, and sending through the outbox. Each form supplies its steps. -->
<template>
  <div class="form-page">
    <main class="screen form">
      <div class="nav">
        <BackButton @back="back" />
        <button v-if="!reviewing" type="button" class="link" @click="saveAndExit">{{ t('Save and exit') }}</button>
      </div>

      <header class="title">
        <p class="section-title">{{ eyebrow }}</p>
        <h1 ref="heading" tabindex="-1">{{ reviewing ? t('Check before you submit') : current.title }}</h1>
        <template v-if="!reviewing && steps.length > 1">
          <p class="step-of">{{ t('Step {0} of {1}', index + 1, steps.length) }}</p>
          <div class="progress" aria-hidden="true"><span :style="{ width: `${((index + 1) / steps.length) * 100}%` }"></span></div>
        </template>
        <p v-else class="intro">{{ !reviewing && intro ? intro : t('Your state manager will check this record.') }}</p>
      </header>

      <component :is="review" v-if="reviewing" :d="d" :steps="steps" :ctx="ctx" @edit="go" />
      <component :is="current.component" v-else :d="d" :errors="errors" :ctx="ctx" />

      <p v-if="failure" class="field-error" role="alert">{{ failure }}</p>
    </main>

    <LeaveSheet v-if="leaving" :filled="filled" @save="saveAndExit" @stay="leaving = false" @discard="discard" />

    <footer class="actions">
      <button type="button" class="primary outline" @click="back">{{ t('Back') }}</button>
      <button type="button" class="primary" :disabled="busy" @click="next">{{ busy ? t('Sending…') : t(nextLabel) }}</button>
    </footer>
  </div>
</template>

<script setup>
import { reactive, ref, computed, watch, nextTick, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import BackButton from '../BackButton.vue'
import LeaveSheet from '../LeaveSheet.vue'
import * as store from '../../lib/store'
import { queue } from '../../lib/outbox'
import { t } from '../../i18n'

const props = defineProps({
  kind: String, // drafts and the done screen are keyed by it
  eyebrow: String,
  stepsFor: Function, // (draft) => [{ step, title, component }]
  blank: Function,
  check: Function, // (step, draft) => { field: message }
  toEntry: Function, // (draft) => { doctype, doc, files, done }
  review: Object,
  ctx: Object, // anything the steps need besides the draft
  intro: String, // shown under the title on a one-step form
  direct: Boolean, // submit from the last step, with no review page
})

const route = useRoute()
const router = useRouter()
const id = route.query.draft || store.uid()
const key = `draft:${props.kind}:${id}`

const d = reactive(props.blank())
const errors = ref({})
const failure = ref('')
const busy = ref(false)
const heading = ref(null)

const steps = computed(() => props.stepsFor(d))
const reviewing = computed(() => route.query.step === 'review')
const index = computed(() => Math.max(0, steps.value.findIndex((s) => s.step === route.query.step)))
const current = computed(() => steps.value[index.value])
const last = computed(() => index.value === steps.value.length - 1)
const nextLabel = computed(() => (reviewing.value || (props.direct && last.value) ? 'Submit' : last.value ? 'Review' : 'Next'))

const snapshot = () => ({ id, kind: props.kind, updated: Date.now(), d: JSON.parse(JSON.stringify(d)) })

onMounted(async () => {
  const saved = await store.get(key).catch(() => null)
  if (saved) Object.assign(d, saved.d)
  // A form opened with ?client= (back from adding a client) starts with that person chosen.
  if (route.query.client && 'client' in d) d.client = route.query.client
  if (!route.query.draft) router.replace({ query: { ...route.query, draft: id, client: undefined } })
})

// Every change is kept on the phone, so a closed app or a dead battery loses nothing.
// An error clears as soon as its field is put right.
let timer
watch(d, () => {
  if (Object.keys(errors.value).length && !reviewing.value) {
    const still = props.check(current.value.step, d)
    errors.value = Object.fromEntries(Object.keys(errors.value).filter((k) => still[k]).map((k) => [k, still[k]]))
  }
  clearTimeout(timer)
  timer = setTimeout(() => store.set(key, snapshot()), 300)
})

watch(() => route.query.step, async () => {
  errors.value = {}
  failure.value = ''
  window.scrollTo(0, 0)
  await nextTick()
  heading.value?.focus()
})

const go = (step) => router.push({ query: { ...route.query, step } })

async function next() {
  if (reviewing.value) return submit()
  errors.value = props.check(current.value.step, d)
  if (Object.keys(errors.value).length) {
    await nextTick()
    const first = document.querySelector('.field.invalid')
    first?.scrollIntoView({ block: 'center' })
    first?.querySelector('input, textarea, select, button')?.focus({ preventScroll: true })
    return
  }
  const following = steps.value[index.value + 1]
  if (!following && props.direct) return submit()
  go(following ? following.step : 'review')
}

// Backing out of a started form asks first; "Save and exit" never does.
const leaving = ref(false)
const filled = computed(() => {
  const blank = props.blank()
  return Object.keys(blank).filter((k) => JSON.stringify(d[k]) !== JSON.stringify(blank[k])).length
})
function back() {
  if (reviewing.value) return go(steps.value.at(-1).step)
  if (index.value > 0) return go(steps.value[index.value - 1].step)
  if (filled.value) leaving.value = true
  else saveAndExit()
}
async function discard() {
  clearTimeout(timer)
  await store.del(key)
  router.replace('/')
}

async function saveAndExit() {
  clearTimeout(timer)
  if (JSON.stringify(d) === JSON.stringify(props.blank())) await store.del(key)
  else await store.set(key, snapshot())
  router.replace('/')
}

async function submit() {
  busy.value = true
  failure.value = ''
  const { done, ...entry } = props.toEntry(d)
  try {
    const result = await queue({ id, ...entry })
    clearTimeout(timer)
    await store.del(key)
    router.replace({ path: `/add/${props.kind}/done`, query: { ...done, queued: result === 'queued' ? 1 : undefined } })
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
  z-index: 1;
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
