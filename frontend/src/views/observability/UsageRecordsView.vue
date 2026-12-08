<script setup lang="ts">
/** 用量记录：只读列表，按天/小时汇总的调用量与计费金额。 */
import PageHeader from '@/components/PageHeader.vue'
import ResourceTable from '@/components/ResourceTable.vue'
import { usageRecordsResource } from '@/resources/observability'
</script>

<template>
  <div>
    <PageHeader
      title="用量记录"
      description="按统计周期汇总的调用量：请求数、输入/输出 Token、缓存 Token 与计费金额"
    />
    <ResourceTable
      :path="usageRecordsResource.path"
      :columns="usageRecordsResource.columns"
      :search-placeholder="usageRecordsResource.searchPlaceholder"
    />
  </div>
</template>
