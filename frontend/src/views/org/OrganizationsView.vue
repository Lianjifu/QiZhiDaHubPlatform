<script setup lang="ts">
import CrudPage from '@/components/CrudPage.vue'
import PageHeader from '@/components/PageHeader.vue'
import { organizationsResource } from '@/resources/org'
</script>

<template>
  <div>
    <PageHeader title="组织" description="租户主体，维护组织档案与联系人" />
    <CrudPage :def="organizationsResource" />
  </div>
</template>
