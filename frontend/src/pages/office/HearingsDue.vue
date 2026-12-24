<!-- Cases whose hearing has passed with no update from the fellow. -->
<template>
  <div class="office-page">
    <div class="head">
      <div>
        <h1>{{ t('Hearings without an update') }}</h1>
        <p class="sub">{{ t('The hearing date has passed and nobody has said what happened.') }}</p>
      </div>
    </div>
    <StateBlock v-if="error" kind="error" :message="error" @retry="load" />
    <StateBlock v-else-if="!rows" kind="loading" />
    <StateBlock v-else-if="!rows.length" kind="empty" icon="check" :title="t('Every case is up to date')" message="" />
    <table v-else v-cards class="table">
      <thead><tr>
        <th>{{ t('Client') }}</th><th>{{ t('Case number') }}</th><th>{{ t('Court') }}</th><th>{{ t('Fellow') }}</th>
        <th v-if="!user.state">{{ t('State') }}</th><th>{{ t('Hearing date') }}</th><th></th>
      </tr></thead>
      <tbody>
        <tr v-for="r in rows" :key="r.name" class="clickable" @click="$router.push(caseLink(r))">
          <td class="strong">{{ r.client_name }}</td>
          <td>{{ r.case_number || '—' }}</td>
          <td>{{ r.court || '—' }}</td>
          <td>{{ r.fellow_name }}</td>
          <td v-if="!user.state">{{ tv(r.state) }}</td>
          <td>{{ fmt(day(r.hearing), { day: 'numeric', month: 'short', year: 'numeric' }) }}</td>
          <td><RouterLink :to="caseLink(r)" @click.stop>{{ t('Open case') }}</RouterLink></td>
        </tr>
      </tbody>
    </table>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import StateBlock from '../../components/StateBlock.vue'
import { caseUpdates } from '../../api'
import { seen } from '../../lib/seen'
import { session } from '../../session'
import { t, tv, fmt, day } from '../../i18n'

const user = session.user
const caseLink = (r) => `/office/cases/${encodeURIComponent(r.name)}`
const rows = ref(null)
const error = ref('')

async function load() {
  error.value = ''
  try {
    await seen('overdue', () => caseUpdates('overdue'), (v) => { rows.value = v })
  } catch (e) {
    error.value = e.message
  }
}
onMounted(load)
</script>

<style scoped src="./office.css"></style>
