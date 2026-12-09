<script setup lang="ts">
/**
 * 品牌标识（图形部分）。
 *
 * 与登录页、品牌标识组件使用同一套企智搭家族图形与配色，
 * 跨产品保持一致，因此用固定色值而不是主题令牌。
 */
withDefaults(defineProps<{ size?: number }>(), { size: 28 })
</script>

<template>
  <svg
    class="brand-logo"
    :width="size"
    :height="size"
    viewBox="4 2 74 72"
    xmlns="http://www.w3.org/2000/svg"
    focusable="false"
    aria-hidden="true"
  >
    <rect x="6" y="26" width="44" height="44" rx="13" fill="#6828d8" />
    <rect x="26.5" y="2.5" width="51" height="51" rx="15.5" fill="#ffffff" />
    <rect x="30" y="6" width="44" height="44" rx="13" fill="#f87818" />
  </svg>
</template>

<style scoped>
.brand-logo {
  flex: none;
  display: block;
}
</style>
