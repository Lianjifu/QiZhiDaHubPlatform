<script setup lang="ts">
/**
 * 开放平台密钥。
 *
 * 密钥明文只在创建与轮换的响应里返回一次，创建 / 轮换成功后用弹窗醒目提示立即保存；
 * 密钥的修改受变更管控，只能通过「变更申请 → 审批 → 执行」流程调整，
 * 吊销则是密钥泄露后的应急止血通道，始终放行但需要二次确认。
 */
import CrudPage from '@/components/CrudPage.vue'
import PageHeader from '@/components/PageHeader.vue'
import SecretDialog from '@/views/system/components/SecretDialog.vue'
import { apiKeySecret, apiKeysResource } from '@/resources/system'
</script>

<template>
  <div>
    <PageHeader
      title="开放平台密钥"
      description="为外部系统签发调用凭证；密钥明文只在创建与轮换时返回一次"
    />
    <el-alert
      class="apikey-notice"
      type="warning"
      :closable="false"
      title="密钥修改受变更管控"
      description="名称、授权范围、额度绑定等调整需通过「变更申请 → 审批 → 执行」流程完成；轮换与吊销不受该流程限制，吊销是密钥泄露后的应急止血通道。"
    />
    <CrudPage :def="apiKeysResource" />
    <SecretDialog
      v-model="apiKeySecret.visible"
      :secret="apiKeySecret.key"
      :name="apiKeySecret.name"
      :scene="apiKeySecret.scene"
    />
  </div>
</template>

<style scoped>
.apikey-notice {
  margin-bottom: 12px;
}
</style>
