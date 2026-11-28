<template>
  <el-avatar :size="size" :src="imageUrl || undefined" fit="cover">
    {{ initials }}
  </el-avatar>
</template>

<script setup>
import { computed, onBeforeUnmount, ref, watch } from 'vue'
import { getAvatar } from '../api/profile'

const props = defineProps({
  name: {
    type: String,
    default: '',
  },
  size: {
    type: [Number, String],
    default: 36,
  },
  hasAvatar: {
    type: Boolean,
    default: false,
  },
  version: {
    type: [Number, String],
    default: 0,
  },
})

const imageUrl = ref('')
const initials = computed(() => (props.name.trim() || 'U').slice(0, 1).toUpperCase())

let objectUrl = ''
let requestId = 0

async function loadAvatar() {
  const currentRequestId = ++requestId
  if (objectUrl) {
    URL.revokeObjectURL(objectUrl)
    objectUrl = ''
  }
  imageUrl.value = ''

  if (!props.hasAvatar) return

  try {
    const blob = await getAvatar()
    if (currentRequestId !== requestId) return

    objectUrl = URL.createObjectURL(blob)
    imageUrl.value = objectUrl
  } catch {
    imageUrl.value = ''
  }
}

watch(() => [props.hasAvatar, props.version], loadAvatar, { immediate: true })

onBeforeUnmount(() => {
  requestId += 1
  if (objectUrl) URL.revokeObjectURL(objectUrl)
})
</script>
