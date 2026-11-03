<template>
  <p class="intro">{{ t("Enter the CNR number and we'll fetch the case from eCourts.") }}</p>

  <Field :label="t('Case type')" id="case-type">
    <SelectBox id="case-type" v-model="d.case_type" :placeholder="t('Choose one')"
      :options="CASE_TYPES.map((o) => ({ value: o.value, label: t(o.label) }))" />
  </Field>
  <div v-if="d.case_type === 'Other'" class="reveal">
    <Field :label="t('What kind of case?')" id="case-type-other" required :error="t(errors.case_type_other || '')">
      <input id="case-type-other" v-model="d.case_type_other" class="box" :aria-invalid="!!errors.case_type_other" />
    </Field>
  </div>

  <Field :label="t('CNR number')" id="cnr" :hint="t('16 characters, printed on the case papers')">
    <input id="cnr" v-model="d.cnr_number" class="box" autocapitalize="characters" autocomplete="off" spellcheck="false"
      maxlength="16" @input="d.cnr_number = d.cnr_number.toUpperCase(); d.fetched = ''" />
  </Field>
  <button type="button" class="primary outline fetch" :disabled="!cnrReady || busy" @click="fetchCase">
    <Icon name="search" :size="20" />
    {{ busy ? t('Fetching…') : t('Fetch case details') }}
  </button>
  <p v-if="d.fetched === 'found'" class="callout good" role="status">
    {{ t('Found on eCourts. Check the details below; you can change any of them.') }}
  </p>
  <p v-else-if="d.fetched" class="callout" role="status">{{ d.fetched }}</p>

  <Field :label="t('Court / jurisdiction')" id="court">
    <input id="court" v-model="d.court_name" class="box" />
  </Field>
  <Field :label="t('Parties')" id="parties" :hint="t('For example: Sunita Kumari vs Ramesh Paswan')">
    <input id="parties" v-model="d.parties" class="box" />
  </Field>
  <Field :label="t('Stage of the case')" id="stage">
    <input id="stage" v-model="d.case_stage" class="box" />
  </Field>
  <Field :label="t('Next hearing date')" id="hearing">
    <div class="with-icon">
      <input id="hearing" v-model="d.next_hearing_date" type="date" class="box" />
      <Icon name="calendar" />
    </div>
  </Field>
</template>

<script setup>
import { ref, computed } from 'vue'
import Field from '../../components/form/Field.vue'
import SelectBox from '../../components/form/SelectBox.vue'
import Icon from '../../components/Icon.vue'
import { CASE_TYPES, joinParties } from './options'
import { call, isOffline } from '../../api'
import { t } from '../../i18n'

const props = defineProps({ d: Object, errors: Object, ctx: Object })
const busy = ref(false)
// eCourts sends stages in capitals ("EVIDENCE"); fellows read "Evidence".
const sentence = (s) => (s && s === s.toUpperCase() ? s.charAt(0) + s.slice(1).toLowerCase() : s)
const cnrReady = computed(() => /^[A-Za-z0-9]{16}$/.test(props.d.cnr_number.trim()))

// eCourts fills what it knows; the fellow can change all of it, and with no answer
// everything is entered by hand.
async function fetchCase() {
  const d = props.d
  busy.value = true
  d.fetched = ''
  try {
    const c = await call('fellowship_tool.nyaaya_fellowship.pwa.fetch_ecourts_case', { cnr: d.cnr_number.trim().toUpperCase() })
    const parties = joinParties(c.petitioner, c.respondent)
    Object.assign(d, {
      court_name: c.court_name || d.court_name,
      parties: parties || d.parties,
      case_stage: sentence(c.case_stage) || d.case_stage,
      next_hearing_date: c.next_hearing_date || d.next_hearing_date,
      case_number: c.case_number || '',
      date_of_filing: c.date_of_filing || '',
    })
    d.fetched = c.court_name || parties ? 'found' : t('No details came back. Enter them manually.')
  } catch (e) {
    d.fetched = isOffline(e) ? t('No signal right now. Enter the details manually, or fetch them later.') : e.message
  } finally {
    busy.value = false
  }
}
</script>

<style scoped>
.intro { margin-top: -1rem; }
.fetch { display: flex; align-items: center; justify-content: center; gap: 0.5rem; min-height: 3.25rem; font-size: 1.0625rem; margin-top: -1rem; }
.callout { margin-top: -0.75rem; }
.callout.good { color: var(--success); }
</style>
