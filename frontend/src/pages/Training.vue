<!-- Resources: what Nyaaya has published, and what fellows have shared with their state. -->
<template>
  <main class="screen training">
    <BackButton @back="back" />
    <header>
      <h1>{{ t('Resources') }}</h1>
      <p class="intro">{{ t('Guides, toolkits and videos for your work') }}</p>
    </header>
    <div class="switch" role="tablist" :aria-label="t('Resources')">
      <button v-for="k in ['nyaaya', 'shared']" :key="k" type="button" role="tab" :aria-selected="tab === k" @click="tab = k">
        {{ t(k === 'nyaaya' ? 'From Nyaaya' : 'Shared by fellows') }}
      </button>
    </div>
    <RouterLink v-if="tab === 'shared' && data?.can_share" to="/training/share" class="btn solid share">{{ t('Upload a resource') }}</RouterLink>
    <p v-if="failure" class="error" role="alert">{{ failure }}</p>
    <StateBlock v-if="error" kind="error" :message="error" @retry="load" />
    <StateBlock v-else-if="!data" kind="loading" />
    <StateBlock v-else-if="!sections.length" kind="empty" icon="file"
      :title="t('Nothing here yet')"
      :message="t(tab === 'nyaaya' ? 'Nyaaya will add guides and videos here.' : 'Toolkits, articles and session material shared by fellows in your state appear here.')" />
    <section v-for="s in sections" :key="s.title">
      <h2 class="section-title">{{ tv(s.title) }}</h2>
      <ul class="items">
        <li v-for="m in s.items" :key="m.name">
          <Icon :name="m.kind === 'Video' ? 'video' : 'file'" class="muted" />
          <span class="text">
            <strong>{{ m.title }}</strong>
            <span class="small">{{ meta(m) }}</span>
            <span v-if="m.description" class="small">{{ m.description }}</span>
            <span v-if="m.shared_by" class="small">{{ t('Shared by {0}', m.shared_by) }}</span>
          </span>
          <a :href="m.url" target="_blank" rel="noopener" class="open">{{ m.kind === 'Video' ? t('Watch') : t('Open') }}</a>
          <button v-if="m.mine" type="button" class="link drop" @click="unshare(m)">{{ t('Remove') }}</button>
        </li>
      </ul>
    </section>
    <p v-if="stale" class="note">{{ t('No signal. Showing the list loaded last time; opening an item needs a connection.') }}</p>
  </main>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import BackButton from '../components/BackButton.vue'
import Icon from '../components/Icon.vue'
import StateBlock from '../components/StateBlock.vue'
import { trainingMaterials, unshareResource, isOffline } from '../api'
import * as store from '../lib/store'
import { size } from '../lib/image'
import { t, tv } from '../i18n'

const router = useRouter()
const data = ref(null)
const tab = ref('nyaaya')
const sections = computed(() => (data.value ? data.value[tab.value === 'nyaaya' ? 'sections' : 'shared'] : null))
const error = ref('')
const failure = ref('')
const stale = ref(false)
const meta = (m) =>
  [m.format, m.size && size(m.size), m.minutes && t(m.minutes === 1 ? '1 min' : '{0} min', m.minutes), tv(m.language)].filter(Boolean).join(' · ')

async function load() {
  error.value = ''
  try {
    data.value = await trainingMaterials()
    stale.value = false
    store.set('resources', data.value).catch(() => {})
  } catch (e) {
    const cached = isOffline(e) ? await store.get('resources').catch(() => null) : null
    if (cached) {
      data.value = cached
      stale.value = true
    } else error.value = e.message
  }
}

async function unshare(m) {
  failure.value = ''
  try {
    await unshareResource(m.name)
    await load()
  } catch (e) {
    failure.value = e.message
  }
}
const back = () => (window.history.state?.back ? router.back() : router.replace('/profile'))
onMounted(load)
</script>

<style scoped>
.switch { display: flex; gap: 0.5rem; }
.switch button { flex: 1; min-height: 2.75rem; border: 1px solid var(--border); border-radius: 0.5rem; background: var(--background); font-weight: 600; }
.switch button[aria-selected='true'] { border-color: var(--primary); background: #e7f1f2; color: var(--primary); }
.share { align-self: flex-start; }
.drop { flex: none; align-self: center; color: var(--muted-foreground); }
.training { gap: 1.5rem; padding-bottom: 2rem; }
section { display: flex; flex-direction: column; gap: 0.25rem; }
.items { list-style: none; margin: 0; padding: 0; }
.items li { display: flex; align-items: flex-start; gap: 0.875rem; padding: 0.875rem 0; }
.items li + li { border-top: 1px solid var(--border); }
.muted { color: var(--muted-foreground); flex: none; margin-top: 2px; }
.text { flex: 1; min-width: 0; display: flex; flex-direction: column; gap: 2px; line-height: 1.4; }
.text strong { font-weight: 600; }
.small { color: var(--muted-foreground); font-size: 0.875rem; }
.open { flex: none; align-self: center; color: var(--primary); font-weight: 600; text-underline-offset: 3px; padding: 0.5rem 0; }
</style>
