<!-- A fellow is leaving: give their open work to the one who takes over. -->
<template>
  <div class="office-page">
    <div class="head">
      <div>
        <h1>{{ t('Move work') }}</h1>
        <p class="sub">{{ t('Give a leaving fellow’s open work to another fellow. Finished work stays with the fellow who did it.') }}</p>
      </div>
    </div>
    <p v-if="moved" class="callout" role="status">
      {{ t(moved.n === 1 ? '1 record moved to {1}.' : '{0} records moved to {1}.', moved.n, moved.to) }}
    </p>
    <StateBlock v-if="error" kind="error" :message="error" @retry="load" />
    <StateBlock v-else-if="!fellows" kind="loading" />
    <template v-else>
      <div class="who">
        <label for="from">{{ t('Fellow who is leaving') }}
          <select id="from" v-model="from">
            <option value="">{{ t('Choose a fellow') }}</option>
            <option v-for="f in givers" :key="f.name" :value="f.name">{{ name(f) }} ({{ f.open }})</option>
          </select>
        </label>
        <label for="to">{{ t('Fellow who takes over') }}
          <select id="to" v-model="to">
            <option value="">{{ t('Choose a fellow') }}</option>
            <option v-for="f in takers" :key="f.name" :value="f.name">{{ name(f) }}</option>
          </select>
        </label>
      </div>
      <StateBlock v-if="from && !work" kind="loading" />
      <template v-if="work">
        <section v-for="g in groups" :key="g.slug" class="block">
          <div class="block-head">
            <h2 class="section-title">{{ t(g.label) }}</h2>
            <button type="button" class="link" @click="toggle(g)">{{ all(g) ? t('Clear') : t('Select all') }}</button>
          </div>
          <ul class="items">
            <li v-for="w in g.items" :key="w.name">
              <label>
                <input v-model="picked" type="checkbox" :value="w.name" />
                <span><strong>{{ w.title }}</strong><span class="muted">{{ [w.name, w.date && fmt(day(w.date), { day: 'numeric', month: 'short', year: 'numeric' })].filter(Boolean).join(' · ') }}</span></span>
              </label>
            </li>
          </ul>
        </section>
        <p v-if="!work.length" class="empty">{{ t('This fellow has no open work.') }}</p>
        <p v-if="failure" class="error" role="alert">{{ failure }}</p>
        <button v-if="work.length" type="button" class="btn solid" :disabled="busy || !to || !picked.length" @click="move">
          {{ busy ? t('Moving…') : to ? t(picked.length === 1 ? 'Move 1 record to {1}' : 'Move {0} records to {1}', picked.length, toName) : t('Choose who takes over') }}
        </button>
      </template>
    </template>
  </div>
</template>

<script setup>
import { ref, computed, watch, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import StateBlock from '../../components/StateBlock.vue'
import { handover } from '../../api'
import { session } from '../../session'
import { t, tv, fmt, day } from '../../i18n'

const GROUPS = [
  { slug: 'session', label: 'Planned sessions' },
  { slug: 'onboarding', label: 'Cases in court' },
  { slug: 'prelitigation', label: 'Pre-litigation support' },
]
const route = useRoute()
const fellows = ref(null)
const work = ref(null)
const from = ref('')
const to = ref(route.query.to || '')
const picked = ref([])
const error = ref('')
const failure = ref('')
const busy = ref(false)
const moved = ref(null)

const name = (f) => [f.full_name || f.name, !session.user.state && f.assigned_state && tv(f.assigned_state)].filter(Boolean).join(' · ')
const giver = computed(() => fellows.value.find((f) => f.name === from.value))
const givers = computed(() => fellows.value.filter((f) => f.open && f.name !== to.value))
const takers = computed(() => fellows.value.filter((f) => f.enabled && f.name !== from.value && (!giver.value || f.assigned_state === giver.value.assigned_state)))
const toName = computed(() => fellows.value.find((f) => f.name === to.value)?.full_name || to.value)
const groups = computed(() => GROUPS.map((g) => ({ ...g, items: work.value.filter((w) => w.slug === g.slug) })).filter((g) => g.items.length))
const all = (g) => g.items.every((w) => picked.value.includes(w.name))
function toggle(g) {
  const names = g.items.map((w) => w.name)
  picked.value = all(g) ? picked.value.filter((n) => !names.includes(n)) : [...new Set([...picked.value, ...names])]
}

async function load() {
  error.value = ''
  try {
    fellows.value = await handover('fellows')
  } catch (e) {
    error.value = e.message
  }
}

watch(from, async (fellow) => {
  work.value = null
  picked.value = []
  failure.value = ''
  if (!fellow) return
  moved.value = null
  try {
    const rows = await handover('work', { fellow })
    if (fellow !== from.value) return
    work.value = rows
    picked.value = rows.map((w) => w.name)
  } catch (e) {
    error.value = e.message
  }
})

async function move() {
  busy.value = true
  failure.value = ''
  try {
    const items = work.value.filter((w) => picked.value.includes(w.name)).map(({ doctype, name: n }) => ({ doctype, name: n }))
    const res = await handover('move', { from_fellow: from.value, to_fellow: to.value, items })
    moved.value = { n: res.moved, to: toName.value }
    from.value = ''
    await load()
    window.scrollTo(0, 0)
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
.who { display: grid; grid-template-columns: repeat(auto-fit, minmax(15rem, 1fr)); gap: 1rem; max-width: 44rem; }
.who label { display: flex; flex-direction: column; gap: 0.375rem; font-weight: 600; }
.who select { min-height: 3rem; padding: 0 0.875rem; border: 1px solid var(--input); border-radius: 0.5rem; background: var(--background); font: inherit; min-width: 0; }
.items { list-style: none; margin: 0; padding: 0; border: 1px solid var(--border); border-radius: 6px; }
.items li + li { border-top: 1px solid var(--border); }
.items label { display: flex; align-items: center; gap: 0.875rem; padding: 0.75rem 1rem; cursor: pointer; }
.items input { width: 1.5rem; height: 1.5rem; margin: 0; flex: none; }
.items label > span { display: flex; flex-direction: column; min-width: 0; overflow-wrap: anywhere; line-height: 1.4; }
.muted { color: var(--muted-foreground); font-size: 0.875rem; }
.btn { align-self: flex-start; }
@media (max-width: 700px) { .btn { width: 100%; } }
</style>
