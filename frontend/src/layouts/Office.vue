<!-- The frame for everyone but fellows: a sidebar of their work and a wide page
     beside it. On a phone the sidebar gives way to tabs, the rest under Menu. -->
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
    <TabBar :tabs="phoneTabs(user)" class="phone" />
  </div>
</template>

<script setup>
import { computed, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import logo from '../assets/nyaaya-logo.svg'
import { session } from '../session'
import TabBar from '../components/TabBar.vue'
import { loadAlerts } from '../lib/alerts'
import { navItems, phoneTabs, ROLE } from '../lib/nav'
import { t, tv } from '../i18n'

const route = useRoute()
const user = session.user
const firstName = (user.full_name || '').split(' ')[0]
const oneJob = ['Video Editor', 'Finance Team'].includes(user.role)
const items = computed(() => navItems(user))
const isOn = (item) =>
  item.exact ? route.path === item.to : route.path.startsWith(item.to) || (item.also && route.path.startsWith(item.also))

onMounted(() => oneJob || loadAlerts().catch(() => {}))
</script>

<style scoped>
.office { display: grid; grid-template-columns: 15.5rem 1fr; min-height: 100dvh; }
.side { position: sticky; top: 0; height: 100dvh; overflow-y: auto; display: flex; flex-direction: column; gap: 2rem; padding: 2.5rem 1rem 1.75rem; background: #f6f6f6; }
.logo { width: 58px; height: auto; margin-left: 0.5rem; }
.side ul { list-style: none; margin: 0; padding: 0; display: flex; flex-direction: column; gap: 0.25rem; flex: 1 0 auto; }
.side a { display: flex; align-items: center; justify-content: space-between; min-height: 2.75rem; padding: 0 0.75rem; border-radius: 0.5rem; color: var(--foreground); font-weight: 600; text-decoration: none; }
.side a:hover { background: #ececec; }
.side a.on { background: #e7f1f2; color: var(--primary); }
.badge { min-width: 1.5rem; height: 1.5rem; padding: 0 0.4rem; border-radius: 999px; background: var(--primary); color: var(--primary-foreground); font-size: 0.8125rem; display: grid; place-items: center; }
.me { flex-direction: column; align-items: flex-start !important; gap: 2px; min-height: auto !important; padding: 0.5rem 0.75rem !important; }
.me span { font-weight: 400; font-size: 0.875rem; color: var(--muted-foreground); }
.page { min-width: 0; padding: 2.5rem 3rem 3rem; }
/* The phone screens reused here (records, calendar, a record) get room to breathe. */
.page :deep(.screen) { max-width: 60rem; margin: 0; padding: 0; min-height: 0; }
.phone { display: none; }
@media (max-width: 1023px) {
  .office { grid-template-columns: minmax(0, 1fr); }
  .side { display: none; }
  .phone { display: flex; max-width: none; z-index: 2; }
  .page { padding: 1.75rem 1.25rem calc(6.5rem + env(safe-area-inset-bottom)); }
  /* A page's own bottom buttons sit above the tabs. */
  .page :deep(footer.actions) { bottom: calc(4.5rem + env(safe-area-inset-bottom)); max-width: none; padding: 0.875rem 0; }
}
@media print { .phone { display: none; } }
</style>
