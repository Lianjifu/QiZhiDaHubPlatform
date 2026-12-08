<script setup lang="ts">
/** 缓存策略页。 */
import CrudPage from '@/components/CrudPage.vue'
import PageHeader from '@/components/PageHeader.vue'
import { cachesResource } from '@/resources/traffic'
</script>

<template>
  <div>
    <PageHeader
      title="缓存策略"
      description="配置网关侧的响应缓存：精确匹配或语义相似匹配、过期时间与绕过条件"
    />
    <CrudPage :def="cachesResource" />
  </div>
</template>
