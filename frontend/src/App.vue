<script setup lang="ts">
import { RouterView } from 'vue-router'
import { onMounted, watch } from 'vue'
import { useTheme } from '@/composables/useTheme'

const { theme } = useTheme()

onMounted(() => {
  document.documentElement.setAttribute('data-theme', theme.value)
})

watch(theme, (newTheme) => {
  document.documentElement.setAttribute('data-theme', newTheme)
})
</script>

<template>
  <RouterView />
</template>
