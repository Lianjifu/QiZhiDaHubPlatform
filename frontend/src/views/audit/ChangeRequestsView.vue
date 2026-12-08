<script setup lang="ts">
import CrudPage from '@/components/CrudPage.vue'
import PageHeader from '@/components/PageHeader.vue'
import { changeRequestsResource } from '@/resources/audit'
</script>

<template>
  <div>
    <PageHeader
      title="变更申请"
      description="事前关卡：发起 → 审批 → 执行 → 回滚，执行会写回线上配置"
    />
    <CrudPage :def="changeRequestsResource" />
  </div>
</template>
