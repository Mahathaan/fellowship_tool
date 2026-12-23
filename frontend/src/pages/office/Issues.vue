<template>
  <div class="office-page">
    <div class="head">
      <div>
        <h1>{{ t('Systemic issues') }}</h1>
        <p class="sub">{{ t('Problems fellows have seen in the community') }}{{ rows ? ` · ${t(rows.length === 1 ? '1 issue' : '{0} issues', rows.length)}` : '' }}</p>
      </div>
      <div class="actions"><button type="button" class="btn outline" :disabled="!rows?.length" @click="exportCsv">{{ t('Export to CSV') }}</button></div>
    </div>
    <div class="filters">
      <input v-model="search" type="search" :placeholder="t('Search the issues')" :aria-label="t('Search the issues')" />
      <label class="sr" for="district">{{ t('District') }}</label>
      <select id="district" v-model="district">
        <option value="">{{ t('District: All') }}</option>
        <option v-for="x in districts" :key="x" :value="x">{{ tv(x) }}</option>
      </select>
      <label class="sr" for="month">{{ t('Month') }}</label>
      <input id="month" v-model="month" type="month" class="month" />
    </div>
    <StateBlock v-if="error" kind="error" :message="error" @retry="load" />
    <StateBlock v-else-if="!rows" kind="loading" />
    <template v-else>
      <table v-if="shown.length" v-cards class="table">
        <thead><tr><th>{{ t('Issue') }}</th><th>{{ t('District') }}</th><th>{{ t('Raised by') }}</th><th>{{ t('Date') }}</th></tr></thead>
        <tbody>
          <tr v-for="r in shown" :key="r.name" class="clickable" @click="$router.push(`/office/records/session/${encodeURIComponent(r.name)}`)">
            <td><strong>{{ r.issue }}</strong><span class="muted"> · {{ r.venue }}</span></td>
            <td>{{ tv(r.district || r.state) }}</td>
            <td>{{ r.fellow_name }}</td>
            <td>{{ r.date ? fmt(day(r.date), { day: 'numeric', month: 'short' }) : '' }}</td>
          </tr>
        </tbody>
      </table>
      <StateBlock v-else kind="empty" :title="t('No issues match')" :message="t('Try another month or clear the search.')" />
    </template>
    <p class="foot">{{ t('Each issue opens the awareness session it was raised in. Issues are free text, so search stands in for categories until Nyaaya defines them.') }}</p>
  </div>
</template>

<script setup>
import { ref, computed, watch, onMounted } from 'vue'
import StateBlock from '../../components/StateBlock.vue'
import { office } from '../../api'
import { downloadCsv } from '../../lib/csv'
import { t, fmt, day, tv } from '../../i18n'

const rows = ref(null)
const search = ref('')
const district = ref('')
const month = ref('')
const error = ref('')
const districts = computed(() => [...new Set((rows.value || []).map((r) => r.district).filter(Boolean))].sort())
const shown = computed(() => (rows.value || []).filter((r) => !district.value || r.district === district.value))
function exportCsv() {
  downloadCsv('systemic-issues.csv', ['Issue', 'Venue', 'State', 'District', 'Raised by', 'Date', 'Session'],
    shown.value.map((r) => [r.issue, r.venue, r.state, r.district, r.fellow_name, r.date, r.name]))
}
let timer
async function load() {
  error.value = ''
  try {
    rows.value = (await office('issues', { month: month.value || null, search: search.value.trim() || null })).issues
  } catch (e) {
    error.value = e.message
  }
}
watch(search, () => { clearTimeout(timer); timer = setTimeout(load, 350) })
watch(month, load)
onMounted(load)
</script>

<style scoped src="./office.css"></style>
<style scoped>
.muted { color: var(--muted-foreground); font-weight: 400; }
.month { min-width: 0 !important; font-weight: 600 !important; }
.sr { position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%); }
</style>
