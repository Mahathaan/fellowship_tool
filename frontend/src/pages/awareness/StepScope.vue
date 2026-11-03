<template>
  <Field :label="t('Kind of engagement')" id="kind" required group :error="t(errors.kind_of_engagement || '')">
    <Choices v-model="d.kind_of_engagement" name="kind" :options="local(KIND)" />
  </Field>
  <div v-if="d.kind_of_engagement === 'Other'" class="reveal">
    <Field :label="t('Describe the engagement')" id="kind-other" required :error="t(errors.kind_of_engagement_other || '')">
      <input id="kind-other" v-model="d.kind_of_engagement_other" class="box" :aria-invalid="!!errors.kind_of_engagement_other" />
    </Field>
  </div>

  <Field :label="t(`Participants' profile`)" id="profile" required group :error="t(errors.participants_profile || '')">
    <Choices v-model="d.participants_profile" name="profile" :options="local(profiles)" />
  </Field>
  <div v-if="d.participants_profile === 'Other'" class="reveal">
    <Field :label="t('Describe who took part')" id="profile-other" required :error="t(errors.participants_profile_other || '')">
      <input id="profile-other" v-model="d.participants_profile_other" class="box" :aria-invalid="!!errors.participants_profile_other" />
    </Field>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import Field from '../../components/form/Field.vue'
import Choices from '../../components/form/Choices.vue'
import { KIND, PROFILE } from './options'
import { t } from '../../i18n'

const props = defineProps({ d: Object, errors: Object, state: String })
// Some groups exist only in some states (Musahar: Bihar).
const profiles = computed(() => PROFILE.filter((o) => !o.state || o.state === props.state))
const local = (list) => list.map((o) => ({ value: o.value, label: t(o.label) }))
</script>
