<script setup lang="ts">
import CrudPage from '@/components/CrudPage.vue'
import PageHeader from '@/components/PageHeader.vue'
import { credentialsResource } from '@/resources/catalog'
</script>

<template>
  <div>
    <PageHeader title="厂商凭证" description="上游厂商的调用密钥，密文存储、列表只显示前缀；该资源受变更管控，修改需走变更申请" />
    <CrudPage :def="credentialsResource" />
  </div>
</template>
