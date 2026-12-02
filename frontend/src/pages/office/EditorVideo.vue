<!-- One video for the editor: what the fellow made, what the team said, and
     where to hand back the edited cut. -->
<template>
  <div class="office-page">
    <RouterLink to="/office/editor" class="back">‹ {{ t('Videos to edit') }}</RouterLink>
    <StateBlock v-if="error" kind="error" :message="error" @retry="load" />
    <StateBlock v-else-if="!v" kind="loading" />
    <template v-else>
      <div class="head">
        <div>
          <h1>{{ v.title }}<span v-if="v.kind === 'Audio'" class="tag info kind">{{ t('Audio') }}</span></h1>
          <p class="sub">{{ [v.fellow_name, tv(v.district), tv(v.state)].filter(Boolean).join(' · ') }}</p>
        </div>
        <span class="tag" :class="STATUS[stage][1]">{{ t(STATUS[stage][0]) }}</span>
      </div>
      <p v-if="sent" class="callout ok" role="status">{{ t('Edited video sent. The Nyaaya team will publish it.') }}</p>

      <div class="split">
        <div class="block">
          <section class="panel">
            <h2 class="section-title">{{ t('From the fellow') }}</h2>
            <dl>
              <div v-if="v.topic"><dt>{{ t('Topic') }}</dt><dd>{{ tv(v.topic) }}</dd></div>
              <div v-if="v.deadline"><dt>{{ t('Target date') }}</dt><dd>{{ long(v.deadline) }}</dd></div>
              <div v-if="v.sent_on"><dt>{{ t('Sent for editing') }}</dt><dd>{{ long(v.sent_on) }}</dd></div>
            </dl>
            <a v-if="v.raw_url" :href="v.raw_url" target="_blank" rel="noopener" class="btn outline">{{ t(v.kind === 'Audio' ? 'Open the raw audio' : 'Open the raw video') }}</a>
            <p v-else class="muted">{{ t(v.kind === 'Audio' ? 'No raw audio link yet.' : 'No raw video link yet.') }}</p>
            <template v-if="v.captions">
              <h3 class="label">{{ t('Caption suggestions') }}</h3>
              <p class="text">{{ v.captions }}</p>
            </template>
          </section>

          <section class="panel">
            <h2 class="section-title">{{ t('Feedback and notes') }}</h2>
            <ol v-if="v.feedback.length" class="notes">
              <li v-for="(f, i) in v.feedback" :key="i">
                <p class="text">{{ f.comment }}</p>
                <p class="muted small">{{ [f.by, f.on && long(f.on)].filter(Boolean).join(' · ') }}</p>
              </li>
            </ol>
            <p v-else class="muted">{{ t('No feedback on this video.') }}</p>
          </section>
        </div>

        <section class="panel">
          <h2 class="section-title">{{ t(v.kind === 'Audio' ? 'Edited audio' : 'Edited video') }}</h2>
          <template v-if="v.status === 'Published'">
            <p>{{ t('Published on {0}.', long(v.published_on)) }}</p>
            <a v-if="v.published_url" :href="v.published_url" target="_blank" rel="noopener" class="btn outline">{{ t('Open the published video') }}</a>
          </template>
          <template v-else-if="v.can_submit">
            <p v-if="v.edited_url" class="muted">
              {{ t('You sent this link. Sending a new one replaces it.') }}
              <a :href="v.edited_url" target="_blank" rel="noopener" class="link">{{ v.edited_url }}</a>
            </p>
            <form class="form" novalidate @submit.prevent="submit">
              <Field id="url" :label="t('Edited video link')" required :hint="t('A Google Drive link anyone at Nyaaya can open.')" :error="urlError">
                <input id="url" v-model="url" class="box" type="url" inputmode="url" placeholder="https://drive.google.com/…" :aria-invalid="!!urlError" />
              </Field>
              <Field id="note" :label="t('Note for the team (optional)')">
                <textarea id="note" v-model="note" class="box" rows="3"></textarea>
              </Field>
              <p v-if="failure" class="error" role="alert">{{ failure }}</p>
              <button type="submit" class="btn solid" :disabled="busy">{{ busy ? t('Sending…') : t(v.edited_url ? 'Replace edited video' : 'Send edited video') }}</button>
            </form>
          </template>
          <p v-else class="muted">{{ t('This video is back with the fellow for changes. It returns here when the team sends it again.') }}</p>
        </section>
      </div>
    </template>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import StateBlock from '../../components/StateBlock.vue'
import Field from '../../components/form/Field.vue'
import { editor } from '../../api'
import { t, tv, fmt, day } from '../../i18n'

const STATUS = {
  todo: ['To edit', 'warn'],
  'Final Uploaded': ['Edited', 'info'],
  Published: ['Published', 'good'],
  back: ['With the fellow', 'bad'],
}
const route = useRoute()
const v = ref(null)
const error = ref('')
const url = ref('')
const note = ref('')
const urlError = ref('')
const failure = ref('')
const busy = ref(false)
const sent = ref(false)

const stage = computed(() => (STATUS[v.value.status] ? v.value.status : v.value.can_submit ? 'todo' : 'back'))
const long = (d) => fmt(day(String(d).slice(0, 10)), { day: 'numeric', month: 'short', year: 'numeric' })

async function load() {
  error.value = ''
  try {
    v.value = await editor('video', { name: route.params.name })
  } catch (e) {
    error.value = e.message
  }
}

async function submit() {
  urlError.value = ''
  failure.value = ''
  if (!url.value.trim()) {
    urlError.value = t('Paste the link to the edited video.')
    return
  }
  busy.value = true
  try {
    await editor('submit', { name: v.value.name, url: url.value, note: note.value })
    sent.value = true
    url.value = ''
    note.value = ''
    await load()
  } catch (e) {
    failure.value = e.message
  } finally {
    busy.value = false
  }
}
onMounted(load)
</script>

<style scoped src="./office.css"></style>
<style scoped>
.kind { margin-left: 0.75rem; vertical-align: middle; }
.back { color: var(--primary); font-weight: 600; text-decoration: none; margin-bottom: -1rem; }
.split { grid-template-columns: 1fr 1fr; }
@media (max-width: 1023px) { .split { grid-template-columns: 1fr; } }
.panel { padding: 1.25rem; border: 1px solid var(--border); border-radius: 6px; display: flex; flex-direction: column; gap: 0.875rem; min-width: 0; }
dl { margin: 0; display: flex; flex-direction: column; gap: 0.5rem; }
dl div { display: grid; grid-template-columns: 9rem 1fr; gap: 0.75rem; }
dt { color: var(--muted-foreground); }
dd { margin: 0; font-weight: 600; }
.label { font-family: var(--font-label); font-size: 1rem; font-weight: 500; color: var(--primary); margin: 0.25rem 0 0; }
.text { white-space: pre-line; line-height: 1.5; overflow-wrap: anywhere; }
.notes { list-style: none; margin: 0; padding: 0; display: flex; flex-direction: column; gap: 0.75rem; }
.notes li { padding: 0.75rem 1rem; border-radius: 5px; background: var(--secondary); }
.muted { color: var(--muted-foreground); }
.small { font-size: 0.875rem; margin-top: 0.25rem; }
.link { display: block; color: var(--primary); overflow-wrap: anywhere; margin-top: 0.25rem; }
.form { display: flex; flex-direction: column; gap: 1.25rem; }
.ok { color: var(--success); font-weight: 600; }
.btn { align-self: flex-start; }
</style>
