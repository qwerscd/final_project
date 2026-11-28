<template>
  <div>
    <PageHeader title="Course Students">
      <el-button @click="router.push('/teacher/courses')">Back to courses</el-button>
    </PageHeader>
    <div v-if="course" class="course-context surface-card">
      <div>
        <span>{{ course.code }}</span>
        <strong>{{ course.title }}</strong>
      </div>
      <span>{{ course.term }}</span>
    </div>

    <div class="surface-card surface-card__body">
      <div class="toolbar">
        <el-input
          v-model="keyword"
          clearable
          placeholder="Search by student name or number"
          @keyup.enter="search"
          @clear="search"
        >
          <template #prefix><el-icon><Search /></el-icon></template>
        </el-input>
        <el-button type="primary" @click="search">Search</el-button>
      </div>
      <div class="table-wrap" v-loading="loading">
        <el-table :data="records" style="width: 100%">
          <el-table-column prop="student_no" label="Student no." width="130" />
          <el-table-column prop="nickname" label="Student" min-width="170" />
          <el-table-column prop="major" label="Major" min-width="170" />
          <el-table-column prop="email" label="Email" min-width="210" />
          <el-table-column label="Enrolled" min-width="155">
            <template #default="scope">{{ formatDateTime(scope.row.enrolled_at) }}</template>
          </el-table-column>
          <el-table-column label="Score" width="95">
            <template #default="scope">{{ scope.row.score ?? '—' }}</template>
          </el-table-column>
          <el-table-column label="Grade status" width="130">
            <template #default="scope">
              <el-tag :type="gradeTagType(scope.row.grade_status_name)" effect="light">
                {{ scope.row.grade_status_name }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column label="Actions" width="165" fixed="right">
            <template #default="scope">
              <el-button link type="primary" @click="openGrade(scope.row)">Grade</el-button>
              <el-button link type="primary" @click="openHistory(scope.row)">History</el-button>
            </template>
          </el-table-column>
        </el-table>
      </div>
      <div v-if="!loading && records.length === 0" class="empty-panel">No students enrolled.</div>
      <PaginationBar
        :total="total"
        :page="page"
        :size="size"
        @update:page="changePage"
        @update:size="changeSize"
      />
    </div>

    <el-dialog v-model="gradeVisible" :title="`Grade ${selectedStudent?.nickname || ''}`" width="500px">
      <el-form ref="gradeFormRef" :model="gradeForm" :rules="gradeRules" label-position="top">
        <el-form-item label="Score" prop="score">
          <el-input-number v-model="gradeForm.score" :min="0" :max="100" :precision="2" :step="0.5" />
        </el-form-item>
        <el-form-item label="Remarks">
          <el-input v-model="gradeForm.remarks" type="textarea" :rows="4" maxlength="500" show-word-limit />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="gradeVisible = false">Cancel</el-button>
        <el-button type="primary" :loading="savingGrade" @click="submitGrade">Save grade</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="historyVisible" :title="`Grade history · ${selectedStudent?.nickname || ''}`" width="680px">
      <div v-loading="historyLoading" class="table-wrap">
        <el-table :data="history" style="width: 100%">
          <el-table-column label="Previous score" width="130">
            <template #default="scope">{{ scope.row.previous_score ?? '—' }}</template>
          </el-table-column>
          <el-table-column label="New score" width="120">
            <template #default="scope">{{ scope.row.new_score ?? '—' }}</template>
          </el-table-column>
          <el-table-column prop="changed_by_name" label="Changed by" min-width="140" />
          <el-table-column label="Changed at" min-width="160">
            <template #default="scope">{{ formatDateTime(scope.row.changed_at) }}</template>
          </el-table-column>
          <el-table-column prop="new_remarks" label="Remarks" min-width="170" show-overflow-tooltip />
        </el-table>
      </div>
      <div v-if="!historyLoading && history.length === 0" class="empty-panel">No grade changes recorded.</div>
      <PaginationBar
        :total="historyTotal"
        :page="historyPage"
        :size="historySize"
        @update:page="changeHistoryPage"
        @update:size="changeHistorySize"
      />
    </el-dialog>
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { Search } from '@element-plus/icons-vue'
import PageHeader from '../../components/PageHeader.vue'
import PaginationBar from '../../components/PaginationBar.vue'
import {
  getCourseStudents,
  getGradeHistory,
  getTeacherCourse,
  saveGrade,
} from '../../api/teacher'
import { formatDateTime } from '../../utils/date'

const route = useRoute()
const router = useRouter()
const courseId = Number(route.params.courseId)
const course = ref(null)
const keyword = ref('')
const records = ref([])
const total = ref(0)
const page = ref(1)
const size = ref(10)
const loading = ref(false)
const selectedStudent = ref(null)
const gradeVisible = ref(false)
const gradeFormRef = ref()
const savingGrade = ref(false)
const gradeForm = reactive({ score: 0, remarks: '' })
const gradeRules = {
  score: [{ required: true, message: 'Enter a score.', trigger: 'change' }],
}
const historyVisible = ref(false)
const historyLoading = ref(false)
const history = ref([])
const historyTotal = ref(0)
const historyPage = ref(1)
const historySize = ref(10)

function gradeTagType(status) {
  if (status === 'Passed') return 'success'
  if (status === 'Failed') return 'danger'
  return 'info'
}

async function loadStudents() {
  loading.value = true
  try {
    const data = await getCourseStudents(courseId, {
      page: page.value,
      size: size.value,
      q: keyword.value || undefined,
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
  loadStudents()
}

function changePage(value) {
  page.value = value
  loadStudents()
}

function changeSize(value) {
  size.value = value
  page.value = 1
  loadStudents()
}

function openGrade(student) {
  selectedStudent.value = student
  gradeForm.score = student.score === null ? 0 : Number(student.score)
  gradeForm.remarks = student.remarks || ''
  gradeVisible.value = true
}

async function submitGrade() {
  const valid = await gradeFormRef.value.validate().catch(() => false)
  if (!valid || !selectedStudent.value) return
  savingGrade.value = true
  try {
    await saveGrade(courseId, selectedStudent.value.student_id, gradeForm)
    ElMessage.success('Grade saved.')
    gradeVisible.value = false
    await loadStudents()
  } catch (error) {
    ElMessage.error(error.message)
  } finally {
    savingGrade.value = false
  }
}

async function openHistory(student) {
  selectedStudent.value = student
  historyVisible.value = true
  historyPage.value = 1
  await loadHistory()
}

async function loadHistory() {
  if (!selectedStudent.value) return
  historyLoading.value = true
  try {
    const data = await getGradeHistory(courseId, selectedStudent.value.student_id, {
      page: historyPage.value,
      size: historySize.value,
    })
    history.value = data.records
    historyTotal.value = data.total
  } catch (error) {
    ElMessage.error(error.message)
  } finally {
    historyLoading.value = false
  }
}

function changeHistoryPage(value) {
  historyPage.value = value
  loadHistory()
}

function changeHistorySize(value) {
  historySize.value = value
  historyPage.value = 1
  loadHistory()
}

onMounted(async () => {
  try {
    course.value = await getTeacherCourse(courseId)
  } catch (error) {
    ElMessage.error(error.message)
    router.push('/teacher/courses')
    return
  }
  loadStudents()
})
</script>

<style scoped>
.course-context {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 14px;
  padding: 14px 18px;
  color: #778397;
  font-size: 12px;
}

.course-context div {
  display: flex;
  align-items: baseline;
  gap: 12px;
}

.course-context div span {
  color: #4872ae;
  font-weight: 700;
}

.course-context strong {
  color: #29384d;
  font-size: 14px;
}
</style>
