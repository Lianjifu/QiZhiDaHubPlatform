<script setup lang="ts">
/** 限流规则页。 */
import CrudPage from '@/components/CrudPage.vue'
import PageHeader from '@/components/PageHeader.vue'
import { rateLimitsResource } from '@/resources/traffic'
</script>

<template>
  <div>
    <PageHeader
      title="限流规则"
      description="按组织、成员、API Key、路由或模型等维度限制调用频次，超出阈值直接拒绝"
    />
    <CrudPage :def="rateLimitsResource" />
  </div>
</template>
