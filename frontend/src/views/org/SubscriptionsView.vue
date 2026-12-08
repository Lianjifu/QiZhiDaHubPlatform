<script setup lang="ts">
import CrudPage from '@/components/CrudPage.vue'
import PageHeader from '@/components/PageHeader.vue'
import { subscriptionsResource } from '@/resources/org'
</script>

<template>
  <div>
    <PageHeader title="订阅" description="组织的套餐订阅，支持按周期续费" />
    <CrudPage :def="subscriptionsResource" />
  </div>
</template>
