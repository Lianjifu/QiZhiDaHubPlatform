<script setup lang="ts">
/** 成本记录：只读列表，展示出账状态与金额。 */
import PageHeader from '@/components/PageHeader.vue'
import ResourceTable from '@/components/ResourceTable.vue'
import { costRecordsResource } from '@/resources/observability'
</script>

<template>
  <div>
    <PageHeader
      title="成本记录"
      description="按成本类型拆分的计费明细：数量、单价、金额与出账状态（未出账 / 已出账 / 已结算）"
    />
    <ResourceTable
      :path="costRecordsResource.path"
      :columns="costRecordsResource.columns"
      :search-placeholder="costRecordsResource.searchPlaceholder"
    />
  </div>
</template>
