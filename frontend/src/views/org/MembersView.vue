<script setup lang="ts">
/** 成员管理：邀请（初始口令只返回一次）、禁用/启用、重置密码、批量导入。 */
import { onMounted, reactive, ref } from 'vue'
import { ElMessage } from 'element-plus'
import CrudPage from '@/components/CrudPage.vue'
import PageHeader from '@/components/PageHeader.vue'
import { httpGet, httpPost } from '@/api/client'
import { membersResource, setOrgViewHooks } from '@/resources/org'

interface NamedItem {
  id: string
  code: string
  name: string
}

interface InviteResult {
  id: string
  username: string
  display_name: string
  email: string
  initial_password: string
}

const crudRef = ref<InstanceType<typeof CrudPage> | null>(null)
const roles = ref<NamedItem[]>([])
const departments = ref<NamedItem[]>([])

/** 邀请成员 */
const inviteVisible = ref(false)
const inviting = ref(false)
const inviteForm = reactive({
  email: '',
  display_name: '',
  department_id: '',
  role_ids: [] as string[],
})

/** 邀请结果：初始口令只在这里展示一次 */
const passwordVisible = ref(false)
const invited = ref<InviteResult | null>(null)

/** 重置密码 */
const resetVisible = ref(false)
const resetting = ref(false)
const resetTarget = ref<Record<string, unknown> | null>(null)
const resetForm = reactive({ new_password: '', confirm: '' })

/** 批量导入 */
const importVisible = ref(false)
const importing = ref(false)
const importText = ref('')

setOrgViewHooks({
  openInvite: () => {
    inviteForm.email = ''
    inviteForm.display_name = ''
    inviteForm.department_id = ''
    inviteForm.role_ids = []
    inviteVisible.value = true
  },
  openBatchImport: () => {
    importText.value = ''
    importVisible.value = true
  },
  openResetPassword: (row) => {
    resetTarget.value = row
    resetForm.new_password = ''
    resetForm.confirm = ''
    resetVisible.value = true
  },
})

async function loadOptions(): Promise<void> {
  const [roleData, deptData] = await Promise.all([
    httpGet<{ items: NamedItem[] }>('/org/roles', { page: 1, page_size: 200 }),
    httpGet<{ items: NamedItem[] }>('/org/departments', { page: 1, page_size: 200 }),
  ])
  roles.value = roleData.items ?? []
  departments.value = deptData.items ?? []
}

onMounted(() => {
  loadOptions().catch(() => undefined)
})

async function submitInvite(): Promise<void> {
  if (!inviteForm.email.trim()) {
    ElMessage.warning('请填写邀请邮箱')
    return
  }
  inviting.value = true
  try {
    const result = await httpPost<InviteResult>('/org/members/invite', {
      email: inviteForm.email.trim(),
      display_name: inviteForm.display_name.trim() || undefined,
      department_id: inviteForm.department_id || undefined,
      role_ids: inviteForm.role_ids,
    })
    inviteVisible.value = false
    invited.value = result
    passwordVisible.value = true
    await crudRef.value?.reload()
  } finally {
    inviting.value = false
  }
}

async function submitReset(): Promise<void> {
  const target = resetTarget.value
  if (!target) return
  if (resetForm.new_password.length < 8) {
    ElMessage.warning('新密码至少 8 位')
    return
  }
  if (resetForm.new_password !== resetForm.confirm) {
    ElMessage.warning('两次输入的密码不一致')
    return
  }
  resetting.value = true
  try {
    await httpPost(`/org/members/${target.id}/reset-password`, {
      new_password: resetForm.new_password,
    })
    ElMessage.success('密码已重置')
    resetVisible.value = false
  } finally {
    resetting.value = false
  }
}

async function submitImport(): Promise<void> {
  let parsed: unknown
  try {
    parsed = JSON.parse(importText.value)
  } catch {
    ElMessage.warning('请输入合法的 JSON 数组')
    return
  }
  if (!Array.isArray(parsed) || parsed.length === 0) {
    ElMessage.warning('请至少填写一名成员')
    return
  }
  importing.value = true
  try {
    const created = await httpPost<unknown[]>('/org/members/batch-import', { members: parsed })
    ElMessage.success(`成功导入 ${created.length} 名成员`)
    importVisible.value = false
    await crudRef.value?.reload()
  } finally {
    importing.value = false
  }
}

async function copyPassword(): Promise<void> {
  if (!invited.value) return
  await navigator.clipboard.writeText(invited.value.initial_password)
  ElMessage.success('已复制初始口令')
}
</script>

<template>
  <div>
    <PageHeader title="成员" description="平台的登录主体，可邀请、禁用、重置密码与批量导入" />
    <CrudPage ref="crudRef" :def="membersResource" />

    <!-- 邀请成员 -->
    <el-dialog append-to-body v-model="inviteVisible" title="邀请成员" width="560px" destroy-on-close>
      <el-form label-width="90px" @submit.prevent>
        <el-form-item label="邮箱" required>
          <el-input v-model="inviteForm.email" placeholder="成员的工作邮箱" clearable />
        </el-form-item>
        <el-form-item label="姓名">
          <el-input
            v-model="inviteForm.display_name"
            placeholder="可留空，成员首次登录后可自行修改"
            clearable
          />
        </el-form-item>
        <el-form-item label="部门">
          <el-select
            v-model="inviteForm.department_id"
            placeholder="可留空"
            clearable
            filterable
            style="width: 100%"
          >
            <el-option v-for="dept in departments" :key="dept.id" :label="dept.name" :value="dept.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="角色">
          <el-select
            v-model="inviteForm.role_ids"
            multiple
            placeholder="可留空"
            filterable
            style="width: 100%"
          >
            <el-option
              v-for="role in roles"
              :key="role.id"
              :label="`${role.name}（${role.code}）`"
              :value="role.id"
            />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="inviteVisible = false">取消</el-button>
        <el-button type="primary" :loading="inviting" @click="submitInvite">发送邀请</el-button>
      </template>
    </el-dialog>

    <!-- 初始口令：只展示这一次 -->
    <el-dialog append-to-body v-model="passwordVisible" title="邀请成功" width="520px" destroy-on-close>
      <el-alert
        type="warning"
        show-icon
        :closable="false"
        title="初始口令只显示这一次"
        description="平台不保存明文口令，请立即复制并线下转交给成员；关闭本窗口后无法再次查看。"
      />
      <div v-if="invited" class="password-box">
        <div class="password-meta">
          成员：{{ invited.display_name || invited.username }}（{{ invited.email }}）
        </div>
        <div class="password-value">{{ invited.initial_password }}</div>
        <el-button size="small" @click="copyPassword">复制口令</el-button>
      </div>
      <template #footer>
        <el-button type="primary" @click="passwordVisible = false">我已保存</el-button>
      </template>
    </el-dialog>

    <!-- 重置密码 -->
    <el-dialog append-to-body v-model="resetVisible" title="重置密码" width="520px" destroy-on-close>
      <el-form label-width="100px" @submit.prevent>
        <el-form-item label="新密码" required>
          <el-input
            v-model="resetForm.new_password"
            type="password"
            show-password
            placeholder="至少 8 位"
          />
        </el-form-item>
        <el-form-item label="确认新密码" required>
          <el-input
            v-model="resetForm.confirm"
            type="password"
            show-password
            placeholder="再次输入新密码"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="resetVisible = false">取消</el-button>
        <el-button type="primary" :loading="resetting" @click="submitReset">确认重置</el-button>
      </template>
    </el-dialog>

    <!-- 批量导入 -->
    <el-dialog append-to-body v-model="importVisible" title="批量导入成员" width="640px" destroy-on-close>
      <el-alert
        type="info"
        show-icon
        :closable="false"
        title="成员数组"
        description="每项需要 username、email、password、display_name，可选 phone、department_id、job_title、role_ids。"
      />
      <el-input
        v-model="importText"
        type="textarea"
        :rows="12"
        class="import-input"
        placeholder="[{&quot;username&quot;:&quot;zhangsan&quot;,&quot;email&quot;:&quot;zhangsan@example.com&quot;,&quot;password&quot;:&quot;Abc12345&quot;,&quot;display_name&quot;:&quot;张三&quot;}]"
      />
      <template #footer>
        <el-button @click="importVisible = false">取消</el-button>
        <el-button type="primary" :loading="importing" @click="submitImport">开始导入</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<style scoped>
.password-box {
  margin-top: 16px;
  padding: 16px;
  border: 1px solid var(--el-border-color);
  border-radius: 6px;
  background: var(--el-fill-color-light);
}
.password-meta {
  color: var(--el-text-color-secondary);
  font-size: 13px;
}
.password-value {
  margin: 10px 0 12px;
  font-family: 'SFMono-Regular', Consolas, monospace;
  font-size: 22px;
  font-weight: 600;
  letter-spacing: 1px;
  word-break: break-all;
}
.import-input {
  margin-top: 12px;
  font-family: 'SFMono-Regular', Consolas, monospace;
}
</style>
