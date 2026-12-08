<script setup lang="ts">
/**
 * ECharts 容器组件。
 *
 * 负责实例的创建、随窗口尺寸自适应以及卸载时的销毁，
 * 图表配置由父组件通过 `option` 传入。
 */
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
import * as echarts from 'echarts'
import type { ECharts, EChartsOption } from 'echarts'

const props = withDefaults(defineProps<{ option: EChartsOption; height?: string }>(), {
  height: '320px',
})

const container = ref<HTMLDivElement | null>(null)
let chart: ECharts | null = null

function render(): void {
  chart?.setOption(props.option, true)
}

function handleResize(): void {
  chart?.resize()
}

onMounted(() => {
  if (!container.value) return
  chart = echarts.init(container.value)
  render()
  window.addEventListener('resize', handleResize)
})

watch(() => props.option, render, { deep: true })

onBeforeUnmount(() => {
  window.removeEventListener('resize', handleResize)
  chart?.dispose()
  chart = null
})
</script>

<template>
  <div ref="container" class="echart" :style="{ height }" />
</template>

<style scoped>
.echart {
  width: 100%;
}
</style>
