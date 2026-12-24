<template>
  <div class="office-page">
    <div class="head">
      <div>
        <h1>{{ t('Fellows') }}</h1>
        <p class="sub">{{ rows ? t(rows.length === 1 ? '1 fellow' : '{0} fellows', rows.length) + (user.state ? ` · ${tv(user.state)}` : '') : '' }}</p>
      </div>
      <div class="actions">
        <button type="button" class="btn outline" :disabled="!rows" @click="exportCsv">{{ t('Export') }}</button>
        <router-link v-if="canMove" to="/office/fellows/handover" class="btn outline">{{ t('Move work') }}</router-link>
        <router-link v-if="canAdd" to="/office/fellows/add" class="btn solid">{{ t('Add fellows') }}</router-link>
      </div>
    </div>
    <div v-if="seesApplications" class="subtabs">
      <span class="chip" aria-pressed="true">{{ t('Fellows') }}</span>
      <RouterLink to="/office/fellows/applications" class="chip">{{ t('Applications {0}', attention.applications || '') }}</RouterLink>
    </div>
    <div class="filters">
      <label class="sr" for="district">{{ t('District') }}</label>
      <select id="district" v-model="district">
        <option value="">{{ t('District: All') }}</option>
        <option v-for="x in districts" :key="x" :value="x">{{ tv(x) }}</option>
      </select>
      <label class="sr" for="attention">{{ t('Needs attention') }}</label>
      <select id="attention" v-model="attentionOnly">
        <option value="">{{ t('Everyone') }}</option>
        <option value="1">{{ t('Needs attention only') }}</option>
      </select>
    </div>
    <StateBlock v-if="error" kind="error" :message="error" @retry="load" />
    <StateBlock v-else-if="!rows" kind="loading" />
    <div v-else class="scroll">
      <table v-cards class="table">
        <thead><tr><th>{{ t('Fellow') }}</th><th>{{ t('District') }}</th><th>{{ t('Partner organisations') }}</th><th>{{ t('This month') }}</th><th>{{ t('Needs attention') }}</th><th>{{ t('Last active') }}</th></tr></thead>
        <tbody>
          <tr v-for="f in shown" :key="f.user" class="clickable" @click="$router.push(fellowLink(f))">
            <td class="strong"><RouterLink :to="fellowLink(f)" @click.stop>{{ f.full_name }}</RouterLink><span v-if="user.role !== 'State Manager' && f.state" class="muted"> · {{ tv(f.state) }}</span></td>
            <td>{{ tv(f.district) || '—' }}</td>
            <td>{{ f.partners.join(', ') || '—' }}</td>
            <td>{{ t(f.records === 1 ? '1 record' : '{0} records', f.records) }}</td>
            <td>
              <span v-if="f.flagged" class="tag bad">{{ t('{0} flagged', f.flagged) }}</span>
              <span v-if="f.inactive" class="tag bad">{{ f.days_quiet === null ? t('No records yet') : t('Inactive {0} days', f.days_quiet) }}</span>
              <template v-if="!f.flagged && !f.inactive">—</template>
            </td>
            <td>{{ last(f) }}</td>
          </tr>
        </tbody>
      </table>
      <p v-if="!shown.length" class="empty">{{ t('No fellows match.') }}</p>
    </div>
    <p class="foot">{{ t('“This month” counts sessions, counselling and pre-litigation. A fellow is inactive after 10 days with no new record.') }}</p>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import StateBlock from '../../components/StateBlock.vue'
import { office } from '../../api'
import { seen } from '../../lib/seen'
import { downloadCsv } from '../../lib/csv'
import { session } from '../../session'
import { attention } from '../../lib/alerts'
import { t, fmt, tv } from '../../i18n'

const user = session.user
const canAdd = ['Project Manager', 'Central Team IT', 'State Manager'].includes(user.role)
const canMove = ['Central Team IT', 'State Manager'].includes(user.role)
const seesApplications = ['State Manager', 'Central Team', 'Central Team IT', 'Project Manager'].includes(user.role)
const fellowLink = (f) => `/office/fellows/of/${encodeURIComponent(f.user)}`
const rows = ref(null)
const districts = ref([])
const district = ref('')
const attentionOnly = ref('')
const error = ref('')
const shown = computed(() => (rows.value || []).filter((f) => (!district.value || f.district === district.value) && (!attentionOnly.value || f.flagged || f.inactive)))
const last = (f) =>
  !f.last_active ? t('Never') : f.days_quiet === 0 ? t('Today') : f.days_quiet === 1 ? t('Yesterday') : f.days_quiet < 7 ? t('{0} days ago', f.days_quiet)
    : fmt(new Date(String(f.last_active).replace(' ', 'T')), { day: 'numeric', month: 'short' })
function exportCsv() {
  downloadCsv('fellows.csv', ['Fellow', 'State', 'District', 'Partner organisations', 'Records this month', 'Sessions', 'Counselling', 'Pre-litigation', 'Cases', 'Flagged', 'Days since last record'],
    shown.value.map((f) => [f.full_name, f.state, f.district, f.partners.join('; '), f.records, f.sessions, f.counselling, f.prelitigation, f.cases, f.flagged, f.days_quiet ?? '']))
}
async function load() {
  error.value = ''
  try {
    await seen('fellows', () => office('fellows'), (res) => {
      rows.value = res.fellows
      districts.value = res.districts
    })
  } catch (e) {
    error.value = e.message
  }
}
onMounted(load)
</script>

<style scoped src="./office.css"></style>
<style scoped>
.muted { color: var(--muted-foreground); font-weight: 400; }
td .tag + .tag { margin-left: 0.375rem; }
.sr { position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%); }
.subtabs { display: flex; gap: 0.625rem; margin-top: -1rem; }
.subtabs .chip { display: inline-flex; align-items: center; text-decoration: none; }
</style>