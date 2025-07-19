
<script setup lang="ts">
import { ref, onMounted, watch, defineEmits  } from 'vue'

const props = defineProps<{ text: string }>()
const displayed = ref('')
const emits = defineEmits(['updated'])

const typeText = () => {
  displayed.value = ''
  let i = 0
  const interval = setInterval(() => {
    if (i < props.text.length) {
      displayed.value += props.text[i]
      i++
      emits('updated')
    } else {
      clearInterval(interval)
    }
  }, 10)
}

onMounted(() => {
  typeText()
})

watch(() => props.text, () => {
  typeText()
})
</script>

<template>
  <span>{{ displayed }}</span>
</template>
