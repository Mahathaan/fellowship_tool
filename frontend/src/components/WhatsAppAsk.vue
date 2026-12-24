<!-- Asked once: may the app send this person alerts on WhatsApp? -->
<template>
  <section v-if="session.user?.ask_whatsapp" class="ask" :aria-label="t('Get alerts on WhatsApp?')">
    <strong>{{ t('Get alerts on WhatsApp?') }}</strong>
    <p>{{ t('We message you when a hearing or a record needs you. We never name a client.') }}</p>
    <div>
      <button type="button" class="primary" :disabled="busy" @click="answer(true)">{{ t('Yes, message me') }}</button>
      <button type="button" class="link" :disabled="busy" @click="answer(false)">{{ t('No thanks') }}</button>
    </div>
    <p v-if="error" class="error" role="alert">{{ error }}</p>
  </section>
</template>

<script setup>
import { ref } from 'vue'
import { chooseWhatsapp } from '../api'
import { session, asked } from '../session'
import { t } from '../i18n'

const busy = ref(false)
const error = ref('')
async function answer(yes) {
  busy.value = true
  error.value = ''
  try {
    await chooseWhatsapp(yes)
    asked()
  } catch (e) {
    error.value = e.message
  } finally {
    busy.value = false
  }
}
</script>

<style scoped>
.ask { display: flex; flex-direction: column; gap: 0.375rem; padding: 1rem 1.125rem; border: 1px solid var(--primary); border-radius: 0.5rem; background: #e7f1f2; }
.ask div { display: flex; align-items: center; gap: 1rem; margin-top: 0.375rem; }
.ask button { width: auto; min-height: 2.75rem; margin: 0; }
.ask button.primary { padding: 0 1.25rem; font-size: 1rem; }
</style>
