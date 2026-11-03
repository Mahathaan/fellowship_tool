<template>
  <p v-if="!formOptions.kind_of_engagement.length" class="callout">
    {{ t('These choices load the first time you open the form with signal. Connect once, then they work offline.') }}
  </p>

  <Field :label="t('Kind of engagement')" id="kind" required group :error="t(errors.kind_of_engagement || '')">
    <Choices v-model="d.kind_of_engagement" name="kind" :options="formOptions.kind_of_engagement" />
  </Field>
  <div v-if="d.kind_of_engagement === 'Other'" class="reveal">
    <Field :label="t('Describe the engagement')" id="kind-other" required :error="t(errors.kind_of_engagement_other || '')">
      <input id="kind-other" v-model="d.kind_of_engagement_other" class="box" :aria-invalid="!!errors.kind_of_engagement_other" />
    </Field>
  </div>

  <Field :label="t(`Participants' profile`)" id="profile" required group :error="t(errors.participants_profile || '')">
    <Choices v-model="d.participants_profile" name="profile" :options="formOptions.participants_profile" />
  </Field>
  <div v-if="d.participants_profile === 'Other'" class="reveal">
    <Field :label="t('Describe who took part')" id="profile-other" required :error="t(errors.participants_profile_other || '')">
      <input id="profile-other" v-model="d.participants_profile_other" class="box" :aria-invalid="!!errors.participants_profile_other" />
    </Field>
  </div>
</template>

<script setup>
import Field from '../../components/form/Field.vue'
import Choices from '../../components/form/Choices.vue'
import { formOptions } from '../../lib/formOptions'
import { t } from '../../i18n'

defineProps({ d: Object, errors: Object, ctx: Object })
</script>
