<!-- A fellow's videos: this month against the target, where each one stands, and
     the latest feedback with a place to hand in the new version. -->
<template>
  <main class="screen videos">
    <BackButton @back="back" />
    <header>
      <h1>{{ t('My videos') }}</h1>
      <p v-if="data" class="intro">{{ t('This month: {0} of {1} videos uploaded', data.uploaded_this_month, data.target) }}</p>
    </header>
    <RouterLink to="/add/video" class="upload"><Icon name="plus" />{{ t('Upload a video') }}</RouterLink>

    <StateBlock v-if="error" kind="error" :title="t('Couldn’t load your videos')" :message="error" @retry="load" />
    <StateBlock v-else-if="!data" kind="loading" />

    <template v-if="data">
      <ul v-if="data.videos.length" class="rows">
        <li v-for="v in data.videos" :key="v.name">
          <RecordRow :to="`/records/video/${encodeURIComponent(v.name)}`" :title="v.title" :sub="sub(v)" :status="{ label: v.stage, tone: v.tone }" />
          <form v-if="adding === v.name" class="link-form" novalidate @submit.prevent="send(v)">
            <label :for="'link-' + v.name">{{ v.status === 'Planned' ? t('Link to the video') : t('Link to the new version') }}</label>
            <input :id="'link-' + v.name" v-model="link" class="box" type="url" inputmode="url" autocomplete="off" autocapitalize="off"
              placeholder="https://drive.google.com/…" :aria-invalid="!!linkError" />
            <p v-if="linkError" class="field-error" role="alert">{{ linkError }}</p>
            <div class="row">
              <button type="button" class="primary outline" @click="adding = null">{{ t('Cancel') }}</button>
              <button type="submit" class="primary" :disabled="sending">{{ sending ? t('Sending…') : t('Send') }}</button>
            </div>
          </form>
          <button v-else-if="v.status === 'Planned'" type="button" class="link add-link" @click="open(v)">{{ t('Add the video link') }}</button>
        </li>
      </ul>
      <StateBlock v-else kind="empty" icon="file" :title="t('No videos yet')" :message="t('Videos you upload, and their feedback, appear here.')" />

      <section v-if="data.latest_feedback">
        <h2 class="section-title">{{ t('Latest feedback') }}</h2>
        <div class="feedback">
          <p class="who"><strong>{{ data.latest_feedback.reviewer_name || t('Nyaaya') }}</strong> <span>{{ when(data.latest_feedback.given_on) }}</span></p>
          <p class="about">{{ data.latest_feedback.video_title }}</p>
          <p class="body">{{ data.latest_feedback.comment }}</p>
          <button v-if="adding !== data.latest_feedback.video" type="button" class="link" @click="open({ name: data.latest_feedback.video, status: 'Feedback Given' })">
            {{ t('Upload a new version') }}
          </button>
        </div>
      </section>
    </template>
  </main>
</template>

<script setup>
import { ref, onMounted, nextTick } from 'vue'
import { useRouter } from 'vue-router'
import BackButton from '../../components/BackButton.vue'
import Icon from '../../components/Icon.vue'
import RecordRow from '../../components/RecordRow.vue'
import StateBlock from '../../components/StateBlock.vue'
import { myVideos, submitVideoLink } from '../../api'
import { t, fmt, day } from '../../i18n'

const router = useRouter()
const data = ref(null)
const error = ref('')
const adding = ref(null)
const link = ref('')
const linkError = ref('')
const sending = ref(false)

const short = (d) => fmt(day(d), { day: 'numeric', month: 'short' })
const when = (s) => (s ? fmt(new Date(String(s).replace(' ', 'T')), { day: 'numeric', month: 'short' }) : '')
function sub(v) {
  if (v.status === 'Published' && v.published_on) return t('Published {0}', short(v.published_on))
  return [v.kind === 'Audio' && t('Audio'), v.kind === 'Feedback video' && t('Feedback video'), v.status === 'Planned' ? t('Not uploaded yet') : t('Updated {0}', when(v.updated)), v.deadline && t('Target {0}', short(v.deadline))]
    .filter(Boolean).join(' · ')
}

async function load() {
  error.value = ''
  try {
    data.value = await myVideos()
  } catch (e) {
    error.value = e.message
  }
}
async function open(v) {
  adding.value = v.name
  link.value = ''
  linkError.value = ''
  await nextTick()
  document.getElementById('link-' + v.name)?.focus()
}
async function send(v) {
  linkError.value = ''
  if (!link.value.trim()) {
    linkError.value = t('Paste the link to your video.')
    return
  }
  sending.value = true
  try {
    await submitVideoLink(v.name, link.value)
    adding.value = null
    await load()
  } catch (e) {
    linkError.value = e.message
  } finally {
    sending.value = false
  }
}
const back = () => (window.history.state?.back ? router.back() : router.replace('/profile'))
onMounted(load)
</script>

<style scoped>
.videos { gap: 1.5rem; padding-bottom: 2rem; }
.upload { display: flex; align-items: center; justify-content: center; gap: 0.375rem; min-height: 3.75rem; border-radius: 0.625rem; background: var(--primary); color: var(--primary-foreground); font-size: 1.125rem; font-weight: 700; text-decoration: none; }
.rows { list-style: none; margin: 0; padding: 0; }
.rows li + li { border-top: 1px solid var(--border); }
.add-link { padding: 0 0 0.875rem; font-weight: 600; }
.link-form { display: flex; flex-direction: column; gap: 0.5rem; padding-bottom: 1rem; }
.link-form label { font-family: var(--font-label); font-weight: 500; color: var(--primary); }
.row { display: flex; gap: 0.75rem; }
.row button { flex: 1; min-height: 3rem; }
section { display: flex; flex-direction: column; gap: 0.75rem; }
.feedback { padding: 1rem; border: 1px solid var(--border); border-radius: 5px; display: flex; flex-direction: column; gap: 0.5rem; align-items: flex-start; }
.who span, .about { color: var(--muted-foreground); font-size: 0.875rem; }
.body { line-height: 1.5; white-space: pre-line; }
.feedback .link { font-weight: 600; }
</style>
