<!-- Shown when the phone has no signal: work is safe, and will send itself later. -->
<template>
  <div v-if="!online.value" class="offline" role="status">
    <Icon name="offline" :size="22" />
    <span>
      <strong>{{ t('You’re offline') }}</strong>
      <span>{{ waiting ? t(waiting === 1 ? '1 record is saved on this phone. It will send when you’re back online.' : '{0} records are saved on this phone. They’ll send when you’re back online.', waiting) : t('You can keep working. What you save will send when you’re back online.') }}</span>
    </span>
  </div>
</template>

<script setup>
import Icon from './Icon.vue'
import { online } from '../lib/online'
import { t } from '../i18n'

defineProps({ waiting: { type: Number, default: 0 } })
</script>

<style scoped>
.offline { display: flex; gap: 0.875rem; padding: 1rem; border-radius: 5px; background: var(--secondary); line-height: 1.45; }
.offline svg { flex: none; color: var(--muted-foreground); margin-top: 2px; }
.offline > span { display: flex; flex-direction: column; gap: 2px; }
.offline span span { color: var(--muted-foreground); }
</style>
