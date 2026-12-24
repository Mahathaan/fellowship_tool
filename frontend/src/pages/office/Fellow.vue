<!-- One fellow's work for whoever looks after them: a calendar to look back through,
     then every record they have made, newest first. -->
<template>
  <div class="office-page">
    <BackButton @back="back" />
    <StateBlock v-if="error && !fellow && !rows.length" kind="error" :message="error" @retry="open" />
    <template v-else>
      <div v-if="fellow" class="head">
        <div>
          <h1>{{ fellow.full_name }}</h1>
          <p class="sub">{{ [tv(fellow.state), total !== null && t(total === 1 ? '1 record' : '{0} records', total)].filter(Boolean).join(' · ') }}</p>
        </div>
      </div>
      <div class="columns">
        <section :aria-label="t('Calendar')"><MonthCalendar :fellow="user" /></section>
        <section class="block">
          <h2 class="section-title">{{ t('All records') }}</h2>
          <div class="filters">
            <label class="sr" for="kind">{{ t('Kind of record') }}</label>
            <select id="kind" v-model="kind">
              <option value="">{{ t('All types') }}</option>
              <option v-for="k in KINDS" :key="k" :value="k">{{ t(KIND_LABEL[k]) }}</option>
            </select>
          </div>
          <StateBlock v-if="error" kind="error" :message="error" @retry="load()" />
          <ul v-if="rows.length" class="rows">
            <li v-for="r in rows" :key="r.doctype + r.name">
              <RecordRow :to="`/office/records/${r.slug}/${encodeURIComponent(r.name)}`" :title="r.title" :sub="sub(r)" :status="badge(r)" />
            </li>
          </ul>
          <StateBlock v-if="loading" kind="loading" />
          <p v-else-if="!rows.length && !error" class="empty">{{ t('No records yet') }}</p>
          <button v-else-if="rows.length < total" type="button" class="primary outline" @click="load(true)">{{ t('Show more') }}</button>
        </section>
      </div>
    </template>
  </div>
</template>

<script setup>
import { ref, watch, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import BackButton from '../../components/BackButton.vue'
import MonthCalendar from '../../components/MonthCalendar.vue'
import RecordRow from '../../components/RecordRow.vue'
import StateBlock from '../../components/StateBlock.vue'
import { office, listRecords } from '../../api'
import { seen } from '../../lib/seen'
import { KIND_LABEL, badge } from '../../lib/records'
import { t, tv, fmt, day } from '../../i18n'

const KINDS = ['awareness', 'counselling', 'prelitigation', 'onboarding', 'activity', 'video']
const PAGE = 30
const route = useRoute()
const router = useRouter()
const user = route.params.user
const fellow = ref(null)
const rows = ref([])
const total = ref(null)
const kind = ref('')
const loading = ref(false)
const error = ref('')
const sub = (r) =>
  [t(KIND_LABEL[r.kind] || r.kind), r.date && fmt(day(r.date), { day: 'numeric', month: 'short', year: 'numeric' })].filter(Boolean).join(' · ')

let ticket = 0
async function load(more = false) {
  const mine = ++ticket
  if (!more) rows.value = []
  loading.value = true
  error.value = ''
  try {
    const res = await listRecords({ fellow: user, kind: kind.value || null, start: rows.value.length, limit: PAGE })
    if (mine !== ticket) return
    rows.value.push(...res.records)
    total.value = res.total
  } catch (e) {
    if (mine === ticket) error.value = e.message
  } finally {
    if (mine === ticket) loading.value = false
  }
}
async function open() {
  error.value = ''
  load()
  try {
    await seen(`fellow:${user}`, () => office('fellow', { user }), (v) => { fellow.value = v })
  } catch (e) {
    error.value = e.message
  }
}
const back = () => (window.history.state?.back ? router.back() : router.replace('/office/fellows'))
watch(kind, () => load())
onMounted(open)
</script>

<style scoped src="./office.css"></style>
<style scoped>
.columns { display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); gap: 3rem; align-items: start; }
.rows { list-style: none; margin: 0; padding: 0; }
.rows li + li { border-top: 1px solid var(--border); }
.empty { color: var(--muted-foreground); }
.sr { position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%); }
@media (max-width: 1023px) { .columns { grid-template-columns: minmax(0, 1fr); gap: 2rem; } }
</style>
