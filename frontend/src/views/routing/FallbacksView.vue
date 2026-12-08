<script setup lang="ts">
/** 重试降级与熔断策略页。 */
import CrudPage from '@/components/CrudPage.vue'
import PageHeader from '@/components/PageHeader.vue'
import { fallbacksResource } from '@/resources/routing'
</script>

<template>
  <div>
    <PageHeader
      title="重试降级与熔断"
      description="配置重试次数、退避间隔、超时时间与熔断阈值，决定上游异常时的兜底行为"
    />
    <CrudPage :def="fallbacksResource" />
  </div>
</template>
