<!-- Records waiting for this manager's check, the longest-waiting first. -->
<template>
  <main class="screen queue">
    <BackButton @back="$router.replace('/')" />
    <header>
      <h1>{{ t('Waiting for validation') }}</h1>
      <p v-if="rows" class="intro">{{ t(rows.length === 1 ? '1 record' : '{0} records', rows.length) }}</p>
    </header>

    <p v-if="done" class="callout done" role="status">
      {{ done === 'validated' ? t('“{0}” validated.', title) : t('“{0}” sent back to the fellow.', title) }}
    </p>
    <p v-if="error" class="error" role="alert">
      {{ error }} <button class="link" type="button" @click="load">{{ t('Try again') }}</button>
    </p>
    <p v-else-if="!rows" class="empty" aria-busy="true">{{ t('Loading…') }}</p>

    <ul v-if="rows?.length" class="rows">
      <li v-for="r in rows" :key="r.doctype + r.name">
        <RecordRow :to="checkLink(r)" :title="r.title || r.name" :sub="sub(r)" :status="{ label: 'Review', tone: 'info' }" />
      </li>
    </ul>
    <p v-else-if="rows" class="empty">{{ t('Nothing is waiting for you. Well done.') }}</p>
  </main>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import BackButton from '../../components/BackButton.vue'
import RecordRow from '../../components/RecordRow.vue'
import { dashboard } from '../../api'
import { DOCTYPE_SLUG, KIND_LABEL, waitingLine } from '../../lib/records'
import { t } from '../../i18n'

const route = useRoute()
const done = route.query.done
const title = route.query.title
const rows = ref(null)
const error = ref('')

const checkLink = (r) => `/validate/${DOCTYPE_SLUG[r.doctype]}/${encodeURIComponent(r.name)}`
const sub = (r) => waitingLine(r, t, KIND_LABEL)

async function load() {
  error.value = ''
  try {
    rows.value = (await dashboard()).pending_validations || []
  } catch (e) {
    error.value = e.message
  }
}
onMounted(load)
</script>

<style scoped>
.queue { gap: 1.5rem; padding-bottom: 2rem; }
.rows { list-style: none; margin: 0; padding: 0; }
.rows li + li { border-top: 1px solid var(--border); }
.done { color: var(--success); font-weight: 600; }
.empty { color: var(--muted-foreground); }
</style>
