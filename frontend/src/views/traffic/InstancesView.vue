<script setup lang="ts">
/** 网关实例页。数据面实例通过心跳自动注册，此处维护实例信息。 */
import CrudPage from '@/components/CrudPage.vue'
import PageHeader from '@/components/PageHeader.vue'
import { instancesResource } from '@/resources/traffic'
</script>

<template>
  <div>
    <PageHeader
      title="网关实例"
      description="数据面网关实例注册表：实例由心跳自动注册，可在此维护名称、版本与接入地址"
    />
    <CrudPage :def="instancesResource" />
  </div>
</template>
