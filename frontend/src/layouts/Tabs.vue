<!-- Signed-in frame for fellows: the page above, five tabs below. -->
<template>
  <div class="tabs-layout">
    <RouterView />
    <TabBar :tabs="tabs" />
  </div>
</template>

<script setup>
import { onMounted } from 'vue'
import TabBar from '../components/TabBar.vue'
import { loadAlerts } from '../lib/alerts'

const tabs = [
  { to: '/', icon: 'home', label: 'Home', exact: true },
  { to: '/records', icon: 'records', label: 'Records' },
  { to: '/calendar', icon: 'calendar', label: 'Calendar' },
  { to: '/alerts', icon: 'alerts', label: 'Alerts' },
  { to: '/profile', icon: 'profile', label: 'Profile' },
]

onMounted(() => loadAlerts().catch(() => {}))
</script>

<style scoped>
.tabs-layout { min-height: 100dvh; padding-bottom: calc(4.5rem + env(safe-area-inset-bottom)); }
</style>
