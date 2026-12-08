<script setup lang="ts">
/** 角色管理：可视化设置角色权限（按模块分组的多选）。 */
import { computed, ref } from 'vue'
import { ElMessage } from 'element-plus'
import CrudPage from '@/components/CrudPage.vue'
import PageHeader from '@/components/PageHeader.vue'
import { httpGet, httpPut } from '@/api/client'
import { rolesResource, setOrgViewHooks } from '@/resources/org'

interface PermissionItem {
  id: string
  code: string
  name: string
  module: string
  description: string | null
}

const permissionVisible = ref(false)
const saving = ref(false)
const loadingPermissions = ref(false)
const currentRole = ref<Record<string, unknown> | null>(null)
const permissions = ref<PermissionItem[]>([])
const selectedIds = ref<string[]>([])

/** 权限点按模块分组，模块名沿用后端 module 字段。 */
const groupedPermissions = computed(() => {
  const groups = new Map<string, PermissionItem[]>()
  permissions.value.forEach((item) => {
    const bucket = groups.get(item.module)
    if (bucket) bucket.push(item)
    else groups.set(item.module, [item])
  })
  return Array.from(groups, ([module, items]) => ({ module, items }))
})

setOrgViewHooks({
  openRolePermissions: (row) => {
    currentRole.value = row
    selectedIds.value = []
    permissionVisible.value = true
    loadingPermissions.value = true
    // 权限码表与角色已有权限并行拉取，勾选项回显
    const codes = httpGet<PermissionItem[]>('/org/permissions')
      .then((data) => {
        permissions.value = data ?? []
      })
      .catch(() => undefined)
    const assigned = httpGet<{ permission_ids: string[] }>(
      `/org/roles/${row.id}/permissions`,
    )
      .then((data) => {
        selectedIds.value = data?.permission_ids ?? []
      })
      .catch(() => undefined)
    Promise.all([codes, assigned]).finally(() => {
      loadingPermissions.value = false
    })
  },
})

function toggleModule(module: string, checked: unknown): void {
  const ids = permissions.value.filter((item) => item.module === module).map((item) => item.id)
  if (checked !== false) {
    selectedIds.value = Array.from(new Set([...selectedIds.value, ...ids]))
  } else {
    selectedIds.value = selectedIds.value.filter((id) => !ids.includes(id))
  }
}

function moduleChecked(module: string): boolean {
  const ids = permissions.value.filter((item) => item.module === module).map((item) => item.id)
  return ids.length > 0 && ids.every((id) => selectedIds.value.includes(id))
}

function moduleIndeterminate(module: string): boolean {
  const ids = permissions.value.filter((item) => item.module === module).map((item) => item.id)
  const hit = ids.filter((id) => selectedIds.value.includes(id)).length
  return hit > 0 && hit < ids.length
}

async function submitPermissions(): Promise<void> {
  const role = currentRole.value
  if (!role) return
  saving.value = true
  try {
    await httpPut(`/org/roles/${role.id}/permissions`, { permission_ids: selectedIds.value })
    ElMessage.success('角色权限已更新')
    permissionVisible.value = false
  } finally {
    saving.value = false
  }
}
</script>

<template>
  <div>
    <PageHeader title="角色" description="角色绑定权限点，内置角色不允许修改权限" />
    <CrudPage :def="rolesResource" />

    <el-dialog append-to-body v-model="permissionVisible" title="设置角色权限" width="760px" destroy-on-close>
      <el-alert
        type="warning"
        show-icon
        :closable="false"
        title="保存将覆盖该角色的全部权限"
        description="已按当前勾选结果整体覆盖该角色的权限；内置角色不支持此操作。"
      />
      <div v-loading="loadingPermissions" class="permission-body">
        <div v-for="group in groupedPermissions" :key="group.module" class="permission-group">
          <div class="permission-group-header">
            <el-checkbox
              :model-value="moduleChecked(group.module)"
              :indeterminate="moduleIndeterminate(group.module)"
              @change="toggleModule(group.module, $event)"
            >
              {{ group.module }}
            </el-checkbox>
          </div>
          <el-checkbox-group v-model="selectedIds" class="permission-items">
            <el-checkbox v-for="item in group.items" :key="item.id" :value="item.id">
              {{ item.name }}
              <span class="permission-code">{{ item.code }}</span>
            </el-checkbox>
          </el-checkbox-group>
        </div>
      </div>
      <template #footer>
        <el-button @click="permissionVisible = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="submitPermissions">保存权限</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<style scoped>
.permission-body {
  max-height: 460px;
  overflow-y: auto;
  margin-top: 12px;
}
.permission-group {
  margin-bottom: 12px;
}
.permission-group-header {
  padding: 6px 0;
  border-bottom: 1px solid var(--el-border-color-lighter);
  font-weight: 600;
}
.permission-items {
  display: flex;
  flex-wrap: wrap;
  gap: 4px 16px;
  padding: 8px 0 0 24px;
}
.permission-code {
  color: var(--el-text-color-secondary);
  font-size: 12px;
  font-family: 'SFMono-Regular', Consolas, monospace;
}
</style>
