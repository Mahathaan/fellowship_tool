<!-- A State Manager or Coordinator checks a fellow's record: tick what is wrong,
     say why, then validate it or send it back. -->
<template>
  <div class="check-page">
    <main class="screen check">
      <BackButton @back="back" />

      <p v-if="error" class="error" role="alert">
        {{ error }} <button class="link" type="button" @click="load">{{ t('Try again') }}</button>
      </p>
      <p v-else-if="!rec" class="empty" aria-busy="true">{{ t('Loading…') }}</p>

      <template v-if="rec">
        <header class="title">
          <p class="section-title">{{ [t(KIND_LABEL[rec.kind] || rec.doctype), rec.fellow_name].filter(Boolean).join(' · ') }}</p>
          <h1 ref="heading" tabindex="-1">{{ rec.title }}</h1>
          <p class="sub">{{ submitted }}</p>
        </header>

        <p v-if="!rec.can_validate" class="callout">{{ t('This record is not waiting for a check.') }}</p>

        <template v-else>
          <p>{{ t('If all is well, tap Validate. To send it back, tick what needs fixing or write feedback.') }}</p>
          <ul class="fields">
            <li v-for="row in rows" :key="row.fieldname" :class="{ on: picked[row.fieldname] !== undefined }">
              <label class="pick">
                <input type="checkbox" :checked="picked[row.fieldname] !== undefined" @change="toggle(row.fieldname)" />
                <span class="text">
                  <span class="lab">{{ t(row.label) }}<template v-if="picked[row.fieldname] !== undefined"> · {{ t('Flagged') }}</template></span>
                  <strong>{{ show(row) }}</strong>
                </span>
              </label>
              <input v-if="picked[row.fieldname] !== undefined" v-model="picked[row.fieldname]" class="box why"
                :aria-label="t('What needs fixing in {0}?', t(row.label))" :placeholder="t('What needs fixing? (optional)')" />
            </li>
          </ul>

          <ul v-if="links.length" class="links">
            <li v-for="f in links" :key="f.url"><a :href="f.url" target="_blank" rel="noopener">{{ f.link ? f.label : f.name }}</a></li>
          </ul>

          <div class="field">
            <label class="section-title" for="feedback">{{ t('Your feedback') }}</label>
            <textarea id="feedback" v-model="feedback" class="box"
              :placeholder="count ? t('Tell the fellow what to fix.') : t('Optional')"></textarea>
            <p class="hint">{{ t('Posted in the record’s comments, where the fellow can reply.') }}</p>
          </div>
        </template>
        <p v-if="failure" class="error" role="alert">{{ failure }}</p>
      </template>
    </main>

    <footer v-if="rec?.can_validate" class="actions">
      <button type="button" class="primary" :class="{ outline: fixing }" :disabled="busy" @click="send('Validated')">
        {{ t('Validate') }}
      </button>
      <button type="button" class="primary danger" :class="{ outline: !fixing }" :disabled="busy" @click="send('Flagged')">
        {{ count ? t('Send back · {0} flagged', count) : t('Send back') }}
      </button>
    </footer>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted, nextTick } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import BackButton from '../../components/BackButton.vue'
import { getRecord, decide } from '../../api'
import { KIND_LABEL } from '../../lib/records'
import { t, fmt, day, tv } from '../../i18n'

const route = useRoute()
const router = useRouter()
const rec = ref(null)
const error = ref('')
const failure = ref('')
const busy = ref(false)
const feedback = ref('')
const heading = ref(null)
const picked = reactive({}) // fieldname -> note; present means flagged

const long = { day: 'numeric', month: 'short', year: 'numeric' }
const stamp = (s) => new Date(String(s).replace(' ', 'T'))
const submitted = computed(() => {
  const r = rec.value
  if (!r?.submitted_on) return ''
  const days = Math.max(0, Math.floor((Date.now() - stamp(r.submitted_on)) / 864e5))
  return [t('Submitted {0}', fmt(stamp(r.submitted_on), { day: 'numeric', month: 'short' })),
    r.can_validate ? t(days === 1 ? 'waiting 1 day' : 'waiting {0} days', days) : ''].filter(Boolean).join(' · ')
})

// Every field the fellow filled in, plus files kept in a field: each can be ticked.
const rows = computed(() => {
  if (!rec.value) return []
  const fields = rec.value.sections.flatMap((s) => s.rows)
  const files = rec.value.documents.filter((d) => d.fieldname).map((d) => ({ fieldname: d.fieldname, label: d.label, value: d.name, type: 'Attach' }))
  return [...fields, ...files].filter((r) => r.fieldname)
})
const links = computed(() => (rec.value?.documents || []))
const count = computed(() => Object.keys(picked).length)
const fixing = computed(() => !!(count.value || feedback.value.trim()))

function show(row) {
  if (row.type === 'Date') return fmt(day(row.value), long)
  if (row.type === 'Datetime') return fmt(stamp(row.value), { ...long, hour: 'numeric', minute: '2-digit' })
  return tv(row.value)
}
function toggle(fieldname) {
  if (picked[fieldname] !== undefined) delete picked[fieldname]
  else picked[fieldname] = ''
}

async function load() {
  error.value = ''
  try {
    rec.value = await getRecord(route.params.slug, route.params.name)
    // Fields already flagged and not yet fixed start ticked.
    for (const f of rec.value.flags || []) picked[f.fieldname] = f.note || ''
    await nextTick()
    heading.value?.focus()
  } catch (e) {
    error.value = e.message
  }
}

async function send(decision) {
  failure.value = ''
  if (decision === 'Flagged' && !fixing.value) {
    failure.value = t('Tick a field or write what needs fixing.')
    return
  }
  busy.value = true
  try {
    const flags = Object.entries(picked).map(([fieldname, note]) => ({ fieldname, note }))
    await decide(rec.value.slug, rec.value.name, decision, decision === 'Flagged' ? flags : [], feedback.value)
    router.replace({ path: '/validate', query: { done: decision === 'Validated' ? 'validated' : 'sent', title: rec.value.title, record: `${rec.value.slug}/${encodeURIComponent(rec.value.name)}` } })
  } catch (e) {
    failure.value = e.message
  } finally {
    busy.value = false
  }
}

const back = () => (window.history.state?.back ? router.back() : router.replace('/validate'))
onMounted(load)
</script>

<style scoped>
.check-page { min-height: 100dvh; display: flex; flex-direction: column; }
/* Inside the desktop frame: no phone-height page, buttons under the content. */

.check { flex: 1; gap: 1.5rem; padding-bottom: 2.5rem; }
.title { display: flex; flex-direction: column; gap: 0.5rem; }
.title h1:focus { outline: none; }
.sub, .hint { color: var(--muted-foreground); font-size: 0.875rem; }
.fields { list-style: none; margin: 0; padding: 0; display: flex; flex-direction: column; gap: 0.75rem; }
.fields li { border: 1px solid var(--border); border-radius: 5px; }
.fields li.on { border: 1.5px solid var(--danger); background: #faece9; }
.pick { display: flex; align-items: flex-start; gap: 0.875rem; padding: 0.875rem 1rem; cursor: pointer; }
.pick input { width: 1.75rem; height: 1.75rem; margin: 0.125rem 0 0; flex: none; border-color: #969999; }
/* Oat fills a ticked box with the primary colour; a flag is red. */
.pick input:checked { background-color: var(--danger); border-color: var(--danger); }
.pick .text { display: flex; flex-direction: column; gap: 2px; min-width: 0; }
.lab { font-size: 0.8125rem; color: var(--muted-foreground); }
.on .lab { color: var(--danger); font-weight: 600; }
.pick strong { font-weight: 600; white-space: pre-line; overflow-wrap: anywhere; }
.why { margin: 0 1rem 0.875rem; width: calc(100% - 2rem); background: var(--background); font-size: 1rem; }
.links { list-style: none; margin: 0; padding: 0; display: flex; flex-wrap: wrap; gap: 0.5rem 1rem; }
.links a { color: var(--primary); font-weight: 600; text-underline-offset: 3px; }
.field { display: flex; flex-direction: column; gap: 0.5rem; }
.actions { position: sticky; bottom: 0; z-index: 1; display: flex; gap: 0.75rem; width: 100%; max-width: 28rem; margin: 0 auto; padding: 1rem 2.375rem calc(1.5rem + env(safe-area-inset-bottom)); border-top: 1px solid var(--border); background: var(--background); }
.actions .primary { flex: 1; min-height: 3.75rem; }
.actions .danger:not(.outline) { flex: 1.6; background: var(--danger); border-color: var(--danger); }
.actions .danger.outline { color: var(--danger); border-color: var(--danger); }
.actions .primary:not(.danger):not(.outline) { flex: 1.6; }
.empty { color: var(--muted-foreground); }
</style>

<style>
/* Inside the desktop frame: no phone-height page, buttons under the content. */
.office .check-page { min-height: 0; max-width: 48rem; }
.office .check-page .actions { position: static; margin: 0; max-width: none; padding: 1.5rem 0 0; }
</style>
