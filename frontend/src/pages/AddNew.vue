<template>
  <main class="screen">
    <BackButton @back="$router.back()" />
    <header>
      <h1>{{ t('Add new') }}</h1>
      <p class="intro">{{ t('What would you like to record?') }}</p>
    </header>

    <section v-for="group in groups" :key="group.title" class="group">
      <h2 class="section-title">{{ t(group.title) }}</h2>
      <RouterLink v-for="o in group.options" :key="o.kind" :to="`/add/${o.kind}`" class="option">
        <span class="text">
          <strong>{{ t(o.label) }}</strong>
          <span>{{ t(o.hint) }}</span>
        </span>
        <Icon name="chevron" />
      </RouterLink>
    </section>
  </main>
</template>

<script setup>
import BackButton from '../components/BackButton.vue'
import Icon from '../components/Icon.vue'
import { t } from '../i18n'

const groups = [
  {
    title: 'Work with people',
    options: [
      { kind: 'awareness', label: 'Awareness session', hint: 'Plan a legal literacy session, or report one you held' },
      { kind: 'counselling', label: 'Client counselling', hint: 'One-to-one legal advice for a client' },
      { kind: 'prelitigation', label: 'Pre-litigation support', hint: 'Help before court: an FIR, a legal notice or mediation' },
      { kind: 'onboarding', label: 'New client onboarding', hint: "Take up a client's case in court" },
      { kind: 'case-update', label: 'Case update', hint: 'What happened at a hearing, and the next date' },
    ],
  },
  {
    title: 'Other work',
    options: [
      { kind: 'activity', label: 'Additional activity', hint: 'Panel discussion, stakeholder meeting or other event' },
      { kind: 'video', label: 'Upload a video or audio', hint: 'Share an explainer, a feedback video or an audio recording' },
    ],
  },
]
</script>

<style scoped>
.screen { gap: 1.75rem; }
.group { display: flex; flex-direction: column; gap: 0.75rem; }
.option {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  padding: 1rem 1.125rem;
  border: 1px solid var(--primary);
  border-radius: 5px;
  color: var(--primary);
  text-decoration: none;
}
.option:hover { background: var(--secondary); }
.text { flex: 1; display: flex; flex-direction: column; gap: 2px; }
.text strong { color: var(--foreground); font-size: 1.125rem; font-weight: 600; line-height: 1.3; }
.text span { color: var(--muted-foreground); line-height: 1.4; }
</style>
