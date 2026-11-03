<!-- The review page's sections: each step's answers, with a way back to edit them. -->
<template>
  <section v-for="s in sections" :key="s.step" class="block">
    <div class="head">
      <h2 class="section-title">{{ s.title }}</h2>
      <button type="button" class="link" @click="$emit('edit', s.step)">{{ t('Edit') }}<span class="sr"> {{ s.title }}</span></button>
    </div>
    <dl>
      <div v-for="r in s.rows" :key="r.label">
        <dt>{{ r.label }}</dt>
        <dd>{{ r.value || t('None') }}</dd>
      </div>
    </dl>
  </section>
</template>

<script setup>
import { t } from '../../i18n'

defineProps({ sections: Array })
defineEmits(['edit'])
</script>

<style scoped>
.block { display: flex; flex-direction: column; gap: 0.75rem; }
.head { display: flex; align-items: center; justify-content: space-between; }
.head .link { padding: 0.5rem 0; min-height: 0; }
dl { margin: 0; padding: 1rem; border: 1px solid var(--border); border-radius: 5px; display: flex; flex-direction: column; gap: 0.75rem; line-height: 1.4; }
dt { font-size: 0.875rem; color: var(--muted-foreground); }
dd { margin: 2px 0 0; font-weight: 600; white-space: pre-line; overflow-wrap: anywhere; }
.sr { position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%); white-space: nowrap; }
</style>
