<script setup lang="ts">
/**
 * 品牌标识。
 *
 * 图形是三块叠放的圆角方块，右侧是文字组：主名 + 产品名 + 字距排布的英文名。
 *
 * 图形与配色是**企智搭家族统一标识**，跨产品保持一致，不跟随页面主题色走，
 * 因此这里用固定色值而不是 `--brand` / `--purple` 令牌。
 */
withDefaults(
  defineProps<{
    /** 标识图形尺寸 */
    size?: number
    /** 主名，如「企智搭」 */
    name?: string
    /** 产品名，如「管理中枢」 */
    sub?: string
    /** 是否显示英文名 */
    showEn?: boolean
  }>(),
  {
    size: 56,
    name: '企智搭',
    sub: '管理中枢',
    showEn: true,
  },
)
</script>

<template>
  <span class="brand-mark" :aria-label="`${name} · ${sub}`">
    <svg
      class="brand-mark-icon"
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
    <span class="brand-mark-text">
      <span class="brand-mark-name">{{ name }}</span>
      <span class="brand-mark-sub">{{ sub }}</span>
      <span v-if="showEn" class="brand-mark-en">QIZHIDA</span>
    </span>
  </span>
</template>

<style scoped>
.brand-mark {
  display: inline-flex;
  align-items: center;
  gap: var(--space-3);
}
.brand-mark-icon {
  flex: none;
  display: block;
}
.brand-mark-text {
  display: flex;
  flex-direction: column;
  min-width: 0;
  line-height: 1;
}
.brand-mark-name {
  font-size: 26px;
  font-weight: 700;
  letter-spacing: -0.01em;
  color: #6828d8;
}
.brand-mark-sub {
  margin-top: 6px;
  font-size: 13px;
  letter-spacing: 0.04em;
  color: var(--text-muted);
}
.brand-mark-en {
  margin-top: 8px;
  font-size: 11px;
  font-weight: 600;
  letter-spacing: 0.42em;
  color: #f87818;
}
</style>
