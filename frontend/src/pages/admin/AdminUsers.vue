<template>
  <div>
    <PageHeader title="User Management">
      <el-button type="primary" @click="openCreate">Add user</el-button>
    </PageHeader>
    <div class="surface-card surface-card__body">
      <div class="toolbar">
        <el-input
          v-model="filters.q"
          clearable
          placeholder="Search name, username, email or ID"
          @keyup.enter="search"
          @clear="search"
        >
          <template #prefix><el-icon><Search /></el-icon></template>
        </el-input>
        <el-select v-model="filters.role" clearable placeholder="All roles" @change="search">
          <el-option label="Administrator" value="admin" />
          <el-option label="Teacher" value="teacher" />
          <el-option label="Student" value="student" />
        </el-select>
        <el-select v-model="filters.status" clearable placeholder="All statuses" @change="search">
          <el-option label="Active" value="active" />
          <el-option label="Disabled" value="disabled" />
        </el-select>
        <el-button type="primary" @click="search">Search</el-button>
        <el-button @click="resetFilters">Reset</el-button>
      </div>
      <div class="table-wrap" v-loading="loading">
        <el-table :data="records" style="width: 100%">
          <el-table-column prop="username" label="Username" min-width="140" />
          <el-table-column prop="nickname" label="Name" min-width="160" />
          <el-table-column prop="role_name" label="Role" min-width="130" />
          <el-table-column prop="email" label="Email" min-width="190" />
          <el-table-column prop="student_no" label="Student no." min-width="130" />
          <el-table-column prop="teacher_no" label="Teacher no." min-width="130" />
          <el-table-column label="Status" width="110">
            <template #default="scope">
              <el-tag :type="scope.row.status === 'active' ? 'success' : 'info'" effect="light">
                {{ scope.row.status_name }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column label="Created" min-width="155">
            <template #default="scope">{{ formatDateTime(scope.row.created_at, 'YYYY-MM-DD') }}</template>
          </el-table-column>
          <el-table-column label="Actions" width="235" fixed="right">
            <template #default="scope">
              <el-button link type="primary" @click="openEdit(scope.row)">Edit</el-button>
              <el-button
                link
                type="warning"
                :disabled="scope.row.id === auth.user?.id"
                @click="handleResetPassword(scope.row)"
              >
                Reset password
              </el-button>
              <el-button
                link
                :type="scope.row.status === 'active' ? 'danger' : 'success'"
                :disabled="scope.row.id === auth.user?.id"
                @click="toggleStatus(scope.row)"
              >
                {{ scope.row.status === 'active' ? 'Disable' : 'Enable' }}
              </el-button>
            </template>
          </el-table-column>
        </el-table>
      </div>
      <div v-if="!loading && records.length === 0" class="empty-panel">No users found.</div>
      <PaginationBar
        :total="total"
        :page="page"
        :size="size"
        @update:page="changePage"
        @update:size="changeSize"
      />
    </div>

    <el-dialog v-model="dialogVisible" :title="editingUser ? 'Edit user' : 'Add user'" width="700px">
      <el-form ref="formRef" :model="form" :rules="rules" label-position="top">
        <div class="form-grid">
          <el-form-item label="Username" prop="username">
            <el-input v-model="form.username" maxlength="64" :disabled="Boolean(editingUser)" />
          </el-form-item>
          <el-form-item label="Name" prop="nickname">
            <el-input v-model="form.nickname" maxlength="120" />
          </el-form-item>
          <el-form-item v-if="!editingUser" label="Role" prop="role">
            <el-select v-model="form.role" style="width: 100%">
              <el-option v-for="item in roleOptions" :key="item.code" :label="item.name" :value="item.code" />
            </el-select>
          </el-form-item>
          <el-form-item v-if="!editingUser" label="Password" prop="password">
            <el-input v-model="form.password" type="password" show-password autocomplete="new-password" />
          </el-form-item>
          <el-form-item label="Email" prop="email">
            <el-input v-model="form.email" maxlength="160" />
          </el-form-item>
          <el-form-item label="Phone">
            <el-input v-model="form.phone" maxlength="32" />
          </el-form-item>
          <el-form-item v-if="isStudent" label="Student number">
            <el-input v-model="form.studentNo" maxlength="40" />
          </el-form-item>
          <el-form-item v-if="isTeacher" label="Teacher number">
            <el-input v-model="form.teacherNo" maxlength="40" />
          </el-form-item>
          <el-form-item v-if="isStudent || isTeacher" label="Department">
            <el-select v-model="form.departmentId" clearable style="width: 100%">
              <el-option v-for="department in departments" :key="department.id" :label="department.name" :value="department.id" />
            </el-select>
          </el-form-item>
          <el-form-item v-if="isStudent" label="Major">
            <el-input v-model="form.major" maxlength="120" />
          </el-form-item>
          <el-form-item v-if="isStudent" label="Grade level">
            <el-input v-model="form.gradeLevel" maxlength="32" />
          </el-form-item>
          <el-form-item v-if="isTeacher" label="Title">
            <el-input v-model="form.title" maxlength="80" />
          </el-form-item>
        </div>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">Cancel</el-button>
        <el-button type="primary" :loading="saving" @click="saveUser">Save</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Search } from '@element-plus/icons-vue'
import { useAuthStore } from '../../stores/auth'
import PageHeader from '../../components/PageHeader.vue'
import PaginationBar from '../../components/PaginationBar.vue'
import {
  createUser,
  getAdminOptions,
  getAdminUsers,
  resetUserPassword,
  setUserStatus,
  updateUser,
} from '../../api/admin'
import { formatDateTime } from '../../utils/date'

const filters = reactive({ q: '', role: '', status: '' })
const auth = useAuthStore()
const records = ref([])
const total = ref(0)
const page = ref(1)
const size = ref(10)
const loading = ref(false)
const saving = ref(false)
const dialogVisible = ref(false)
const editingUser = ref(null)
const formRef = ref()
const roleOptions = ref([])
const departments = ref([])
const form = reactive(emptyForm())
const isStudent = computed(() => (editingUser.value?.role_code || form.role) === 'student')
const isTeacher = computed(() => (editingUser.value?.role_code || form.role) === 'teacher')
const rules = {
  username: [{ required: true, message: 'Enter a username.', trigger: 'blur' }],
  nickname: [{ required: true, message: 'Enter a name.', trigger: 'blur' }],
  role: [{ required: true, message: 'Select a role.', trigger: 'change' }],
  email: [{ type: 'email', message: 'Enter a valid email address.', trigger: 'blur' }],
  password: [{ min: 6, max: 128, message: 'Use between 6 and 128 characters.', trigger: 'blur' }],
}

function emptyForm() {
  return {
    username: '',
    nickname: '',
    role: 'student',
    password: '123456',
    email: '',
    phone: '',
    studentNo: '',
    teacherNo: '',
    departmentId: '',
    major: '',
    gradeLevel: '',
    title: '',
  }
}

async function loadUsers() {
  loading.value = true
  try {
    const data = await getAdminUsers({
      page: page.value,
      size: size.value,
      q: filters.q || undefined,
      role: filters.role || undefined,
      status: filters.status || undefined,
    })
    records.value = data.records
    total.value = data.total
  } catch (error) {
    ElMessage.error(error.message)
  } finally {
    loading.value = false
  }
}

function search() {
  page.value = 1
  loadUsers()
}

function resetFilters() {
  filters.q = ''
  filters.role = ''
  filters.status = ''
  search()
}

function changePage(value) {
  page.value = value
  loadUsers()
}

function changeSize(value) {
  size.value = value
  page.value = 1
  loadUsers()
}

function resetForm() {
  Object.assign(form, emptyForm())
}

function openCreate() {
  editingUser.value = null
  resetForm()
  dialogVisible.value = true
}

function openEdit(user) {
  editingUser.value = user
  Object.assign(form, {
    ...emptyForm(),
    username: user.username,
    nickname: user.nickname,
    email: user.email || '',
    phone: user.phone || '',
    studentNo: user.student_no || '',
    teacherNo: user.teacher_no || '',
    departmentId: user.student_department_id || user.teacher_department_id || '',
    major: user.major || '',
    gradeLevel: user.grade_level || '',
    title: user.title || '',
  })
  dialogVisible.value = true
}

async function saveUser() {
  const valid = await formRef.value.validate().catch(() => false)
  if (!valid) return
  saving.value = true
  try {
    if (editingUser.value) {
      await updateUser(editingUser.value.id, form)
      ElMessage.success('User updated.')
    } else {
      await createUser(form)
      ElMessage.success('User created.')
    }
    dialogVisible.value = false
    await loadUsers()
  } catch (error) {
    ElMessage.error(error.message)
  } finally {
    saving.value = false
  }
}

async function toggleStatus(user) {
  const nextStatus = user.status === 'active' ? 'disabled' : 'active'
  try {
    await ElMessageBox.confirm(
      `${nextStatus === 'disabled' ? 'Disable' : 'Enable'} ${user.username}?`,
      'Confirm account status',
      { type: nextStatus === 'disabled' ? 'warning' : 'info' },
    )
    await setUserStatus(user.id, nextStatus)
    ElMessage.success('Account status updated.')
    await loadUsers()
  } catch (error) {
    if (error !== 'cancel' && error !== 'close') ElMessage.error(error.message)
  }
}

async function handleResetPassword(user) {
  try {
    await ElMessageBox.confirm(`Reset ${user.username}'s password to 123456?`, 'Reset password', { type: 'warning' })
    await resetUserPassword(user.id)
    ElMessage.success('Password reset to 123456.')
  } catch (error) {
    if (error !== 'cancel' && error !== 'close') ElMessage.error(error.message)
  }
}

onMounted(async () => {
  try {
    const options = await getAdminOptions()
    roleOptions.value = options.roles
    departments.value = options.departments
  } catch (error) {
    ElMessage.error(error.message)
  }
  loadUsers()
})
</script>
