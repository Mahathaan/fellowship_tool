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
    <StateBlock v-if="error" kind="error" :message="error" @retry="load" />
    <StateBlock v-else-if="!columns" kind="loading" />
    <div v-else class="board">
      <section v-for="c in columns" :key="c.status" class="col">
        <h2>{{ t(c.label) }} <span>{{ c.cards.length }}</span></h2>
        <RouterLink v-for="v in c.cards" :key="v.name" :to="`/office/records/video/${encodeURIComponent(v.name)}`" class="card">
          <strong>{{ v.title }}</strong>
          <span>{{ [v.fellow_name, v.date && fmt(day(v.date), { day: 'numeric', month: 'short' })].filter(Boolean).join(' · ') }}</span>
        </RouterLink>
        <p v-if="!c.cards.length" class="none">{{ t('None') }}</p>
      </section>
    </div>
    <p class="foot">{{ t('Fellows and editors hand in videos as Drive links, so the app never stores large files. Feedback is given on the video’s record.') }}</p>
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
async function load() {
  error.value = ''
  try {
    const res = await office('video_pipeline', { state: state.value || null, month: month.value || null })
    columns.value = res.columns
    states.value = res.states
  } catch (e) {
    error.value = e.message
  }
}
watch([state, month], load)
onMounted(load)
</script>

<style scoped src="./office.css"></style>
<style scoped>
.board { display: grid; grid-template-columns: repeat(5, minmax(10rem, 1fr)); gap: 0.875rem; overflow-x: auto; align-items: start; }
.col { padding: 0.75rem; border-radius: 6px; background: #f6f6f6; display: flex; flex-direction: column; gap: 0.625rem; }
.col h2 { font-family: inherit; font-size: 1rem; font-weight: 700; padding: 0.25rem 0.25rem 0.375rem; }
.col h2 span { color: var(--muted-foreground); font-weight: 400; margin-left: 0.25rem; }
.card { display: flex; flex-direction: column; gap: 0.25rem; padding: 0.75rem; border: 1px solid var(--border); border-radius: 5px; background: var(--background); color: var(--foreground); text-decoration: none; }
.card strong { font-weight: 600; line-height: 1.35; }
.card span { color: var(--muted-foreground); font-size: 0.875rem; }
.none { color: var(--muted-foreground); font-size: 0.875rem; padding: 0 0.25rem; }
.dates { display: inline-flex; align-items: center; gap: 0.5rem; font-weight: 600; }
.sr { position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%); }
</style>
