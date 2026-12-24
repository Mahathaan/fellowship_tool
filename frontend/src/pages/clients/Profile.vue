<!-- One client: who they are, every step of help so far, what comes next, and the
     next piece of work to add for them. -->
<template>
  <main class="screen client">
    <BackButton @back="back" />
    <StateBlock v-if="error" kind="error" :message="error" @retry="load" />
    <StateBlock v-else-if="!c" kind="loading" />

    <template v-if="c">
      <header class="title">
        <p class="section-title">{{ t('Client') }}</p>
        <h1 ref="heading" tabindex="-1">{{ c.client_name }}</h1>
        <p v-if="about" class="sub">{{ tv(about) }}</p>
      </header>

      <dl class="card">
        <div v-if="c.contact_number"><dt>{{ t('Contact number') }}</dt><dd><a :href="`tel:${c.contact_number}`">{{ c.contact_number }}</a></dd></div>
        <div v-if="c.location"><dt>{{ t('Location') }}</dt><dd>{{ c.location }}</dd></div>
        <div v-if="c.how_they_came"><dt>{{ t('How they came') }}</dt><dd>{{ tv(c.how_they_came) }}</dd></div>
        <div><dt>{{ t('Stage') }}</dt><dd>{{ t(LAYER_LABEL[c.layer] || c.layer) }}</dd></div>
      </dl>

      <label v-if="c.can_hide_name" class="hide">
        <input type="checkbox" :checked="c.name_hidden" :disabled="hiding" @change="setHidden($event.target.checked)" />
        <span>{{ t('Sensitive case: show initials instead of the name') }}</span>
      </label>
      <p v-else-if="c.name_hidden" class="muted">{{ t('Shown by initials, because the client is 18 or younger or the case is sensitive.') }}</p>
      <p v-if="hideError" class="error" role="alert">{{ hideError }}</p>

      <section>
        <h2 class="section-title">{{ t('Journey') }}</h2>
        <ol v-if="c.journey.length || c.next" class="journey">
          <li v-for="s in c.journey" :key="s.doctype + s.name">
            <span class="dot" aria-hidden="true"></span>
            <RouterLink :to="stepLink(s)" class="step">
              <strong>{{ t(KIND_LABEL[s.kind] || s.kind) }}</strong>
              <span class="muted">{{ [s.date && short(s.date), tv(s.about)].filter(Boolean).join(' · ') }}</span>
              <span class="state">{{ tv(s.status) }}</span>
            </RouterLink>
          </li>
          <li v-if="c.next" class="next">
            <span class="dot open" aria-hidden="true"></span>
            <span class="step">
              <strong>{{ t('Next') }}</strong>
              <span class="muted">{{ c.next.what === 'hearing' ? t('Hearing {0}', short(c.next.date)) + (c.next.court ? ` · ${c.next.court}` : '') : t('Follow-up due {0}', short(c.next.date)) }}</span>
              <span class="state plain">{{ t('Planned') }}</span>
            </span>
          </li>
        </ol>
        <p v-else class="empty">{{ t('Nothing filed for this client yet.') }}</p>
      </section>

      <section v-if="c.cases.length">
        <h2 class="section-title">{{ t('Cases in court') }}</h2>
        <ul class="rows">
          <li v-for="k in c.cases" :key="k.name">
            <RecordRow :to="`/cases/${encodeURIComponent(k.name)}`" :title="k.court || k.about || k.name"
              :sub="k.next_hearing ? t('Next hearing {0}', short(k.next_hearing)) : k.about" />
          </li>
        </ul>
      </section>

      <section>
        <h2 class="section-title">{{ t('Add for this client') }}</h2>
        <div class="adds">
          <RouterLink :to="{ path: '/add/counselling', query: { client: c.name } }" class="add">+ {{ t('Counselling') }}</RouterLink>
          <RouterLink :to="{ path: '/add/prelitigation', query: { client: c.name } }" class="add">+ {{ t('Pre-litigation') }}</RouterLink>
          <RouterLink :to="{ path: '/add/onboarding', query: { client: c.name } }" class="add">+ {{ t('Take the case to court') }}</RouterLink>
        </div>
      </section>
    </template>
  </main>
</template>

<script setup>
import { ref, computed, onMounted, nextTick } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import BackButton from '../../components/BackButton.vue'
import RecordRow from '../../components/RecordRow.vue'
import StateBlock from '../../components/StateBlock.vue'
import { getClient, hideClientName } from '../../api'
import { seen } from '../../lib/seen'
import { KIND_LABEL, LAYER_LABEL, recordLink } from '../../lib/records'
import { t, fmt, day, tv } from '../../i18n'

const route = useRoute()
const router = useRouter()
const c = ref(null)
const error = ref('')
const heading = ref(null)

const short = (d) => fmt(day(d), { day: 'numeric', month: 'short' })
const about = computed(() => (c.value?.about || []).filter(Boolean).join(' · '))
const stepLink = (s) => (s.doctype === 'New Client Onboarding' ? `/cases/${encodeURIComponent(s.name)}` : recordLink(s.doctype, s.name))

async function load() {
  error.value = ''
  try {
    await seen(`client:${route.params.name}`, () => getClient(route.params.name), (v) => { c.value = v })
    await nextTick()
    heading.value?.focus()
  } catch (e) {
    error.value = e.message
  }
}
const hiding = ref(false)
const hideError = ref('')
async function setHidden(hide) {
  hiding.value = true
  hideError.value = ''
  try {
    c.value.client_name = (await hideClientName(c.value.name, hide)).client_name
    c.value.name_hidden = hide
  } catch (e) {
    hideError.value = e.message
  } finally {
    hiding.value = false
  }
}
const back = () => (window.history.state?.back ? router.back() : router.replace('/clients'))
onMounted(load)
</script>

<style scoped>
.client { gap: 1.75rem; padding-bottom: 2.5rem; }
.title { display: flex; flex-direction: column; gap: 0.375rem; }
.title h1:focus { outline: none; }
.sub, .muted { color: var(--muted-foreground); }
.card { margin: 0; padding: 1rem; border: 1px solid var(--border); border-radius: 5px; display: flex; flex-direction: column; gap: 0.875rem; }
.card dt { color: var(--muted-foreground); font-size: 0.875rem; }
.card dd { margin: 2px 0 0; font-weight: 600; }
.card a { color: inherit; }
section { display: flex; flex-direction: column; gap: 0.75rem; }
.hide { display: flex; align-items: center; gap: 0.75rem; min-height: 3rem; font-weight: 600; cursor: pointer; }
.hide input { width: 1.5rem; height: 1.5rem; margin: 0; flex: none; }
.journey { list-style: none; margin: 0; padding: 0; }
.journey li { position: relative; padding: 0 0 1.25rem 1.75rem; }
.journey li:not(:last-child)::before { content: ''; position: absolute; left: 6px; top: 14px; bottom: 0; width: 2px; background: var(--border); }
.dot { position: absolute; left: 0; top: 4px; width: 14px; height: 14px; border-radius: 50%; background: var(--primary); }
.dot.open { background: var(--background); border: 2px solid var(--primary); }
.step { display: flex; flex-direction: column; gap: 2px; color: inherit; text-decoration: none; line-height: 1.4; }
.step strong { font-weight: 600; }
.step .muted { font-size: 0.875rem; }
.state { color: var(--primary); font-size: 0.875rem; font-weight: 600; }
.state.plain { color: var(--muted-foreground); }
.rows { list-style: none; margin: 0; padding: 0; }
.adds { display: flex; flex-direction: column; gap: 0.625rem; }
.add { display: flex; align-items: center; min-height: 3.25rem; padding: 0 1rem; border: 1px solid var(--primary); border-radius: 5px; color: var(--primary); font-weight: 600; text-decoration: none; }
.empty { color: var(--muted-foreground); }
</style>
