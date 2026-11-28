<template>
  <div class="page-header">
    <h1>{{ title }}</h1>
    <div class="page-header__actions">
      <slot />
    </div>
  </div>
</template>

<script setup>
defineProps({
  title: { type: String, required: true },
})
</script>
