<!-- The tabs along the bottom of a phone, in thumb reach. -->
<template>
  <nav class="tabs" :aria-label="t('Main')">
    <RouterLink v-for="tab in tabs" :key="tab.to" :to="tab.to" class="tab" :exact-active-class="tab.exact ? 'on' : ''"
      :active-class="tab.exact ? '' : 'on'">
      <span class="icon">
        <Icon :name="tab.icon" />
        <span v-if="tab.icon === 'alerts' && attention.count" class="badge">
          <span class="sr">{{ t('{0} new', attention.count) }}</span>
        </span>
      </span>
      {{ t(tab.label) }}
    </RouterLink>
  </nav>
</template>

<script setup>
import Icon from './Icon.vue'
import { attention } from '../lib/alerts'
import { t } from '../i18n'

defineProps({ tabs: Array }) // [{ to, icon, label, exact }]
</script>

<style scoped>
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
  flex: 1;
  min-width: 0;
  overflow-wrap: anywhere;
  text-align: center;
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
