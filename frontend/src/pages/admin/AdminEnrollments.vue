<template>
  <div>
    <PageHeader title="Enrollment Management" />
    <div class="surface-card surface-card__body">
      <div class="toolbar">
        <el-input
          v-model="filters.q"
          clearable
          placeholder="Search student, course or student number"
          @keyup.enter="search"
          @clear="search"
        >
          <template #prefix><el-icon><Search /></el-icon></template>
        </el-input>
        <el-select v-model="filters.status" clearable placeholder="All statuses" @change="search">
          <el-option label="Enrolled" value="enrolled" />
          <el-option label="Dropped" value="dropped" />
        </el-select>
        <el-button type="primary" @click="search">Search</el-button>
        <el-button @click="resetFilters">Reset</el-button>
      </div>
      <div class="table-wrap" v-loading="loading">
        <el-table :data="records" style="width: 100%">
          <el-table-column prop="student_username" label="Username" min-width="135" />
          <el-table-column prop="student_name" label="Student" min-width="160" />
          <el-table-column prop="course_code" label="Course code" width="125" />
          <el-table-column prop="course_title" label="Course" min-width="220" />
          <el-table-column prop="teacher_name" label="Teacher" min-width="145">
            <template #default="scope">{{ scope.row.teacher_name || 'Unassigned' }}</template>
          </el-table-column>
          <el-table-column label="Selected" min-width="160">
            <template #default="scope">{{ formatDateTime(scope.row.enrolled_at) }}</template>
          </el-table-column>
          <el-table-column label="Status" width="120">
            <template #default="scope">
              <el-tag :type="scope.row.status === 'enrolled' ? 'success' : 'info'" effect="light">
                {{ scope.row.status_name }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column label="Score" width="90">
            <template #default="scope">{{ scope.row.score ?? '—' }}</template>
          </el-table-column>
          <el-table-column label="Actions" width="110" fixed="right">
            <template #default="scope">
              <el-button link type="danger" @click="removeRecord(scope.row)">Delete</el-button>
            </template>
          </el-table-column>
        </el-table>
      </div>
      <div v-if="!loading && records.length === 0" class="empty-panel">No enrollment records found.</div>
      <PaginationBar
        :total="total"
        :page="page"
        :size="size"
        @update:page="changePage"
        @update:size="changeSize"
      />
    </div>
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Search } from '@element-plus/icons-vue'
import PageHeader from '../../components/PageHeader.vue'
import PaginationBar from '../../components/PaginationBar.vue'
import { deleteEnrollment, getEnrollments } from '../../api/admin'
import { formatDateTime } from '../../utils/date'

const filters = reactive({ q: '', status: '' })
const records = ref([])
const total = ref(0)
const page = ref(1)
const size = ref(10)
const loading = ref(false)

async function loadRecords() {
  loading.value = true
  try {
    const data = await getEnrollments({
      page: page.value,
      size: size.value,
      q: filters.q || undefined,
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
  loadRecords()
}

function resetFilters() {
  filters.q = ''
  filters.status = ''
  search()
}

function changePage(value) {
  page.value = value
  loadRecords()
}

function changeSize(value) {
  size.value = value
  page.value = 1
  loadRecords()
}

async function removeRecord(enrollment) {
  try {
    await ElMessageBox.confirm(
      `Delete the enrollment record for ${enrollment.student_name} in ${enrollment.course_code}?`,
      'Delete enrollment record',
      { confirmButtonText: 'Delete', cancelButtonText: 'Cancel', type: 'warning' },
    )
    await deleteEnrollment(enrollment.id)
    ElMessage.success('Enrollment record deleted.')
    await loadRecords()
  } catch (error) {
    if (error !== 'cancel' && error !== 'close') ElMessage.error(error.message)
  }
}

onMounted(loadRecords)
</script>
