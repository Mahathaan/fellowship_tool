<!-- One line in a list of records: what it is, when, and where it stands. -->
<template>
  <RouterLink v-if="to" :to="to" class="record">
    <span class="text">
      <strong>{{ title }}</strong>
      <span class="sub">{{ sub }}</span>
      <span v-if="note" class="note-line">{{ note }}</span>
    </span>
    <span v-if="status" class="status" :class="status.tone">{{ t(status.label) }}</span>
  </RouterLink>
  <div v-else class="record">
    <span class="text">
      <strong>{{ title }}</strong>
      <span class="sub">{{ sub }}</span>
      <span v-if="note" class="note-line">{{ note }}</span>
    </span>
    <span v-if="status" class="status" :class="status.tone">{{ t(status.label) }}</span>
  </div>
</template>

<script setup>
import { t } from '../i18n'

defineProps({ to: [String, Object], title: String, sub: String, note: String, status: Object })
</script>

<style scoped>
.record { display: flex; align-items: center; gap: 0.75rem; padding: 0.875rem 0; color: inherit; text-decoration: none; }
.text { flex: 1; min-width: 0; display: flex; flex-direction: column; gap: 2px; line-height: 1.4; }
strong { font-weight: 600; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.sub { color: var(--muted-foreground); font-size: 0.875rem; }
.note-line { color: var(--danger); font-size: 0.875rem; }
.status {
  flex-shrink: 0;
  padding: 2px 0.5rem;
  border: 1px solid currentColor;
  border-radius: 4px;
  font-size: 0.875rem;
  font-weight: 600;
  line-height: 1.4;
}
.status.neutral { color: var(--muted-foreground); }
.status.good { color: var(--success); }
.status.bad { color: var(--danger); }
.status.draft { color: var(--warning); }
.status.info { color: var(--primary); }
</style>
