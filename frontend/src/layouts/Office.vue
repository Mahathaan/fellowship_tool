<!-- The desktop frame for managers and the central team: a sidebar of their work
     and a wide page beside it. On a narrow window the sidebar becomes a top bar. -->
<template>
  <div class="office">
    <nav class="side" :aria-label="t('Main')">
      <img class="logo" :src="logo" alt="Nyaaya" width="58" height="48" />
      <ul>
        <li v-for="item in items" :key="item.to">
          <RouterLink :to="item.to" :class="{ on: isOn(item) }" :aria-current="isOn(item) ? 'page' : null">
            <span>{{ t(item.label) }}</span>
            <b v-if="item.badge" class="badge">{{ item.badge }}</b>
          </RouterLink>
        </li>
      </ul>
      <RouterLink to="/office/account" class="me">
        <strong>{{ firstName }}</strong>
        <span>{{ [t(ROLE[user.role] || user.role), tv(user.state)].filter(Boolean).join(' · ') }}</span>
      </RouterLink>
    </nav>
    <main class="page">
      <RouterView />
    </main>
  </div>
</template>

<script setup>
import { computed, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import logo from '../assets/nyaaya-logo.svg'
import { session } from '../session'
import { attention, loadAlerts } from '../lib/alerts'
import { t, tv } from '../i18n'

const route = useRoute()
const user = session.user
const firstName = (user.full_name || '').split(' ')[0]
const ROLE = { 'State Manager': 'State manager', Coordinator: 'Coordinator', 'Central Team': 'Central team', 'Central Team IT': 'Central team IT', 'Project Manager': 'Programme manager', 'Video Editor': 'Video editor' }
const editorOnly = user.role === 'Video Editor'
const national = ['Central Team', 'Central Team IT', 'Project Manager'].includes(user.role)

const items = computed(() => editorOnly ? [{ to: '/office/editor', label: 'Videos to edit' }] : [
  { to: '/office', label: 'Home', exact: true },
  ...(national && user.role !== 'Central Team IT' ? [] : [{ to: '/office/validation', label: 'Validation', badge: attention.validations || null, also: '/office/validate' }]),
  { to: '/office/records', label: 'Records' },
  { to: '/office/fellows', label: 'Fellows', badge: attention.applications || null },
  ...(user.role === 'State Manager' || user.role === 'Central Team IT' || user.role === 'Project Manager' ? [{ to: '/office/partners', label: 'Partner organisations', badge: attention.partners || null }] : []),
  { to: '/office/calendar', label: 'Calendar' },
  { to: '/office/issues', label: 'Systemic issues' },
  { to: '/office/reports', label: 'Reports' },
  { to: '/office/ask', label: 'Ask Nyaaya' },
  { to: '/office/videos', label: 'Videos' },
  ...(['State Manager', 'Central Team IT', 'Project Manager'].includes(user.role) ? [{ to: '/office/lists', label: 'Lists' }] : []),
])
const isOn = (item) =>
  item.exact ? route.path === item.to : route.path.startsWith(item.to) || (item.also && route.path.startsWith(item.also))

onMounted(() => editorOnly || loadAlerts().catch(() => {}))
</script>

<style scoped>
.office { display: grid; grid-template-columns: 15.5rem 1fr; min-height: 100dvh; }
.side { position: sticky; top: 0; height: 100dvh; display: flex; flex-direction: column; gap: 2rem; padding: 2.5rem 1rem 1.75rem; background: #f6f6f6; }
.logo { width: 58px; height: auto; margin-left: 0.5rem; }
.side ul { list-style: none; margin: 0; padding: 0; display: flex; flex-direction: column; gap: 0.25rem; flex: 1; }
.side a { display: flex; align-items: center; justify-content: space-between; min-height: 2.75rem; padding: 0 0.75rem; border-radius: 0.5rem; color: var(--foreground); font-weight: 600; text-decoration: none; }
.side a:hover { background: #ececec; }
.side a.on { background: #e7f1f2; color: var(--primary); }
.badge { min-width: 1.5rem; height: 1.5rem; padding: 0 0.4rem; border-radius: 999px; background: var(--primary); color: var(--primary-foreground); font-size: 0.8125rem; display: grid; place-items: center; }
.me { flex-direction: column; align-items: flex-start !important; gap: 2px; min-height: auto !important; padding: 0.5rem 0.75rem !important; }
.me span { font-weight: 400; font-size: 0.875rem; color: var(--muted-foreground); }
.page { min-width: 0; padding: 2.5rem 3rem 3rem; }
/* The phone screens reused here (records, calendar, a record) get room to breathe. */
.page :deep(.screen) { max-width: 60rem; margin: 0; padding: 0; min-height: 0; }
.page :deep(.tabs) { display: none; }
@media (max-width: 1023px) {
  .office { grid-template-columns: 1fr; }
  .side { position: static; height: auto; flex-direction: row; align-items: center; gap: 1rem; padding: 0.75rem 1rem; overflow-x: auto; }
  .side ul { flex-direction: row; flex: none; }
  .side a { white-space: nowrap; }
  .me { display: none !important; }
  .page { padding: 1.5rem 1rem 2rem; }
}
</style>
