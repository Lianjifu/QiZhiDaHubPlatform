<script setup lang="ts">
import CrudPage from '@/components/CrudPage.vue'
import PageHeader from '@/components/PageHeader.vue'
import { plansResource } from '@/resources/org'
</script>

<template>
  <div>
    <PageHeader title="套餐" description="平台级的计费套餐，组织订阅时选择" />
    <CrudPage :def="plansResource" />
  </div>
</template>
