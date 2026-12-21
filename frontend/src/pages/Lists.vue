<!-- The choice lists fellows pick from, kept by their State Manager. Wide: the
     lists beside the open one. Phone: the lists, then one list on its own. -->
<template>
  <main class="screen lists" :class="{ open: !!key }">
    <BackButton v-if="!inOffice || (route.query.list && !wide())" class="back-row" @back="back" />
    <header>
      <h1>{{ state ? t('Lists for {0}', tv(state)) : t('Lists') }}</h1>
      <p class="intro">{{ t('The choices fellows pick from in their forms. Changes reach their phones the next time they open the app.') }}</p>
      <label v-if="picksState" class="pick">
        {{ t('State') }}
        <select :value="state" @change="state = $event.target.value">
          <option value="" disabled>{{ t('Choose a state') }}</option>
          <option v-for="s in states" :key="s" :value="s">{{ tv(s) }}</option>
        </select>
      </label>
    </header>

    <StateBlock v-if="error" kind="error" :message="error" @retry="load" />
    <StateBlock v-else-if="picksState && !state" kind="empty" icon="file" :title="t('Choose a state')" />
    <StateBlock v-else-if="!data" kind="loading" />

    <div v-else class="body">
      <nav class="index" :aria-label="t('Lists')">
        <RouterLink v-for="l in data.lists" :key="l.key" :to="{ query: { ...$route.query, list: l.key } }" :class="{ on: l.key === key }" :aria-current="l.key === key ? 'page' : null">
          <span>{{ l.title }}</span>
          <small>{{ shownCount(l) }}</small>
        </RouterLink>
      </nav>

      <section v-if="list" class="detail">
        <h2 class="section-title">{{ list.title }}</h2>
        <p class="help">{{ t(HELP[list.key]) }}</p>

        <form class="add" @submit.prevent="add">
          <input v-model="draft" :placeholder="t('Add to this list')" :aria-label="t('Add to this list')" maxlength="140" />
          <button type="submit" class="primary" :disabled="busy || !draft.trim()">{{ t('Add') }}</button>
        </form>
        <p class="note">{{ t('Write it the way fellows say it. They see it exactly as you type it.') }}</p>
        <p v-if="failure" class="error" role="alert">{{ failure }}</p>

        <ul v-if="list.items.length" class="items">
          <li v-for="i in list.items" :key="i.name" :class="{ hidden: !i.shown }">
            <div class="name">
              <form v-if="editing === i.name" class="rename" @submit.prevent="rename(i)">
                <input v-model="renameTo" :aria-label="t('New name')" maxlength="140" />
                <button type="submit" class="link" :disabled="busy">{{ t('Save') }}</button>
                <button type="button" class="link quiet" @click="editing = ''">{{ t('Cancel') }}</button>
              </form>
              <template v-else>
                <span>{{ tv(i.label) }}</span>
                <span class="meta">
                  <span v-if="list.key !== 'districts'" class="tag" :class="i.own ? 'info' : 'plain'">{{ i.own ? t('{0} only', tv(state)) : t('Shared') }}</span>
                  <span>{{ i.used ? t(i.used === 1 ? 'In 1 record' : 'In {0} records', i.used) : t('Not used yet') }}</span>
                  <span v-if="!i.shown">{{ t('Hidden in {0}', tv(state)) }}</span>
                </span>
              </template>
            </div>
            <div v-if="editing !== i.name" class="act">
              <button v-if="list.key !== 'districts'" type="button" role="switch" class="switch" :aria-checked="i.shown" :aria-label="t('Show to fellows')" :disabled="busy" @click="toggle(i)"><span></span></button>
              <button type="button" class="link" :disabled="busy" @click="startRename(i)">{{ t('Rename') }}</button>
              <button v-if="i.own && !i.used" type="button" class="link danger" :disabled="busy" @click="remove(i)">{{ t('Remove') }}</button>
            </div>
          </li>
        </ul>
        <p v-else class="empty">{{ t('Nothing in this list yet.') }}</p>

        <div class="rules">
          <p v-if="list.key !== 'districts'">{{ t('Items marked Shared came with the app. Renaming one makes a copy for {0} and hides the original here, so other states are not affected.', tv(state)) }}</p>
          <p>{{ t('Anything already used in records can’t be removed, only turned off. Old records keep it; new forms stop offering it.') }}</p>
        </div>
      </section>
    </div>
  </main>
</template>

<script setup>
import { ref, computed, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import BackButton from '../components/BackButton.vue'
import StateBlock from '../components/StateBlock.vue'
import { call, getList } from '../api'
import { session } from '../session'
import { t, tv } from '../i18n'

const LISTS = 'fellowship_tool.nyaaya_fellowship.lists'
const HELP = {
  session_types: 'Fellows choose one when they add a session or activity.',
  participant_profiles: 'Fellows choose who attended when they add a session.',
  districts: 'Sessions, clients and cases are placed in these districts.',
  case_types: 'Fellows choose one when they take on a case.',
  video_topics: 'Fellows choose a topic when they plan a video.',
}

const route = useRoute()
const router = useRouter()
const inOffice = route.path.startsWith('/office')
const picksState = session.user.role !== 'State Manager'
const state = ref(picksState ? route.query.state || '' : session.user.state || '')
const states = ref([])
const data = ref(null)
const error = ref('')
const failure = ref('')
const busy = ref(false)
const draft = ref('')
const editing = ref('')
const renameTo = ref('')

const wide = () => window.matchMedia('(min-width: 1024px)').matches
const key = computed(() => route.query.list || (data.value && wide() ? data.value.lists[0].key : ''))
const list = computed(() => data.value?.lists.find((l) => l.key === key.value))
const shownCount = (l) => l.items.filter((i) => i.shown).length

function back() {
  if (key.value && !wide()) return router.replace({ query: { ...route.query, list: undefined } })
  router.push(inOffice ? '/office' : '/profile')
}

async function run(method, args) {
  busy.value = true
  failure.value = ''
  try {
    data.value = await call(`${LISTS}.${method}`, { ...args, state: state.value })
    return true
  } catch (e) {
    failure.value = e.message
    return false
  } finally {
    busy.value = false
  }
}

async function add() {
  if (await run('add_item', { list_key: key.value, label: draft.value })) draft.value = ''
}
function startRename(i) {
  editing.value = i.name
  renameTo.value = i.label
}
async function rename(i) {
  if (await run('rename_item', { list_key: key.value, name: i.name, label: renameTo.value })) editing.value = ''
}
const toggle = (i) => run('set_shown', { list_key: key.value, name: i.name, shown: i.shown ? 0 : 1 })
const remove = (i) => run('delete_item', { list_key: key.value, name: i.name })

async function load() {
  error.value = ''
  if (!state.value) return
  try {
    data.value = await call(`${LISTS}.lists`, { state: state.value })
  } catch (e) {
    error.value = e.message
  }
}

watch(state, (s) => {
  data.value = null
  if (picksState) router.replace({ query: { ...route.query, state: s || undefined } })
  load()
})
watch(key, () => {
  editing.value = ''
  failure.value = ''
})
if (picksState) getList('State', ['name'], {}).then((rows) => (states.value = rows.map((r) => r.name))).catch(() => {})
load()
</script>

<style scoped>
.screen.lists { max-width: 72rem; }
header { display: flex; flex-direction: column; gap: 0.25rem; margin-bottom: 1.5rem; }
.intro { color: var(--muted-foreground); }
.pick { display: flex; align-items: center; gap: 0.75rem; margin-top: 0.75rem; font-weight: 600; }
.pick select { width: auto; min-height: 2.75rem; padding: 0 0.75rem; border: 1px solid var(--input); border-radius: 0.5rem; font: inherit; }
.body { display: grid; grid-template-columns: 18rem 1fr; gap: 2rem; align-items: start; }
.index { display: flex; flex-direction: column; gap: 2px; }
.index a { display: flex; align-items: center; justify-content: space-between; min-height: 2.75rem; padding: 0 0.75rem; border-radius: 0.5rem; color: var(--foreground); text-decoration: none; }
.index a:hover { background: #f4f4f4; }
.index a.on { background: #e7f1f2; color: var(--primary); font-weight: 600; }
.index small { color: var(--muted-foreground); }
.detail { display: flex; flex-direction: column; gap: 0.75rem; padding: 1.75rem; border: 1px solid var(--border); border-radius: 0.5rem; min-width: 0; }
.help, .note { color: var(--muted-foreground); }
.note { font-size: 0.875rem; margin-top: -0.25rem; }
.add { display: flex; gap: 0.75rem; margin-top: 0.5rem; }
.add input { flex: 1; min-height: 3rem; padding: 0 0.875rem; border: 1px solid var(--input); border-radius: 0.5rem; font: inherit; }
.add button { width: auto; padding: 0 1.5rem; }
.items { list-style: none; margin: 0.5rem 0 0; padding: 0; border: 1px solid var(--border); border-radius: 0.5rem; overflow: hidden; }
.items li { display: flex; align-items: center; gap: 1rem; padding: 0.875rem 1rem; }
.items li + li { border-top: 1px solid var(--border); }
.items li.hidden .name > span:first-child { color: var(--muted-foreground); }
.name { flex: 1; min-width: 0; display: flex; flex-direction: column; gap: 0.375rem; overflow-wrap: anywhere; }
.meta { display: flex; flex-wrap: wrap; align-items: center; gap: 0.5rem; color: var(--muted-foreground); font-size: 0.8125rem; }
.tag { padding: 1px 0.5rem; border: 1px solid currentColor; border-radius: 4px; font-weight: 600; }
.tag.info { color: var(--primary); background: #e7f1f2; }
.tag.plain { color: var(--muted-foreground); background: #f6f6f6; border-color: var(--border); }
.act { display: flex; align-items: center; gap: 1rem; flex: none; }
.rename { display: flex; gap: 0.75rem; align-items: center; }
.rename input { flex: 1; min-height: 2.75rem; padding: 0 0.75rem; border: 1px solid var(--primary); border-radius: 0.375rem; font: inherit; }
.link { width: auto; min-height: 2.75rem; padding: 0; border: 0; background: none; color: var(--primary); font-weight: 600; }
.link.quiet { color: var(--muted-foreground); }
.link.danger { color: var(--danger); }
.switch { position: relative; width: 2.75rem; height: 1.625rem; min-height: 0; padding: 0; border: 0; border-radius: 999px; background: var(--input); flex: none; }
.switch span { position: absolute; top: 3px; left: 3px; width: 1.25rem; height: 1.25rem; border-radius: 50%; background: #fff; transition: transform 0.15s; }
.switch[aria-checked='true'] { background: var(--primary); }
.switch[aria-checked='true'] span { transform: translateX(1.125rem); }
.rules { display: flex; flex-direction: column; gap: 0.375rem; margin-top: 0.5rem; padding: 0.875rem 1rem; border-radius: 0.5rem; background: #f6f6f6; font-size: 0.875rem; }
.error { color: var(--danger); }
.empty { color: var(--muted-foreground); }
@media (max-width: 1023px) {
  .body { grid-template-columns: 1fr; }
  .lists.open .index, .lists.open header { display: none; }
  .lists:not(.open) .detail { display: none; }
  .index { border: 1px solid var(--border); border-radius: 0.5rem; overflow: hidden; gap: 0; }
  .index a { min-height: 3.25rem; padding: 0 1rem; border-radius: 0; }
  .index a + a { border-top: 1px solid var(--border); }
  .index a.on { background: none; color: var(--foreground); font-weight: 400; }
  .detail { padding: 0; border: 0; }
  .items li { flex-wrap: wrap; }
  .act { width: 100%; gap: 1.5rem; }
  .act .switch + .link { margin-left: auto; }
}
@media (prefers-reduced-motion: reduce) { .switch span { transition: none; } }
</style>
