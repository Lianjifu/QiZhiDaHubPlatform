<script setup lang="ts">
import CrudPage from '@/components/CrudPage.vue'
import PageHeader from '@/components/PageHeader.vue'
import { modelsResource } from '@/resources/catalog'
</script>

<template>
  <div>
    <PageHeader title="模型目录" description="上游模型的目录与计价单价，计价按 token 线性计算" />
    <CrudPage :def="modelsResource" />
  </div>
</template>
