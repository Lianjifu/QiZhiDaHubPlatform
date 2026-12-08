<script setup lang="ts">
/**
 * ECharts 图表容器。
 *
 * 负责实例的创建、数据更新、窗口尺寸变化时的重绘，以及组件卸载时的销毁。
 */
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
import * as echarts from 'echarts'
import type { ECharts, EChartsOption } from 'echarts'

const props = withDefaults(
  defineProps<{ option: EChartsOption; height?: string }>(),
  { height: '320px' },
)

const container = ref<HTMLDivElement | null>(null)

let chart: ECharts | null = null
let observer: ResizeObserver | null = null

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
  // 容器尺寸变化（栅格换行、侧边栏折叠等）同样需要重绘
  observer = new ResizeObserver(() => chart?.resize())
  observer.observe(container.value)
})

watch(() => props.option, render, { deep: true })

onBeforeUnmount(() => {
  window.removeEventListener('resize', handleResize)
  observer?.disconnect()
  observer = null
  chart?.dispose()
  chart = null
})
</script>

<template>
  <div ref="container" class="base-chart" :style="{ height: props.height }" />
</template>

<style scoped>
.base-chart {
  width: 100%;
}
</style>
