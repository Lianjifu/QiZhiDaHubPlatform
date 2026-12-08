<script setup lang="ts">
/** 调用明细：只读列表，数据由网关数据面异步回写。 */
import PageHeader from '@/components/PageHeader.vue'
import ResourceTable from '@/components/ResourceTable.vue'
import { requestLogsResource } from '@/resources/observability'
</script>

<template>
  <div>
    <PageHeader
      title="调用明细"
      description="网关侧每次模型调用的链路记录：状态码、耗时、首字延迟、Token 消耗与错误信息"
    />
    <ResourceTable
      :path="requestLogsResource.path"
      :columns="requestLogsResource.columns"
      :search-placeholder="requestLogsResource.searchPlaceholder"
    />
  </div>
</template>
