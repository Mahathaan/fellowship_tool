<template>
  <div class="office-page">
    <div class="head">
      <div>
        <h1>{{ t('Video pipeline') }}</h1>
        <p class="sub">{{ t('Fellows’ videos from first upload to publishing') }}</p>
      </div>
    </div>
    <div class="filters">
      <label class="sr" for="state">{{ t('State') }}</label>
      <select v-if="states.length > 1" id="state" v-model="state">
        <option value="">{{ t('State: All') }}</option>
        <option v-for="s in states" :key="s" :value="s">{{ tv(s) }}</option>
      </select>
      <label class="dates">{{ t('Target month') }} <input v-model="month" type="month" /></label>
      <button v-if="month" type="button" class="chip" @click="month = ''">{{ t('All months') }}</button>
    </div>
    <p v-if="failure" class="error" role="alert">{{ failure }}</p>
    <StateBlock v-if="error" kind="error" :message="error" @retry="load" />
    <StateBlock v-else-if="!columns" kind="loading" />
    <div v-else class="board">
      <section v-for="c in columns" :key="c.status" class="col">
        <h2>{{ t(c.label) }} <span>{{ c.cards.length }}</span></h2>
        <div v-for="v in c.cards" :key="v.name" class="card">
          <RouterLink :to="`/office/records/video/${encodeURIComponent(v.name)}`">
            <strong>{{ v.title }}</strong>
            <span v-if="v.kind !== 'Explainer video'" class="kind">{{ t(v.kind === 'Audio' ? 'Audio only' : 'Feedback video from participants') }}</span>
            <span>{{ [v.fellow_name, v.date && fmt(day(v.date), { day: 'numeric', month: 'short' })].filter(Boolean).join(' · ') }}</span>
          </RouterLink>
          <button v-if="canSend && SENDABLE.includes(c.status) && v.kind !== 'Feedback video'" type="button" class="send" :disabled="busy === v.name" @click="send(v)">
            {{ busy === v.name ? t('Sending…') : t('Send to editor') }}
          </button>
        </div>
        <p v-if="!c.cards.length" class="none">{{ t('None') }}</p>
      </section>
    </div>
    <p class="foot">{{ t('Fellows and editors hand in videos as Drive links, so the app never stores large files. Feedback is given on the video’s record.') }} {{ t('Send a video to the editor once it is ready to edit; it shows in their queue.') }}</p>
  </div>
</template>

<script setup>
import { ref, watch, onMounted } from 'vue'
import StateBlock from '../../components/StateBlock.vue'
import { office } from '../../api'
import { t, fmt, day, tv } from '../../i18n'

const columns = ref(null)
const states = ref([])
const state = ref('')
const month = ref('')
const error = ref('')
const canSend = ref(false)
const busy = ref('')
const failure = ref('')
const SENDABLE = ['Raw Uploaded', 'Revised']
async function send(v) {
  failure.value = ''
  busy.value = v.name
  try {
    await office('send_to_editor', { name: v.name })
    await load()
  } catch (e) {
    failure.value = e.message
  } finally {
    busy.value = ''
  }
}
async function load() {
  error.value = ''
  try {
    const res = await office('video_pipeline', { state: state.value || null, month: month.value || null })
    columns.value = res.columns
    states.value = res.states
    canSend.value = res.can_send
  } catch (e) {
    error.value = e.message
  }
}
watch([state, month], load)
onMounted(load)
</script>

<style scoped src="./office.css"></style>
<style scoped>
.board { display: grid; grid-template-columns: repeat(6, minmax(8.5rem, 1fr)); gap: 0.875rem; overflow-x: auto; align-items: start; }
.col { padding: 0.75rem; border-radius: 6px; background: #f6f6f6; display: flex; flex-direction: column; gap: 0.625rem; }
.col h2 { font-family: inherit; font-size: 1rem; font-weight: 700; padding: 0.25rem 0.25rem 0.375rem; }
.col h2 span { color: var(--muted-foreground); font-weight: 400; margin-left: 0.25rem; }
.card { display: flex; flex-direction: column; gap: 0.625rem; padding: 0.75rem; border: 1px solid var(--border); border-radius: 5px; background: var(--background); }
.card a { display: flex; flex-direction: column; gap: 0.25rem; color: var(--foreground); text-decoration: none; }
.send { width: auto; max-width: 100%; align-self: flex-start; min-height: 2.25rem; padding: 0.375rem 0.75rem; line-height: 1.3; text-align: left; border: 1px solid var(--primary); border-radius: 0.5rem; background: var(--background); color: var(--primary); font-size: 0.875rem; font-weight: 700; }
.card strong { font-weight: 600; line-height: 1.35; }
.card span { color: var(--muted-foreground); font-size: 0.875rem; }
.none { color: var(--muted-foreground); font-size: 0.875rem; padding: 0 0.25rem; }
.dates { display: inline-flex; align-items: center; gap: 0.5rem; font-weight: 600; }
.sr { position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%); }
</style>
