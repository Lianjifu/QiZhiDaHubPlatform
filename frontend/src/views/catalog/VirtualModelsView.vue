<script setup lang="ts">
import CrudPage from '@/components/CrudPage.vue'
import PageHeader from '@/components/PageHeader.vue'
import { virtualModelsResource } from '@/resources/catalog'
</script>

<template>
  <div>
    <PageHeader title="虚拟模型" description="对业务方暴露的服务入口，模型换代时只改路由不改调用方" />
    <CrudPage :def="virtualModelsResource" />
  </div>
</template>
