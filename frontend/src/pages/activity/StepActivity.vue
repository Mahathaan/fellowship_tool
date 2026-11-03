<template>
  <Field :label="t('Type of activity')" id="kind" required group :error="t(errors.kind_of_engagement || '')">
    <Choices v-model="d.kind_of_engagement" name="kind" :options="kinds" />
  </Field>
  <div v-if="d.kind_of_engagement === 'Other'" class="reveal">
    <Field :label="t('What kind of activity was it?')" id="kind-other" required :error="t(errors.kind_of_engagement_other || '')">
      <input id="kind-other" v-model="d.kind_of_engagement_other" class="box" :aria-invalid="!!errors.kind_of_engagement_other" />
    </Field>
  </div>

  <Field :label="t('Date')" id="date" required :error="t(errors.date || '')">
    <div class="with-icon">
      <input id="date" v-model="d.date" type="date" class="box" :max="today" :aria-invalid="!!errors.date" />
      <Icon name="calendar" />
    </div>
  </Field>

  <Field :label="t('Venue')" id="venue" required :error="t(errors.venue || '')">
    <input id="venue" v-model="d.venue" class="box" :aria-invalid="!!errors.venue" />
  </Field>

  <Field :label="t('Partner organisation')" id="partner">
    <SelectBox id="partner" v-model="d.partner_organisation"
      :placeholder="ctx.partners.value.length ? t('None') : t('No partners in your state yet')"
      :options="ctx.partners.value.map((p) => ({ value: p, label: p }))" />
  </Field>

  <Field :label="t('What happened?')" id="topic" required :error="t(errors.topic || '')">
    <textarea id="topic" v-model="d.topic" class="box" :aria-invalid="!!errors.topic"></textarea>
  </Field>

  <Field :label="t('Photos or minutes')" id="files" group>
    <Files v-model="d.files" accept="image/*,application/pdf,.doc,.docx" :action="t('Add files')" :hint="t('Optional')" />
  </Field>
</template>

<script setup>
import { computed } from 'vue'
import Field from '../../components/form/Field.vue'
import Choices from '../../components/form/Choices.vue'
import SelectBox from '../../components/form/SelectBox.vue'
import Files from '../../components/form/Files.vue'
import Icon from '../../components/Icon.vue'
import { formOptions } from '../../lib/formOptions'
import { activityKinds } from './options'
import { t } from '../../i18n'

defineProps({ d: Object, errors: Object, ctx: Object })
const today = new Date().toLocaleDateString('en-CA')
const kinds = computed(() => activityKinds(formOptions.kind_of_engagement).map((o) => ({ ...o, label: t(o.label) })))
</script>
