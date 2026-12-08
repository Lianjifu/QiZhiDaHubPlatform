<script setup lang="ts">
/**
 * 工单。
 *
 * 行内「分派」与「解决」分别打开对应弹窗：
 * 分派需要处理人（当前用户有成员查看权限时可直接选择成员，否则填写成员 ID），
 * 解决必须填写处理结果，处理结果会作为工单结论保存。
 */
import { onMounted, ref } from 'vue'
import CrudPage from '@/components/CrudPage.vue'
import PageHeader from '@/components/PageHeader.vue'
import ParamDialog from '@/views/support/components/ParamDialog.vue'
import { httpPage } from '@/api/client'
import { hasPermission } from '@/utils/permission'
import { paramDialog, submitParamDialog, ticketAssigneeOptions, ticketsResource } from '@/resources/support'

interface MemberItem {
  id: string
  username: string
  display_name: string
}

const crudRef = ref<InstanceType<typeof CrudPage> | null>(null)

/** 可选的处理人；没有成员查看权限时留空，分派弹窗退化为手工填写成员 ID。 */
async function loadMembers(): Promise<void> {
  if (!hasPermission('org:member:read')) return
  try {
    const data = await httpPage<MemberItem>('/org/members', { page: 1, page_size: 200 })
    ticketAssigneeOptions.value = (data.items ?? []).map((member) => ({
      label: `${member.display_name}（${member.username}）`,
      value: member.id,
    }))
  } catch {
    // 错误已由请求层提示
  }
}

onMounted(loadMembers)

/** 分派 / 解决成功后刷新列表，让状态与处理人同步更新。 */
async function submitParam(values: Record<string, unknown>): Promise<void> {
  await submitParamDialog(values)
  await crudRef.value?.reload()
}
</script>

<template>
  <div>
    <PageHeader title="工单" description="受理用户提交的问题，分派处理人并记录处理结果" />
    <CrudPage ref="crudRef" :def="ticketsResource" />
    <ParamDialog
      v-model="paramDialog.visible"
      :title="paramDialog.title"
      :submit-text="paramDialog.submitText"
      :fields="paramDialog.fields"
      :initial="paramDialog.initial"
      :on-submit="submitParam"
    />
  </div>
</template>
