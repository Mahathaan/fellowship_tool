<template>
  <Field :label="t('Number of attendees')" id="attendees" required :error="t(errors.number_of_attendees || '')">
    <input id="attendees" v-model="d.number_of_attendees" class="box" inputmode="numeric" pattern="[0-9]*"
      :aria-invalid="!!errors.number_of_attendees" />
  </Field>

  <Field :label="t('What did participants learn, ask or show interest in?')" id="learnings">
    <textarea id="learnings" v-model="d.participant_learnings" class="box"></textarea>
  </Field>

  <Field :label="t('Follow-up required')" id="follow" group>
    <Choices v-model="d.follow_up_required" name="follow" pair :options="YES_NO.map((o) => ({ ...o, label: t(o.label) }))" />
  </Field>
  <div v-if="d.follow_up_required === 'Yes'" class="reveal">
    <Field :label="t('Next step')" id="next" required :error="t(errors.follow_up_steps || '')">
      <div class="with-icon">
        <select id="next" v-model="d.follow_up_steps" class="box" :aria-invalid="!!errors.follow_up_steps">
          <option value="" disabled>{{ t('Choose one') }}</option>
          <option v-for="o in FOLLOW_UP" :key="o.value" :value="o.value">{{ t(o.label) }}</option>
        </select>
        <Icon name="down" />
      </div>
    </Field>
    <Field v-if="d.follow_up_steps === 'Other'" :label="t('Describe the next step')" id="next-other" required
      :error="t(errors.follow_up_steps_other || '')">
      <input id="next-other" v-model="d.follow_up_steps_other" class="box" :aria-invalid="!!errors.follow_up_steps_other" />
    </Field>
  </div>

  <Field :label="t('Challenges and learnings')" id="challenges">
    <textarea id="challenges" v-model="d.challenges_learnings" class="box"></textarea>
  </Field>

  <Field :label="t('Identified systemic issues')" id="systemic"
    :hint="t('For example: &quot;Participants reported denial of ration due to Aadhaar mismatch.&quot;')">
    <textarea id="systemic" v-model="d.systemic_issues" class="box"></textarea>
  </Field>
</template>

<script setup>
import Field from '../../components/form/Field.vue'
import Choices from '../../components/form/Choices.vue'
import Icon from '../../components/Icon.vue'
import { YES_NO, FOLLOW_UP } from './options'
import { t } from '../../i18n'

defineProps({ d: Object, errors: Object, ctx: Object })
</script>
