<script setup lang="ts">
/** 路由规则页。路由规则受变更管控，页面只提供新建与查看入口。 */
import CrudPage from '@/components/CrudPage.vue'
import PageHeader from '@/components/PageHeader.vue'
import { routesResource } from '@/resources/routing'
</script>

<template>
  <div>
    <PageHeader
      title="路由规则"
      description="维护一次调用应落到哪些后端模型及其分发策略。该资源受变更管控，修改需通过「变更申请 → 审批 → 执行」流程完成"
    />
    <el-alert
      class="governance-alert"
      type="warning"
      show-icon
      :closable="false"
      title="路由规则已纳入变更管控"
      description="直接编辑或删除会被后端拒绝，请在「变更申请 → 审批 → 执行」流程中发起变更，审批通过后由执行流程落地。"
    />
    <CrudPage :def="routesResource" />
  </div>
</template>

<style scoped>
.governance-alert {
  margin-bottom: 12px;
}
</style>
