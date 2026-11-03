<!-- Choose one of the fellow's clients, or add a new one and come back. -->
<template>
  <div v-if="chosen" class="chosen">
    <span class="text">
      <strong>{{ chosen.client_name }}</strong>
      <span>{{ describe(chosen) || (chosen.name.startsWith('local:') ? t('Waiting to send') : '') }}</span>
    </span>
    <button type="button" class="link" @click="$emit('update:modelValue', '')">{{ t('Change') }}</button>
  </div>

  <div v-else class="pick">
    <input :id="id" v-model="query" class="box" type="search" :placeholder="t('Search by name or phone')"
      :aria-invalid="invalid" autocomplete="off" />
    <ul v-if="matches.length" class="matches">
      <li v-for="c in matches" :key="c.name">
        <button type="button" @click="$emit('update:modelValue', c.name)">
          <strong>{{ c.client_name }}</strong>
          <span>{{ describe(c) }}</span>
        </button>
      </li>
    </ul>
    <p v-else-if="query" class="none">{{ t('No client by that name.') }}</p>
    <RouterLink :to="{ path: '/clients/new', query: { back: $route.fullPath } }" class="add">
      <Icon name="plus" :size="20" />
      {{ t('Add a new client') }}
    </RouterLink>
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'
import Icon from '../Icon.vue'
import { useClients, describe } from '../../lib/clients'
import { t } from '../../i18n'

const props = defineProps({ modelValue: String, id: String, invalid: Boolean })
defineEmits(['update:modelValue'])

const { saved, pending } = useClients()
const all = computed(() => [...pending.value, ...saved.value])
const query = ref('')

const chosen = computed(() =>
  props.modelValue ? all.value.find((c) => c.name === props.modelValue) || { name: props.modelValue, client_name: props.modelValue } : null,
)
const matches = computed(() => {
  const q = query.value.trim().toLowerCase()
  const digits = q.replace(/\D/g, '')
  const hit = (c) => c.client_name?.toLowerCase().includes(q) || (digits && (c.contact_number || '').replace(/\D/g, '').includes(digits))
  const list = q ? all.value.filter(hit) : all.value
  return list.slice(0, 6)
})

defineExpose({ chosen })
</script>

<style scoped>
.chosen { display: flex; align-items: center; gap: 0.75rem; padding: 0.875rem 1.125rem; border: 1px solid var(--primary); border-radius: 5px; }
.text { flex: 1; min-width: 0; display: flex; flex-direction: column; gap: 2px; line-height: 1.4; }
.text strong { font-size: 1.125rem; font-weight: 600; }
.text span, .matches span { font-size: 0.875rem; color: var(--muted-foreground); }
.chosen .link { min-height: 0; padding: 0.5rem 0; }
.pick { display: flex; flex-direction: column; gap: 0.625rem; }
.matches { list-style: none; margin: 0; padding: 0; border: 1px solid var(--border); border-radius: 5px; }
.matches li + li { border-top: 1px solid var(--border); }
.matches button {
  width: 100%;
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 2px;
  padding: 0.75rem 1rem;
  border: 0;
  background: none;
  color: var(--foreground);
  font-size: 1rem;
  text-align: left;
  line-height: 1.4;
}
.matches button:hover { background: var(--secondary); }
.matches strong { font-weight: 600; }
.none { color: var(--muted-foreground); }
.add { display: flex; align-items: center; gap: 0.5rem; min-height: 3rem; color: var(--primary); font-weight: 700; text-decoration: none; }
</style>
