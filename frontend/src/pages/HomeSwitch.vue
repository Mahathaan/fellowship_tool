<!-- Fellows get their own work; managers and coordinators get their team's. -->
<template>
  <ManagerHome v-if="manager" />
  <FellowHome v-else />
</template>

<script setup>
import { computed, defineAsyncComponent } from 'vue'
import { session } from '../session'

const FellowHome = defineAsyncComponent(() => import('./Home.vue'))
const ManagerHome = defineAsyncComponent(() => import('./ManagerHome.vue'))
const MANAGERS = ['State Manager', 'Coordinator', 'Central Team IT']
const manager = computed(() => MANAGERS.includes(session.user?.role))
</script>
