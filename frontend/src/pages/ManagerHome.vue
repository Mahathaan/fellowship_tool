<!-- A State Manager's or Coordinator's day: what waits for their check, this
     week's hearings, and fellows who have gone quiet. -->
<template>
  <main class="screen mhome">
    <header>
      <h1>{{ t('Namaste, {0}', firstName) }}</h1>
      <p class="intro">{{ intro }}</p>
    </header>

    <RouterLink v-if="canAdd" to="/add" class="add">
      <Icon name="plus" />
      {{ t('Add new record') }}
    </RouterLink>

    <OutboxNotice v-if="canAdd" />

    <p v-if="error" class="error" role="alert">
      {{ error }} <button class="link" type="button" @click="load">{{ t('Try again') }}</button>
    </p>
    <p v-else-if="!data" class="empty" aria-busy="true">{{ t('Loading…') }}</p>

    <template v-if="data">
      <ul class="counts">
        <li class="lead">
          <RouterLink to="/validate">
            <b>{{ s.validations_waiting ?? queue.length }}</b>
            <span>{{ t('Waiting for you to validate') }}</span>
          </RouterLink>
        </li>
        <li><b>{{ s.sessions_this_month ?? 0 }}</b><span>{{ t('Awareness sessions this month') }}</span></li>
        <li><b>{{ s.counsellings_this_month ?? 0 }}</b><span>{{ t('Counselling this month') }}</span></li>
        <li><b>{{ s.cases_open ?? 0 }}</b><span>{{ t('Cases in court') }}</span></li>
      </ul>

      <section>
        <div class="section-head">
          <h2 class="section-title">{{ t('Waiting for validation') }}</h2>
          <RouterLink v-if="queue.length" to="/validate" class="more">{{ t('See all {0}', s.validations_waiting ?? queue.length) }}</RouterLink>
        </div>
        <ul v-if="queue.length" class="rows">
          <li v-for="r in queue.slice(0, 3)" :key="r.doctype + r.name">
            <RecordRow :to="`/validate/${DOCTYPE_SLUG[r.doctype]}/${encodeURIComponent(r.name)}`" :title="r.title || r.name"
              :sub="waitingLine(r, t, KIND_LABEL)" :status="{ label: 'Review', tone: 'info' }" />
          </li>
        </ul>
        <p v-else class="empty">{{ t('Nothing is waiting for you.') }}</p>
      </section>

      <section>
        <div class="section-head">
          <h2 class="section-title">{{ t('Hearings this week') }}</h2>
          <RouterLink to="/calendar" class="more">{{ t('Calendar') }}</RouterLink>
        </div>
        <ul v-if="hearings.length" class="rows">
          <li v-for="h in hearings" :key="h.doctype + h.name + h.date">
            <RecordRow :to="recordLink(h.doctype, h.name)" :title="h.case_title || h.court || h.case_number || h.name"
              :sub="[fmt(day(h.date), { weekday: 'short', day: 'numeric', month: 'short' }), h.case_title ? h.court : h.case_number].filter(Boolean).join(' · ')"
              :status="h.fellow_name ? { label: h.fellow_name.split(' ')[0], tone: 'neutral' } : null" />
          </li>
        </ul>
        <p v-else class="empty">{{ t('No hearings in the next 7 days.') }}</p>
      </section>

      <section v-if="team.inactive?.length">
        <h2 class="section-title">{{ t('Needs attention') }}</h2>
        <ul class="rows">
          <li v-for="f in team.inactive" :key="f.user">
            <RecordRow :to="null" :title="f.full_name"
              :sub="f.days === null ? t('No records yet') : t('No records for {0} days', f.days)"
              :status="{ label: 'Inactive', tone: 'bad' }" />
            <a v-if="f.mobile_no" :href="`tel:${f.mobile_no}`" class="call">{{ t('Call {0}', f.full_name.split(' ')[0]) }}</a>
          </li>
        </ul>
      </section>
    </template>
  </main>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import Icon from '../components/Icon.vue'
import OutboxNotice from '../components/OutboxNotice.vue'
import RecordRow from '../components/RecordRow.vue'
import { dashboard } from '../api'
import { DOCTYPE_SLUG, KIND_LABEL, recordLink, waitingLine } from '../lib/records'
import { session } from '../session'
import { t, fmt, day, tv } from '../i18n'

const user = session.user
const firstName = (user.full_name || '').split(' ')[0]
const data = ref(null)
const error = ref('')

// State Managers file records like fellows; coordinators and IT only check them.
const canAdd = user.role === 'State Manager'
const s = computed(() => data.value?.stats || {})
const queue = computed(() => data.value?.pending_validations || [])
const hearings = computed(() => data.value?.hearings_week || [])
const team = computed(() => data.value?.team || {})
const ROLE = { 'State Manager': 'State manager', Coordinator: 'Coordinator', 'Central Team IT': 'Central team IT' }
const intro = computed(() =>
  [t(ROLE[user.role] || user.role), tv(user.state), team.value.fellows ? t(team.value.fellows === 1 ? '1 fellow' : '{0} fellows', team.value.fellows) : '']
    .filter(Boolean).join(' · '),
)

async function load() {
  error.value = ''
  try {
    data.value = await dashboard()
  } catch (e) {
    error.value = e.message
  }
}
onMounted(load)
</script>

<style scoped>
.mhome { gap: 2rem; padding-bottom: 2rem; min-height: 0; }
.add {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 0.625rem;
  min-height: 4rem;
  padding: 1.125rem 1.25rem;
  border-radius: 0.625rem;
  background: var(--primary);
  color: var(--primary-foreground);
  font-size: 1.25rem;
  font-weight: 700;
  text-decoration: none;
}
.counts { list-style: none; margin: 0; padding: 0; display: grid; grid-template-columns: 1fr 1fr; gap: 1rem; }
.counts li, .counts a { display: flex; flex-direction: column; gap: 2px; }
.counts li { padding: 0.875rem 1rem; border: 1px solid var(--primary); border-radius: 5px; }
.counts li.lead { padding: 0; background: #e7f1f2; }
.counts li.lead a { padding: 0.875rem 1rem; color: inherit; text-decoration: none; height: 100%; }
.counts b { font-family: var(--font-serif); font-size: 1.5rem; line-height: 1.3; }
.counts span { color: var(--muted-foreground); font-size: 0.875rem; line-height: 1.4; overflow-wrap: anywhere; }
section { display: flex; flex-direction: column; gap: 0.25rem; }
.section-head { display: flex; align-items: center; justify-content: space-between; }
.more { color: var(--primary); font-weight: 600; text-underline-offset: 3px; padding: 0.5rem 0; }
.rows { list-style: none; margin: 0; padding: 0; }
.rows li + li { border-top: 1px solid var(--border); }
.call { display: inline-block; margin: -0.375rem 0 0.75rem; color: var(--primary); font-weight: 600; text-underline-offset: 3px; }
.empty { color: var(--muted-foreground); padding: 0.5rem 0; }
</style>
