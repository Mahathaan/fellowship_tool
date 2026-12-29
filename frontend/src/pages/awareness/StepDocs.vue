<template>
  <Field :label="t('Photos')" id="photos" group>
    <Files v-model="d.photos" accept="image/jpeg,image/png" :action="t('Add photos')" :hint="t('JPG or PNG, up to 10 MB each')" />
  </Field>
  <Field :label="t('Participant feedback')" id="videos" group>
    <Files v-model="d.feedback_videos" accept="video/*,audio/*,image/*,application/pdf,.doc,.docx" :action="t('Add files')"
      :hint="t('Video, audio, photo or document. Videos up to 5 minutes each.')" :max-mb="100" />
  </Field>
  <Field :label="t('Attendance sheet')" id="attendance" group>
    <Files v-model="d.attendance_sheet" accept="image/*,application/pdf" :action="t('Add the attendance sheet')"
      :hint="t('A clear photo or a PDF of the signed sheet')" />
  </Field>
  <p class="callout dark">{{ t('Did someone at this session need more help? Add them as a client after you submit.') }}</p>
</template>

<script setup>
import Field from '../../components/form/Field.vue'
import Files from '../../components/form/Files.vue'
import { t } from '../../i18n'

defineProps({ d: Object, errors: Object, ctx: Object })
</script>

<style scoped>
.dark { color: var(--foreground); }
</style>
