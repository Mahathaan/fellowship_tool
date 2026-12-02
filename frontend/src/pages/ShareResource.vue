<!-- Share a link with the fellows of your state: a toolkit, an article, session material. -->
<template>
  <main class="screen">
    <BackButton @back="$router.back()" />
    <header>
      <h1>{{ t('Upload a resource') }}</h1>
      <p class="intro">{{ t('Fellows in your state will see it under Resources.') }}</p>
    </header>

    <form class="form" novalidate @submit.prevent="submit">
      <Field :label="t('What is it?')" id="type" required group :error="errors.type">
        <Choices v-model="d.type" name="type" :options="TYPES" />
      </Field>
      <Field :label="t('Title')" id="title" required :error="errors.title">
        <input id="title" v-model="d.title" class="box" :aria-invalid="!!errors.title" />
      </Field>
      <Field :label="t('Link')" id="url" required :error="errors.url" :hint="t('A Google Drive link anyone in your state can open.')">
        <input id="url" v-model="d.url" class="box" type="url" inputmode="url" autocomplete="off" autocapitalize="off"
          spellcheck="false" placeholder="https://drive.google.com/…" :aria-invalid="!!errors.url" />
      </Field>
      <Field :label="t('Short description')" id="description">
        <textarea id="description" v-model="d.description" class="box"></textarea>
      </Field>
      <Field :label="t('Language')" id="language">
        <input id="language" v-model="d.language" class="box" :placeholder="t('For example: Hindi')" />
      </Field>
      <p v-if="failure" class="error" role="alert">{{ failure }}</p>
      <button type="submit" class="btn solid" :disabled="busy">{{ busy ? t('Sending…') : t('Share it') }}</button>
    </form>
  </main>
</template>

<script setup>
import { reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import BackButton from '../components/BackButton.vue'
import Field from '../components/form/Field.vue'
import Choices from '../components/form/Choices.vue'
import { shareResource } from '../api'
import { isLink, normalise } from './video/options'
import { t } from '../i18n'

const TYPES = [
  { value: 'Toolkit', label: 'Toolkit' },
  { value: 'Opinion piece', label: 'Opinion piece' },
  { value: 'Session material', label: 'Session material' },
  { value: 'Other', label: 'Other' },
]
const router = useRouter()
const d = reactive({ type: '', title: '', url: '', description: '', language: '' })
const errors = reactive({})
const failure = ref('')
const busy = ref(false)

async function submit() {
  Object.assign(errors, {
    type: d.type ? '' : t('Choose what kind of resource it is.'),
    title: d.title.trim() ? '' : t('Give the resource a title.'),
    url: !d.url.trim() ? t('Paste the link to the resource.') : isLink(d.url) ? '' : t('Paste the full link, starting with https://'),
  })
  if (Object.values(errors).some(Boolean)) return
  failure.value = ''
  busy.value = true
  try {
    await shareResource({ ...d, url: normalise(d.url) })
    router.replace('/training')
  } catch (e) {
    failure.value = e.message
  } finally {
    busy.value = false
  }
}
</script>

<style scoped>
.form { display: flex; flex-direction: column; gap: 1.25rem; }
.btn { align-self: flex-start; }
</style>
