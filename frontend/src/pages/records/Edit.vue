<!-- Correct a record after it was sent in. What is typed stays on the phone until
     it is saved, so a lost signal or a closed app loses nothing. -->
<template>
  <div class="edit-page">
    <main class="screen">
      <BackButton @back="back" />
      <StateBlock v-if="error" kind="error" :message="error" @retry="load" />
      <StateBlock v-else-if="!form" kind="loading" />
      <template v-else>
        <header>
          <h1>{{ t('Edit record') }}</h1>
          <p class="intro">{{ form.title }}</p>
        </header>
        <p v-if="form.checked" class="callout again">
          <strong>{{ t('Already checked by your state manager') }}</strong><br />{{ t('Saving a change sends it for a check again.') }}
        </p>
        <EditField v-for="f in shown" :id="'edit-' + f.fieldname" :key="f.fieldname" v-model="values[f.fieldname]" :f="f"
          :error="f.fieldname === missing ? t('Fill in {0}.', f.label) : ''" @file="files[f.fieldname] = $event" />
        <p v-if="failure" class="error" role="alert">{{ failure }}</p>
      </template>
    </main>
    <footer v-if="form" class="actions">
      <button type="button" class="primary" :disabled="busy || !changed" @click="save">{{ busy ? t('Saving…') : t('Save changes') }}</button>
    </footer>
  </div>
</template>

<script setup>
import { computed, nextTick, onMounted, reactive, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import BackButton from '../../components/BackButton.vue'
import StateBlock from '../../components/StateBlock.vue'
import EditField from '../../components/form/EditField.vue'
import { recordForm, saveRecord, uploadFile } from '../../api'
import { DOCTYPE_SLUG } from '../../lib/records'
import * as store from '../../lib/store'
import { shrink } from '../../lib/image'
import { t } from '../../i18n'

const route = useRoute()
const router = useRouter()
const { slug, name } = route.params
const key = `edit:${slug}/${name}`
const doctype = Object.keys(DOCTYPE_SLUG).find((d) => DOCTYPE_SLUG[d] === slug)

const form = ref(null)
const values = reactive({})
const files = reactive({})
const error = ref('')
const failure = ref('')
const missing = ref('')
const busy = ref(false)

const shown = computed(() => form.value.fields.filter((f) => !f.show_if || values[f.show_if.field] === f.show_if.value))
const isFile = (f) => f.type.startsWith('Attach')
const edits = computed(() => Object.fromEntries(form.value.fields
  .filter((f) => !isFile(f) && String(values[f.fieldname] ?? '') !== String(f.value ?? ''))
  .map((f) => [f.fieldname, values[f.fieldname]])))
const changed = computed(() => Object.keys(edits.value).length || Object.values(files).some(Boolean))

async function load() {
  error.value = ''
  try {
    form.value = await recordForm(slug, name)
    for (const f of form.value.fields) values[f.fieldname] = f.value ?? ''
    const kept = await store.get(key).catch(() => null)
    if (kept?.modified === form.value.modified) Object.assign(values, kept.edits)
  } catch (e) {
    error.value = e.message
  }
}

watch(values, () => {
  if (!form.value) return
  missing.value = ''
  store.set(key, { modified: form.value.modified, edits: { ...edits.value } }).catch(() => {})
})

async function save() {
  failure.value = ''
  // Only what this person emptied: an old record may lack answers they do not have.
  missing.value = shown.value.find((f) => f.required && f.fieldname in edits.value && !String(values[f.fieldname] ?? '').trim())?.fieldname || ''
  if (missing.value) {
    await nextTick()
    document.getElementById(`edit-${missing.value}`)?.focus()
    return
  }
  busy.value = true
  try {
    const send = { ...edits.value }
    for (const [field, file] of Object.entries(files)) {
      if (!file) continue
      const small = await shrink(file)
      send[field] = (await uploadFile(small, small.name, doctype, name, field)).file_url
    }
    await saveRecord(slug, name, send, form.value.modified)
    await store.del(key)
    back()
  } catch (e) {
    failure.value = e.message
  } finally {
    busy.value = false
  }
}

const back = () => (window.history.state?.back ? router.back() : router.replace(`/records/${slug}/${encodeURIComponent(name)}`))
onMounted(load)
</script>

<style scoped>
.edit-page { min-height: 100dvh; display: flex; flex-direction: column; }
.screen { flex: 1; min-height: 0; padding-bottom: 2.5rem; }
.again { color: var(--foreground); background: #e7f1f2; }
.actions { position: sticky; bottom: 0; z-index: 1; width: 100%; max-width: 28rem; margin: 0 auto; padding: 1rem 2.375rem calc(1.5rem + env(safe-area-inset-bottom)); border-top: 1px solid var(--border); background: var(--background); }
</style>
