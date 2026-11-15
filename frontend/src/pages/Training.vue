<!-- Guides, templates and videos Nyaaya has published for fellows. -->
<template>
  <main class="screen training">
    <BackButton @back="back" />
    <header>
      <h1>{{ t('Training material') }}</h1>
      <p class="intro">{{ t('Guides, documents and videos from Nyaaya') }}</p>
    </header>
    <StateBlock v-if="error" kind="error" :message="error" @retry="load" />
    <StateBlock v-else-if="!sections" kind="loading" />
    <StateBlock v-else-if="!sections.length" kind="empty" icon="file" :title="t('Nothing here yet')"
      :message="t('Nyaaya will add guides and videos here.')" />
    <section v-for="s in sections" :key="s.title">
      <h2 class="section-title">{{ tv(s.title) }}</h2>
      <ul class="items">
        <li v-for="m in s.items" :key="m.name">
          <Icon :name="m.kind === 'Video' ? 'video' : 'file'" class="muted" />
          <span class="text">
            <strong>{{ m.title }}</strong>
            <span class="small">{{ meta(m) }}</span>
            <span v-if="m.description" class="small">{{ m.description }}</span>
          </span>
          <a :href="m.url" target="_blank" rel="noopener" class="open">{{ m.kind === 'Video' ? t('Watch') : t('Open') }}</a>
        </li>
      </ul>
    </section>
    <p v-if="stale" class="note">{{ t('No signal. Showing the list loaded last time; opening an item needs a connection.') }}</p>
  </main>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import BackButton from '../components/BackButton.vue'
import Icon from '../components/Icon.vue'
import StateBlock from '../components/StateBlock.vue'
import { trainingMaterials, isOffline } from '../api'
import * as store from '../lib/store'
import { size } from '../lib/image'
import { t, tv } from '../i18n'

const router = useRouter()
const sections = ref(null)
const error = ref('')
const stale = ref(false)
const meta = (m) =>
  [m.format, m.size && size(m.size), m.minutes && t(m.minutes === 1 ? '1 min' : '{0} min', m.minutes), tv(m.language)].filter(Boolean).join(' · ')

async function load() {
  error.value = ''
  try {
    sections.value = (await trainingMaterials()).sections
    stale.value = false
    store.set('training', sections.value).catch(() => {})
  } catch (e) {
    const cached = isOffline(e) ? await store.get('training').catch(() => null) : null
    if (cached) {
      sections.value = cached
      stale.value = true
    } else error.value = e.message
  }
}
const back = () => (window.history.state?.back ? router.back() : router.replace('/profile'))
onMounted(load)
</script>

<style scoped>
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
