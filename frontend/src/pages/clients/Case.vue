<!-- One case in court: the next hearing first, then the case's numbers, what has
     happened so far, and the client it belongs to. -->
<template>
  <main class="screen case">
    <BackButton @back="back" />
    <StateBlock v-if="error" kind="error" :message="error" @retry="load" />
    <StateBlock v-else-if="!k" kind="loading" />

    <template v-if="k">
      <header class="title">
        <p class="section-title">{{ t('Case in court') }}</p>
        <h1 ref="heading" tabindex="-1">{{ k.title }}</h1>
        <p class="sub">{{ [tv(k.case_type), k.court].filter(Boolean).join(' · ') }}</p>
      </header>

      <div class="next" :class="{ passed: k.needs_date }">
        <p class="label">{{ t(k.last_hearing && !k.next_hearing ? 'Last hearing' : 'Next hearing') }}</p>
        <p class="when">{{ hearing ? fmt(day(hearing), { weekday: 'short', day: 'numeric', month: 'short', year: 'numeric' }) : t('Not known yet') }}</p>
        <p v-if="k.needs_date">{{ k.mine ? t('This date has passed. Add a case update with the next date.') : t('This date has passed. Check with {0} for the next hearing date.', k.fellow_name) }}</p>
        <p v-if="k.stage" class="muted">{{ t('Stage: {0}', k.stage) }}</p>
      </div>
      <p v-if="k.cnr_number" class="note">{{ t('Hearing dates are checked with eCourts every day.') }}</p>

      <dl v-if="k.cnr_number || k.case_number || k.date_of_filing" class="card">
        <div v-if="k.cnr_number"><dt>{{ t('CNR number') }}</dt><dd>{{ k.cnr_number }}</dd></div>
        <div v-if="k.case_number"><dt>{{ t('Case number') }}</dt><dd>{{ k.case_number }}</dd></div>
        <div v-if="k.date_of_filing"><dt>{{ t('Filed on') }}</dt><dd>{{ long(k.date_of_filing) }}</dd></div>
      </dl>

      <RouterLink v-if="k.can_update" :to="{ path: '/add/case-update', query: { case: k.name } }" class="button">{{ t('Add a case update') }}</RouterLink>

      <section>
        <h2 class="section-title">{{ t('Hearing history') }}</h2>
        <ul v-if="k.history.length" class="rows">
          <li v-for="(h, i) in k.history" :key="i">
            <strong>{{ long(h.date) }}</strong>
            <p>{{ [h.text, h.next_date && t('Next date {0}.', long(h.next_date))].filter(Boolean).join(' ') }}</p>
            <p v-if="h.by" class="by">{{ h.by }}<template v-if="h.document"> · <a :href="h.document" target="_blank" rel="noopener">{{ t('Document') }}</a></template></p>
          </li>
        </ul>
        <p v-else class="empty">{{ t('No case updates yet.') }}</p>
      </section>

      <section>
        <div class="section-head">
          <h2 class="section-title">{{ t('Client and documents') }}</h2>
          <RouterLink v-if="k.client" :to="`/clients/${encodeURIComponent(k.client)}`" class="more">{{ t('Open') }}</RouterLink>
        </div>
        <dl class="card">
          <div><dt>{{ t('Client') }}</dt><dd>{{ [k.client_name, ...k.client_about.map(tv)].filter(Boolean).join(' · ') }}</dd></div>
          <div v-if="k.documents.length || k.documents_collected">
            <dt>{{ t('Documents') }}</dt>
            <dd>
              <template v-for="(d, i) in k.documents" :key="d.url"><a :href="d.url" target="_blank" rel="noopener">{{ t(d.label) }}</a><template v-if="i < k.documents.length - 1">, </template></template>
              <span v-if="k.documents_collected" class="collected">{{ k.documents_collected }}</span>
            </dd>
          </div>
        </dl>
        <RouterLink :to="`/records/onboarding/${encodeURIComponent(k.name)}`" class="link-row">{{ t('See the full onboarding record') }}</RouterLink>
      </section>

      <Comments doctype="New Client Onboarding" :name="k.name" :empty="t('No comments yet.')" />
    </template>
  </main>
</template>

<script setup>
import { ref, computed, onMounted, nextTick } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import BackButton from '../../components/BackButton.vue'
import Comments from '../../components/Comments.vue'
import StateBlock from '../../components/StateBlock.vue'
import { getCase } from '../../api'
import { seen } from '../../lib/seen'
import { t, fmt, day, tv } from '../../i18n'

const route = useRoute()
const router = useRouter()
const k = ref(null)
const error = ref('')
const heading = ref(null)
const hearing = computed(() => k.value.next_hearing || k.value.last_hearing)
const long = (d) => fmt(day(d), { day: 'numeric', month: 'short', year: 'numeric' })

async function load() {
  error.value = ''
  try {
    await seen(`case:${route.params.name}`, () => getCase(route.params.name), (v) => { k.value = v })
    await nextTick()
    heading.value?.focus()
  } catch (e) {
    error.value = e.message
  }
}
const back = () => (window.history.state?.back ? router.back() : router.replace('/clients'))
onMounted(load)
</script>

<style scoped>
.case { gap: 1.5rem; padding-bottom: 2.5rem; }
.title { display: flex; flex-direction: column; gap: 0.375rem; }
.title h1:focus { outline: none; }
.sub, .muted, .note { color: var(--muted-foreground); }
.note { font-size: 0.875rem; margin-top: -0.75rem; }
.next { padding: 1rem 1.125rem; border-radius: 5px; background: #e7f1f2; display: flex; flex-direction: column; gap: 0.375rem; }
.next .label { color: var(--primary); font-family: var(--font-label); font-weight: 500; }
.next .when { font-family: var(--font-serif); font-size: 1.375rem; font-weight: 700; }
.next.passed { background: #fdf3e4; }
.next.passed .label { color: var(--warning); }
.card { margin: 0; padding: 1rem; border: 1px solid var(--border); border-radius: 5px; display: flex; flex-direction: column; gap: 0.875rem; }
.card dt { color: var(--muted-foreground); font-size: 0.875rem; }
.card dd { margin: 2px 0 0; font-weight: 600; }
.card a { color: var(--primary); }
.collected { display: block; font-weight: 400; margin-top: 2px; white-space: pre-line; }
section { display: flex; flex-direction: column; gap: 0.5rem; }
.section-head { display: flex; align-items: center; justify-content: space-between; }
.more, .link-row { color: var(--primary); font-weight: 600; text-underline-offset: 3px; }
.rows { list-style: none; margin: 0; padding: 0; }
.rows li { padding: 0.75rem 0; display: flex; flex-direction: column; gap: 2px; }
.rows li + li { border-top: 1px solid var(--border); }
.by { color: var(--muted-foreground); font-size: 0.875rem; }
.by a { color: var(--primary); font-weight: 600; }
.button { display: flex; align-items: center; justify-content: center; min-height: 3.25rem; border-radius: 0.625rem; background: var(--primary); color: var(--primary-foreground); font-weight: 700; text-decoration: none; }
.empty { color: var(--muted-foreground); }
</style>
