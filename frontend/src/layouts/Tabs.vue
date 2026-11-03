<!-- Signed-in frame: the page above, five tabs below. -->
<template>
  <div class="tabs-layout">
    <RouterView />
    <nav class="tabs" :aria-label="t('Main')">
      <RouterLink v-for="tab in tabs" :key="tab.to" :to="tab.to" class="tab" :exact-active-class="tab.to === '/' ? 'on' : ''"
        :active-class="tab.to === '/' ? '' : 'on'">
        <span class="icon">
          <Icon :name="tab.icon" />
          <span v-if="tab.icon === 'alerts' && alertCount" class="badge">
            <span class="sr">{{ t('{0} new', alertCount) }}</span>
          </span>
        </span>
        {{ t(tab.label) }}
      </RouterLink>
    </nav>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import Icon from '../components/Icon.vue'
import { alerts } from '../api'
import { t } from '../i18n'

const tabs = [
  { to: '/', icon: 'home', label: 'Home' },
  { to: '/records', icon: 'records', label: 'Records' },
  { to: '/calendar', icon: 'calendar', label: 'Calendar' },
  { to: '/alerts', icon: 'alerts', label: 'Alerts' },
  { to: '/profile', icon: 'profile', label: 'Profile' },
]

const alertCount = ref(0)
onMounted(() => alerts().then((a) => (alertCount.value = a.count)).catch(() => {}))
</script>

<style scoped>
.tabs-layout { min-height: 100dvh; padding-bottom: calc(4.5rem + env(safe-area-inset-bottom)); }

.tabs {
  position: fixed;
  inset: auto 0 0;
  display: flex;
  justify-content: space-between;
  max-width: 28rem;
  margin: 0 auto;
  padding: 0.625rem 1rem calc(0.875rem + env(safe-area-inset-bottom));
  background: var(--background);
  border-top: 1px solid var(--border);
}
.tab {
  width: 4rem;
  min-height: 3rem;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 0.25rem;
  color: var(--muted-foreground);
  font-size: 0.875rem;
  font-weight: 600;
  line-height: 1.3;
  text-decoration: none;
}
.tab.on { color: var(--primary); font-weight: 700; }
.icon { position: relative; display: flex; }
.badge {
  position: absolute;
  top: 0;
  right: -2px;
  width: 9px;
  height: 9px;
  border-radius: 50%;
  background: var(--danger);
  outline: 2px solid var(--background);
}
.sr { position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%); white-space: nowrap; }
</style>
