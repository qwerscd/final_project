<template>
  <div
    ref="chartElement"
    class="base-echart"
    :style="{ height }"
    role="img"
    :aria-label="label"
  />
</template>

<script setup>
import { nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import * as echarts from 'echarts'

const props = defineProps({
  option: { type: Object, required: true },
  height: { type: String, default: '280px' },
  label: { type: String, default: 'Dashboard chart' },
})

const chartElement = ref(null)
let chartInstance = null
let resizeObserver = null

function updateChart() {
  if (!chartInstance || !props.option) return
  chartInstance.setOption(props.option, { notMerge: true, lazyUpdate: true })
}

function resizeChart() {
  chartInstance?.resize()
}

onMounted(() => {
  if (!chartElement.value) return

  chartInstance = echarts.init(chartElement.value)
  updateChart()

  if (typeof ResizeObserver !== 'undefined') {
    resizeObserver = new ResizeObserver(resizeChart)
    resizeObserver.observe(chartElement.value)
  } else {
    window.addEventListener('resize', resizeChart)
  }
})

watch(
  () => props.option,
  async () => {
    await nextTick()
    updateChart()
  },
  { deep: true },
)

onBeforeUnmount(() => {
  resizeObserver?.disconnect()
  window.removeEventListener('resize', resizeChart)
  chartInstance?.dispose()
  chartInstance = null
})
</script>

<style scoped>
.base-echart {
  width: 100%;
  min-width: 0;
}
</style>
