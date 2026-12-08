<script setup lang="ts">
import CrudPage from '@/components/CrudPage.vue'
import PageHeader from '@/components/PageHeader.vue'
import { departmentsResource } from '@/resources/org'
</script>

<template>
  <div>
    <PageHeader title="部门" description="组织内的树形部门，层级路径由后端维护" />
    <CrudPage :def="departmentsResource" />
  </div>
</template>
