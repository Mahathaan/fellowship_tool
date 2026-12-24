<!-- One thing on a day: its kind and time, what it is, where, and for managers whose. -->
<template>
  <component :is="to ? RouterLink : 'div'" :to="to" class="event">
    <span class="date" aria-hidden="true">
      <small>{{ fmt(date, { weekday: 'short' }) }}</small><b>{{ date.getDate() }}</b>
    </span>
    <span class="text">
      <span class="top">
        <span class="kind" :class="tone(e.kind)">{{ t(KIND[e.kind] || e.kind) }}{{ e.time ? ` · ${e.time}` : '' }}</span>
        <span v-if="who && !user.state && e.state" class="state">{{ tv(e.state) }}</span>
      </span>
      <strong>{{ e.title }}</strong>
      <span v-if="e.detail" class="muted">{{ e.detail }}</span>
      <span v-if="who && user.role !== 'Samvidhaan Fellow' && e.fellow_name" class="muted">{{ e.fellow_name }}</span>
    </span>
  </component>
</template>

<script setup>
import { computed } from 'vue'
import { RouterLink } from 'vue-router'
import { recordLink } from '../lib/records'
import { tone } from '../lib/calendar'
import { session } from '../session'
import { t, tv, fmt, day } from '../i18n'

const KIND = {
  session: 'Awareness session',
  hearing: 'Hearing',
  follow_up: 'Follow-up due',
  counselling: 'Client counselling',
  prelitigation: 'Pre-litigation',
  onboarding: 'New client onboarding',
  video: 'Video due',
  question: 'Question due',
}
const props = defineProps({ e: Object, who: Boolean })
const user = session.user
const to = computed(() => recordLink(props.e.doctype, props.e.name))
const date = computed(() => day(props.e.date))
</script>

<style scoped>
.event { display: flex; gap: 1rem; padding: 0.875rem 0; color: inherit; text-decoration: none; }
.date { flex-shrink: 0; width: 3.5rem; display: flex; flex-direction: column; align-items: center; padding: 0.375rem 0; border-radius: 0.5rem; background: var(--secondary); align-self: flex-start; }
.date small { color: var(--muted-foreground); font-size: 0.875rem; font-weight: 600; line-height: 1.3; }
.date b { font-size: 1.25rem; line-height: 1.2; }
.text { flex: 1; min-width: 0; display: flex; flex-direction: column; gap: 2px; line-height: 1.4; }
.text strong { font-weight: 600; overflow-wrap: anywhere; }
.top { display: flex; flex-wrap: wrap; align-items: center; gap: 0.25rem 0.5rem; }
.kind { font-family: var(--font-label); font-weight: 500; font-size: 0.875rem; color: var(--primary); }
.kind.amber { color: var(--warning); }
.kind.slate { color: #5b6770; }
.state { padding: 0 0.5rem; border: 1px solid var(--border); border-radius: 4px; color: var(--muted-foreground); font-size: 0.8125rem; font-weight: 600; }
.muted { color: var(--muted-foreground); }
</style>
