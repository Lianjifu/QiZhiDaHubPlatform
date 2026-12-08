<script setup lang="ts">
import PageHeader from '@/components/PageHeader.vue'
import ResourceTable from '@/components/ResourceTable.vue'
import { auditLogsResource } from '@/resources/audit'
</script>

<template>
  <div>
    <PageHeader
      title="审计日志"
      description="记录所有写操作的发生轨迹，由中间件自动落库，只读不可修改"
    />
    <ResourceTable
      :path="auditLogsResource.path"
      :columns="auditLogsResource.columns"
      :search-placeholder="auditLogsResource.searchPlaceholder"
    />
  </div>
</template>
