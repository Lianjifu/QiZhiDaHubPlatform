<script setup lang="ts">
import CrudPage from '@/components/CrudPage.vue'
import PageHeader from '@/components/PageHeader.vue'
import { providersResource } from '@/resources/catalog'
</script>

<template>
  <div>
    <PageHeader title="模型厂商" description="维护接入的模型厂商与协议、接入地址" />
    <CrudPage :def="providersResource" />
  </div>
</template>
