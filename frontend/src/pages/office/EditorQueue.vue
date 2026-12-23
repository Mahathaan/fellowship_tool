<!-- The video editor's work: videos the team sent for editing, oldest first. -->
<template>
  <div class="office-page">
    <div class="head">
      <div>
        <h1>{{ t('Videos to edit') }}</h1>
        <p class="sub">{{ t('Approved by the Nyaaya team. Send the edited cut back as a Drive link.') }}</p>
      </div>
    </div>

    <div class="filters" role="group" :aria-label="t('Videos')">
      <button v-for="tb in TABS" :key="tb.key" type="button" class="chip" :aria-pressed="tab === tb.key" @click="tab = tb.key">
        {{ t(tb.label) }}<span v-if="counts" class="n">{{ counts[tb.key] }}</span>
      </button>
    </div>

    <StateBlock v-if="error" kind="error" :message="error" @retry="load" />
    <StateBlock v-else-if="!rows" kind="loading" />
    <div v-else-if="rows.length" class="scroll"><table v-cards class="table">
      <thead>
        <tr>
          <th>{{ t('Video') }}</th><th>{{ t('Fellow') }}</th><th>{{ t('State') }}</th><th>{{ t('Target date') }}</th>
          <th>{{ tab === 'todo' ? t('Waiting') : tab === 'edited' ? t('Sent back') : t('Published') }}</th><th></th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="v in rows" :key="v.name" class="clickable" @click="open(v)">
          <td class="strong">{{ v.title }}<span v-if="v.kind === 'Audio'" class="tag info">{{ t('Audio') }}</span></td>
          <td>{{ v.fellow_name }}</td>
          <td>{{ tv(v.state) }}</td>
          <td>{{ v.deadline ? short(v.deadline) : '' }}</td>
          <td v-if="tab === 'todo'"><span v-if="wait(v) >= 5" class="tag warn">{{ waitLabel(v) }}</span><template v-else>{{ waitLabel(v) }}</template></td>
          <td v-else>{{ short(tab === 'edited' ? v.updated : v.published_on) }}</td>
          <td><RouterLink :to="link(v)" @click.stop>{{ tab === 'todo' ? t('Edit') : t('Open') }}</RouterLink></td>
        </tr>
      </tbody>
    </table></div>
    <StateBlock v-else kind="empty" icon="check" :title="t(EMPTY[tab][0])" :message="t(EMPTY[tab][1])" />
  </div>
</template>

<script setup>
import { ref, watch, onMounted } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import StateBlock from '../../components/StateBlock.vue'
import { editor } from '../../api'
import { t, tv, fmt, day } from '../../i18n'

const TABS = [
  { key: 'todo', label: 'To edit' },
  { key: 'edited', label: 'Edited' },
  { key: 'published', label: 'Published' },
]
const EMPTY = {
  todo: ['Nothing to edit right now', 'Videos the Nyaaya team approves appear here.'],
  edited: ['No edited videos waiting', 'Videos you send back wait here until the team publishes them.'],
  published: ['Nothing published yet', 'Published videos appear here.'],
}
const router = useRouter()
const route = useRoute()
const tab = ref(TABS.some((x) => x.key === route.query.tab) ? route.query.tab : 'todo')
const rows = ref(null)
const counts = ref(null)
const error = ref('')

const short = (d) => fmt(day(String(d).slice(0, 10)), { day: 'numeric', month: 'short' })
const wait = (v) => Math.max(0, Math.floor((Date.now() - new Date(String(v.sent_on).replace(' ', 'T'))) / 864e5))
const waitLabel = (v) => (wait(v) === 0 ? t('Today') : t(wait(v) === 1 ? '1 day' : '{0} days', wait(v)))
const link = (v) => `/office/editor/${encodeURIComponent(v.name)}`
const open = (v) => router.push(link(v))

async function load() {
  error.value = ''
  rows.value = null
  try {
    const res = await editor('queue', { tab: tab.value })
    rows.value = res.videos
    counts.value = res.counts
  } catch (e) {
    error.value = e.message
  }
}
watch(tab, (v) => {
  router.replace({ query: v === 'todo' ? {} : { tab: v } })
  load()
})
onMounted(load)
</script>

<style scoped src="./office.css"></style>
<style scoped>
.n { margin-left: 0.5rem; font-weight: 400; opacity: 0.8; }
</style>
