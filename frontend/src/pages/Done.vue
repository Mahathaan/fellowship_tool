<template>
  <main class="screen done">
    <div class="status">
      <svg width="96" height="96" viewBox="0 0 96 96" fill="none" aria-hidden="true">
        <path d="M48 92C72.3 92 92 72.3 92 48C92 23.7 72.3 4 48 4C23.7 4 4 23.7 4 48C4 72.3 23.7 92 48 92Z" stroke="currentColor" stroke-width="4" />
        <path d="M30 50L42 62L66 36" stroke="currentColor" stroke-width="5.6" stroke-linecap="round" stroke-linejoin="round" />
      </svg>
      <h1 ref="heading" tabindex="-1">{{ title }}</h1>
      <p class="intro">
        {{ planned
          ? t('It is on your calendar. Fill in the outcome after the session.')
          : money
            ? t('It has to be approved before it is paid. You can follow it under Finance.')
          : kind === 'case-update'
            ? t('The case and its calendar entry now follow the next date you gave.')
          : kind === 'video'
            ? t("Nyaaya's team will review it and send it to the editor.")
          : kind === 'prelitigation'
            ? t("Your state manager will approve it. You'll see the decision on your home screen, then add what you did.")
            : t("Your state manager will check it. You'll get an alert if anything needs fixing.") }}
      </p>
      <p v-if="queued" class="small">{{ t("No signal right now. It's saved on this phone and will send when you're back online.") }}</p>
    </div>
    <div class="bottom">
      <RouterLink v-if="(kind === 'awareness' || kind === 'awareness-report') && !planned" to="/clients/new" class="button primary">
        {{ t('Add a participant as a client') }}
      </RouterLink>
      <RouterLink v-if="money" to="/finance" class="button primary">{{ t('Go to Finance') }}</RouterLink>
      <RouterLink to="/" class="button primary outline">{{ t('Go to home') }}</RouterLink>
    </div>
  </main>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { t } from '../i18n'

const TITLES = {
  awareness: 'Session submitted',
  'awareness-report': 'Session submitted',
  counselling: 'Counselling submitted',
  prelitigation: 'Request sent for approval',
  'prelitigation-action': 'Action taken saved',
  onboarding: 'Client onboarded',
  'case-update': 'Case updated',
  activity: 'Activity logged',
  video: 'Video submitted',
  invoice: 'Invoice submitted',
  reimbursement: 'Claim submitted',
}

const route = useRoute()
const kind = route.params.kind
const money = kind === 'invoice' || kind === 'reimbursement'
const queued = !!route.query.queued
const planned = !!route.query.planned
const title = planned ? t('Session planned') : t(TITLES[kind] || 'Submitted')
const heading = ref(null)
onMounted(() => heading.value?.focus())
</script>

<style scoped>
.status { flex: 1; display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 1rem; text-align: center; }
svg { color: var(--success); }
h1:focus { outline: none; }
.small { font-size: 0.875rem; color: var(--muted-foreground); }
.button { display: flex; align-items: center; justify-content: center; min-height: 4rem; border-radius: 0.625rem; font-size: 1.25rem; font-weight: 700; text-decoration: none; }
.button.primary:not(.outline) { color: var(--primary-foreground); background: var(--primary); }
.button.outline { color: var(--primary); background: none; border: 1.2px solid var(--primary); }
</style>
