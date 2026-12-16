<!-- What is still on this phone: waiting for signal, or refused with a reason. -->
<template>
  <div v-if="outbox.pending">
    <p v-if="outbox.failed" class="failed" role="alert">
      <strong>{{ t(outbox.failed === 1 ? '1 record could not be sent.' : '{0} records could not be sent.', outbox.failed) }}</strong>
      <span v-if="outbox.error">{{ outbox.error }}</span>
      <button class="link" type="button" :disabled="outbox.sending" @click="flush()">
        {{ outbox.sending ? t('Sending…') : t('Try again') }}
      </button>
    </p>
    <p v-if="outbox.pending > outbox.failed" class="waiting" role="status">
      {{ t(outbox.pending - outbox.failed === 1 ? '1 record is waiting to send.' : '{0} records are waiting to send.', outbox.pending - outbox.failed) }}
      <button class="link" type="button" :disabled="outbox.sending" @click="flush()">
        {{ outbox.sending ? t('Sending…') : t('Send now') }}
      </button>
    </p>
  </div>
</template>

<script setup>
import { outbox, flush } from '../lib/outbox'
import { t } from '../i18n'
</script>

<style scoped>
.failed { display: flex; flex-direction: column; align-items: flex-start; gap: 0.25rem; padding: 0.75rem 1rem; border: 1px solid var(--danger); border-radius: 5px; color: var(--danger); }
.failed span { color: var(--foreground); }
</style>
