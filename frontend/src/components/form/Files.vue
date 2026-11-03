<!-- Pick files, keep them on the phone until the record is sent. -->
<template>
  <div class="files">
    <label class="add">
      <input type="file" :accept="accept" :capture="capture" multiple @change="add" />
      <Icon name="upload" />
      <strong>{{ action }}</strong>
      <span>{{ hint }}</span>
    </label>
    <p v-if="error" class="field-error" role="alert">{{ error }}</p>
    <ul v-if="modelValue.length">
      <li v-for="f in modelValue" :key="f.key" class="row">
        <Icon name="file" class="muted" />
        <span class="text">
          <strong>{{ f.name }}</strong>
          <span>{{ size(f.size) }}</span>
        </span>
        <button type="button" class="link" @click="remove(f)">{{ t('Remove') }}</button>
      </li>
    </ul>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import Icon from '../Icon.vue'
import * as store from '../../lib/store'
import { shrink, size } from '../../lib/image'
import { t } from '../../i18n'

const props = defineProps({
  modelValue: Array,
  accept: String,
  capture: String,
  action: String,
  hint: String,
  maxMb: { type: Number, default: 10 },
})
const emit = defineEmits(['update:modelValue'])
const error = ref('')

async function add(e) {
  error.value = ''
  const added = []
  for (const original of e.target.files) {
    const file = await shrink(original)
    if (file.size > props.maxMb * 1e6) {
      error.value = t('{0} is larger than {1} MB. Choose a smaller file.', file.name, props.maxMb)
      continue
    }
    const key = `file:${store.uid()}`
    await store.set(key, file)
    added.push({ key, name: file.name, size: file.size, type: file.type })
  }
  e.target.value = ''
  emit('update:modelValue', [...props.modelValue, ...added])
}

async function remove(f) {
  await store.del(f.key)
  emit('update:modelValue', props.modelValue.filter((x) => x.key !== f.key))
}
</script>

<style scoped>
.files { display: flex; flex-direction: column; gap: 0.625rem; }
.add {
  position: relative;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 0.375rem;
  padding: 1.25rem 1rem;
  border: 1px dashed var(--primary);
  border-radius: 5px;
  color: var(--primary);
  text-align: center;
  cursor: pointer;
}
.add:has(input:focus-visible) { outline: 2px solid var(--ring); outline-offset: 2px; }
.add input { position: absolute; inset: 0; opacity: 0; cursor: pointer; }
.add strong { font-size: 1.125rem; line-height: 1.4; }
.add span { font-size: 0.875rem; color: var(--muted-foreground); }
ul { list-style: none; margin: 0; padding: 0; display: flex; flex-direction: column; gap: 0.625rem; }
.row { display: flex; align-items: center; gap: 0.75rem; padding: 0.75rem 1rem; border: 1px solid var(--border); border-radius: 5px; }
.muted { color: var(--muted-foreground); flex-shrink: 0; }
.text { flex: 1; min-width: 0; display: flex; flex-direction: column; line-height: 1.4; }
.text strong { font-weight: 600; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.text span { font-size: 0.875rem; color: var(--muted-foreground); }
.row .link { padding: 0.5rem 0; min-height: 0; }
.field-error { color: var(--danger); font-weight: 600; }
</style>
