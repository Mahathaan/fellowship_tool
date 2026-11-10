<!-- Asked when a fellow backs out of a form they have started. -->
<template>
  <div class="scrim" @click.self="$emit('stay')">
    <div ref="sheet" class="sheet" role="dialog" aria-modal="true" aria-labelledby="leave-title" tabindex="-1" @keydown.esc="$emit('stay')">
      <h2 id="leave-title">{{ t('Leave without saving?') }}</h2>
      <p>{{ t(filled === 1 ? 'You’ve filled 1 field. Save a draft to finish later, or discard it.' : 'You’ve filled {0} fields. Save a draft to finish later, or discard it.', filled) }}</p>
      <button type="button" class="primary" @click="$emit('save')">{{ t('Save draft and leave') }}</button>
      <button type="button" class="primary outline" @click="$emit('stay')">{{ t('Keep editing') }}</button>
      <button type="button" class="discard" @click="$emit('discard')">{{ t('Discard') }}</button>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { t } from '../i18n'

defineProps({ filled: Number })
defineEmits(['save', 'stay', 'discard'])
const sheet = ref(null)
onMounted(() => sheet.value?.focus())
</script>

<style scoped>
.scrim { position: fixed; inset: 0; z-index: 20; background: rgb(0 0 0 / 0.45); display: flex; align-items: flex-end; justify-content: center; }
.sheet { width: 100%; max-width: 28rem; padding: 1.75rem 1.5rem calc(1.5rem + env(safe-area-inset-bottom)); border-radius: 1.25rem 1.25rem 0 0; background: var(--background); display: flex; flex-direction: column; gap: 0.875rem; }
.sheet:focus { outline: none; }
h2 { font-family: var(--font-serif); font-size: 1.25rem; }
p { color: var(--muted-foreground); line-height: 1.5; margin-bottom: 0.25rem; }
.sheet .primary { min-height: 3.5rem; }
.discard { width: auto; align-self: center; min-height: 3rem; border: 0; background: none; color: var(--danger); font-weight: 700; }
</style>
