<!-- The people a fellow is helping, most recently active first. -->
<template>
  <main class="screen clients">
    <BackButton @back="back" />
    <header>
      <h1>{{ t('My clients') }}</h1>
      <p v-if="total !== null" class="intro">{{ t(total === 1 ? '1 client' : '{0} clients', total) }}</p>
    </header>

    <div class="search">
      <Icon name="search" />
      <input v-model="search" type="search" class="box" :placeholder="t('Search by name or phone number')"
        :aria-label="t('Search clients')" enterkeyhint="search" />
    </div>
    <RouterLink to="/clients/new" class="add"><Icon name="plus" />{{ t('Add new client') }}</RouterLink>

    <StateBlock v-if="error" kind="error" :message="error" @retry="load()" />
    <p v-else-if="stale" class="note">{{ t('No signal. Showing the clients loaded last time.') }}</p>

    <ul v-if="rows.length" class="rows">
      <li v-for="c in rows" :key="c.name">
        <RecordRow :to="`/clients/${encodeURIComponent(c.name)}`" :title="c.client_name" :sub="sub(c)"
          :status="{ label: LAYER_LABEL[c.layer] || c.layer, tone: 'info' }" />
      </li>
    </ul>
    <StateBlock v-if="loading" kind="loading" />
    <StateBlock v-else-if="!error && !rows.length" kind="empty"
      :title="search ? t('No client matches “{0}”', search) : t('No clients yet')"
      :message="search ? t('Check the spelling, or search by phone number.') : t('Clients you add, or flag at an awareness session, appear here.')" />
    <button v-if="rows.length < total && !loading" type="button" class="primary outline more" @click="load(true)">{{ t('Show more') }}</button>
  </main>
</template>

<script setup>
import { ref, watch, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import BackButton from '../../components/BackButton.vue'
import Icon from '../../components/Icon.vue'
import RecordRow from '../../components/RecordRow.vue'
import StateBlock from '../../components/StateBlock.vue'
import { listClients, isOffline } from '../../api'
import * as store from '../../lib/store'
import { LAYER_LABEL } from '../../lib/records'
import { t, fmt, day } from '../../i18n'

const router = useRouter()
const search = ref('')
const rows = ref([])
const total = ref(null)
const loading = ref(false)
const error = ref('')
const stale = ref(false)
const CACHE = 'clients:last'

const short = (d) => fmt(day(d), { day: 'numeric', month: 'short' })
const sub = (c) => (c.next_hearing ? t('Next hearing {0}', short(c.next_hearing)) : [c.place, c.since && t('since {0}', short(c.since))].filter(Boolean).join(' · '))

let ticket = 0
async function load(more = false) {
  const mine = ++ticket
  loading.value = true
  error.value = ''
  const args = { search: search.value.trim() || null, start: more ? rows.value.length : 0, limit: 30 }
  try {
    const res = await listClients(args)
    if (mine !== ticket) return
    rows.value = more ? [...rows.value, ...res.clients] : res.clients
    total.value = res.total
    stale.value = false
    if (!args.search && !args.start) store.set(CACHE, res).catch(() => {})
  } catch (e) {
    if (mine !== ticket) return
    const cached = !args.search && isOffline(e) ? await store.get(CACHE).catch(() => null) : null
    if (cached) {
      rows.value = cached.clients
      total.value = cached.total
      stale.value = true
    } else error.value = e.message
  } finally {
    if (mine === ticket) loading.value = false
  }
}
let timer
watch(search, () => {
  clearTimeout(timer)
  timer = setTimeout(() => load(), 350)
})
const back = () => (window.history.state?.back ? router.back() : router.replace('/'))
onMounted(() => load())
</script>

<style scoped>
.clients { gap: 1.5rem; padding-bottom: 2rem; }
.search { position: relative; display: flex; }
.search .box { padding-left: 3.25rem; font-size: 1rem; }
.search svg { position: absolute; left: 1.125rem; top: 50%; translate: 0 -50%; color: var(--muted-foreground); pointer-events: none; }
.add { display: flex; align-items: center; justify-content: center; gap: 0.375rem; min-height: 3.5rem; border: 1px solid var(--primary); border-radius: 0.625rem; color: var(--primary); font-weight: 700; text-decoration: none; }
.rows { list-style: none; margin: 0; padding: 0; }
.rows li + li { border-top: 1px solid var(--border); }
.more { min-height: 3.25rem; }
</style>
