<template>
  <button class="back" type="button" @click="$emit('back')">
    <Icon name="back" />
    {{ t('Back') }}
  </button>
</template>

<script setup>
import Icon from './Icon.vue'
import { t } from '../i18n'

defineEmits(['back'])
</script>
