<!-- What a screen shows when it has nothing to show yet: still loading, nothing
     there, or it could not load. One look for all of them, from the design. -->
<template>
  <div v-if="kind === 'loading'" class="loading" aria-busy="true" role="status">
    <p class="muted">{{ message || t('Loading…') }}</p>
    <div v-for="n in rows" :key="n" class="skeleton" aria-hidden="true"><span></span><span></span></div>
  </div>
  <div v-else class="state" :role="kind === 'error' ? 'alert' : null">
    <Icon :name="kind === 'error' ? 'alert' : icon" :size="40" :class="kind" />
    <p class="title">{{ title || (kind === 'error' ? t('Couldn’t load this') : t('Nothing here yet')) }}</p>
    <p v-if="shownMessage" class="message">{{ shownMessage }}</p>
    <button v-if="kind === 'error'" type="button" class="primary" @click="$emit('retry')">{{ t('Try again') }}</button>
    <slot />
  </div>
</template>

<script setup>
import { computed } from 'vue'
import Icon from './Icon.vue'
import { t } from '../i18n'

const props = defineProps({
  kind: { type: String, default: 'empty' }, // empty | loading | error
  title: String,
  message: String,
  icon: { type: String, default: 'list' },
  rows: { type: Number, default: 4 },
})
defineEmits(['retry'])

// An error from the network says something more useful than the server's words.
const shownMessage = computed(() => {
  if (props.kind !== 'error') return props.message
  if (!props.message || /fetch|network|offline|failed to/i.test(props.message)) return t('Check your signal and try again. Nothing you saved is lost.')
  return props.message
})
</script>

<style scoped>
.state { display: flex; flex-direction: column; align-items: center; text-align: center; gap: 0.75rem; padding: 2.5rem 0 1rem; }
.state svg { color: var(--muted-foreground); }
.state svg.error { color: var(--danger); }
.title { font-family: var(--font-serif); font-size: 1.125rem; font-weight: 700; }
.message { color: var(--muted-foreground); line-height: 1.5; max-width: 22rem; }
.state .primary { margin-top: 0.75rem; min-height: 3.5rem; }
.loading { display: flex; flex-direction: column; gap: 1.5rem; }
.muted { color: var(--muted-foreground); }
.skeleton { display: flex; flex-direction: column; gap: 0.625rem; }
.skeleton span { display: block; height: 0.875rem; border-radius: 4px; background: var(--border); width: 70%; animation: pulse 1.4s ease-in-out infinite; }
.skeleton span + span { height: 0.625rem; width: 45%; background: var(--secondary); }
@keyframes pulse { 50% { opacity: 0.55; } }
@media (prefers-reduced-motion: reduce) { .skeleton span { animation: none; } }
</style>
