<template>
  <div>
    <PageHeader title="Course Management">
      <el-button type="primary" @click="openCreate">
        <el-icon><Plus /></el-icon>
        Create course
      </el-button>
    </PageHeader>
    <div class="surface-card surface-card__body">
      <div class="toolbar">
        <el-input
          v-model="filters.q"
          clearable
          placeholder="Search course or teacher"
          @keyup.enter="search"
          @clear="search"
        >
          <template #prefix><el-icon><Search /></el-icon></template>
        </el-input>
        <el-input v-model="filters.term" clearable placeholder="Term" @keyup.enter="search" @clear="search" />
        <el-select v-model="filters.teacherId" clearable filterable placeholder="All teachers" @change="search">
          <el-option v-for="teacher in teachers" :key="teacher.id" :label="teacher.nickname" :value="teacher.id" />
        </el-select>
        <el-select v-model="filters.status" clearable placeholder="All statuses" @change="search">
          <el-option label="Active" value="active" />
          <el-option label="Inactive" value="inactive" />
        </el-select>
        <el-button type="primary" @click="search">Search</el-button>
        <el-button @click="resetFilters">Reset</el-button>
      </div>
      <div class="table-wrap" v-loading="loading">
        <el-table :data="records" style="width: 100%">
          <el-table-column prop="code" label="Code" width="110" />
          <el-table-column prop="title" label="Course" min-width="220" />
          <el-table-column prop="category_name" label="Category" min-width="130" />
          <el-table-column prop="teacher_name" label="Teacher" min-width="145">
            <template #default="scope">{{ scope.row.teacher_name || 'Unassigned' }}</template>
          </el-table-column>
          <el-table-column prop="term" label="Term" min-width="120" />
          <el-table-column prop="credits" label="Credits" width="85" />
          <el-table-column label="Students" width="110">
            <template #default="scope">{{ scope.row.enrolled_count }} / {{ scope.row.capacity }}</template>
          </el-table-column>
          <el-table-column label="Status" width="105">
            <template #default="scope">
              <el-tag :type="scope.row.status === 'active' ? 'success' : 'info'" effect="light">
                {{ scope.row.status_name }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column label="Actions" width="205" fixed="right">
            <template #default="scope">
              <el-button link type="primary" @click="openEdit(scope.row.id)">Edit</el-button>
              <el-button link type="primary" @click="openAssign(scope.row)">Assign</el-button>
              <el-button link type="danger" @click="removeCourse(scope.row)">Delete</el-button>
            </template>
          </el-table-column>
        </el-table>
      </div>
      <div v-if="!loading && records.length === 0" class="empty-panel">No courses found.</div>
      <PaginationBar
        :total="total"
        :page="page"
        :size="size"
        @update:page="changePage"
        @update:size="changeSize"
      />
    </div>

    <el-dialog v-model="dialogVisible" :title="editingId ? 'Edit course' : 'Create course'" width="780px">
      <el-form ref="formRef" :model="form" :rules="rules" label-position="top">
        <div class="form-grid">
          <el-form-item label="Course code" prop="code">
            <el-input v-model="form.code" maxlength="40" />
          </el-form-item>
          <el-form-item label="Course title" prop="title">
            <el-input v-model="form.title" maxlength="180" />
          </el-form-item>
          <el-form-item label="Category">
            <el-select v-model="form.categoryId" clearable style="width: 100%">
              <el-option v-for="category in categories" :key="category.id" :label="category.name" :value="category.id" />
            </el-select>
          </el-form-item>
          <el-form-item label="Teacher">
            <el-select v-model="form.teacherId" clearable filterable style="width: 100%">
              <el-option v-for="teacher in teachers" :key="teacher.id" :label="teacher.nickname" :value="teacher.id" />
            </el-select>
          </el-form-item>
          <el-form-item label="Term" prop="term">
            <el-input v-model="form.term" maxlength="40" />
          </el-form-item>
          <el-form-item label="Credits">
            <el-input-number v-model="form.credits" :min="0.5" :max="99" :step="0.5" :precision="1" />
          </el-form-item>
          <el-form-item label="Capacity">
            <el-input-number v-model="form.capacity" :min="1" :max="10000" />
          </el-form-item>
          <el-form-item label="Status">
            <el-select v-model="form.status" style="width: 100%">
              <el-option label="Active" value="active" />
              <el-option label="Inactive" value="inactive" />
            </el-select>
          </el-form-item>
          <el-form-item label="Description" class="form-span-2">
            <el-input v-model="form.description" type="textarea" :rows="3" maxlength="4000" show-word-limit />
          </el-form-item>
          <el-form-item label="Schedule" class="form-span-2">
            <div class="schedule-editor">
              <div v-for="(item, index) in form.schedule" :key="index" class="schedule-row">
                <el-select v-model="item.weekday">
                  <el-option v-for="(day, dayIndex) in weekdays" :key="dayIndex" :label="day" :value="dayIndex + 1" />
                </el-select>
                <el-time-picker v-model="item.startTime" format="HH:mm" value-format="HH:mm:ss" placeholder="Start" />
                <el-time-picker v-model="item.endTime" format="HH:mm" value-format="HH:mm:ss" placeholder="End" />
                <el-input v-model="item.room" placeholder="Room" maxlength="120" />
                <el-button text type="danger" @click="removeSchedule(index)">Remove</el-button>
              </div>
              <el-button text type="primary" @click="addSchedule">Add schedule</el-button>
            </div>
          </el-form-item>
        </div>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">Cancel</el-button>
        <el-button type="primary" :loading="saving" @click="saveCourse">Save</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="assignVisible" title="Assign teacher" width="430px">
      <el-form label-position="top">
        <el-form-item label="Teacher">
          <el-select v-model="assignedTeacherId" clearable filterable placeholder="Select a teacher" style="width: 100%">
            <el-option v-for="teacher in teachers" :key="teacher.id" :label="teacher.nickname" :value="teacher.id" />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="assignVisible = false">Cancel</el-button>
        <el-button type="primary" :loading="assigning" @click="saveAssignment">Save assignment</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Plus, Search } from '@element-plus/icons-vue'
import PageHeader from '../../components/PageHeader.vue'
import PaginationBar from '../../components/PaginationBar.vue'
import {
  assignTeacher,
  createAdminCourse,
  deleteAdminCourse,
  getAdminCourse,
  getAdminCourses,
  getCourseOptions,
  updateAdminCourse,
} from '../../api/admin'

const weekdays = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
const filters = reactive({ q: '', term: '', teacherId: '', status: '' })
const records = ref([])
const categories = ref([])
const teachers = ref([])
const total = ref(0)
const page = ref(1)
const size = ref(10)
const loading = ref(false)
const saving = ref(false)
const dialogVisible = ref(false)
const editingId = ref(null)
const formRef = ref()
const form = reactive(emptyForm())
const rules = {
  code: [{ required: true, message: 'Enter a course code.', trigger: 'blur' }],
  title: [{ required: true, message: 'Enter a course title.', trigger: 'blur' }],
  term: [{ required: true, message: 'Enter a term.', trigger: 'blur' }],
}
const assignVisible = ref(false)
const assigning = ref(false)
const assignedCourse = ref(null)
const assignedTeacherId = ref('')

function emptyForm() {
  return {
    code: '',
    title: '',
    description: '',
    categoryId: '',
    teacherId: '',
    credits: 1,
    capacity: 40,
    term: '',
    status: 'active',
    schedule: [],
  }
}

async function loadCourses() {
  loading.value = true
  try {
    const data = await getAdminCourses({
      page: page.value,
      size: size.value,
      q: filters.q || undefined,
      term: filters.term || undefined,
      teacherId: filters.teacherId || undefined,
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
  loadCourses()
}

function resetFilters() {
  filters.q = ''
  filters.term = ''
  filters.teacherId = ''
  filters.status = ''
  search()
}

function changePage(value) {
  page.value = value
  loadCourses()
}

function changeSize(value) {
  size.value = value
  page.value = 1
  loadCourses()
}

function resetForm() {
  Object.assign(form, emptyForm())
  form.schedule = []
}

function openCreate() {
  editingId.value = null
  resetForm()
  dialogVisible.value = true
}

async function openEdit(courseId) {
  editingId.value = courseId
  resetForm()
  dialogVisible.value = true
  try {
    const course = await getAdminCourse(courseId)
    Object.assign(form, {
      code: course.code,
      title: course.title,
      description: course.description || '',
      categoryId: course.category_id || '',
      teacherId: course.teacher_id || '',
      credits: Number(course.credits),
      capacity: course.capacity,
      term: course.term,
      status: course.status,
      schedule: (course.schedule || []).map((item) => ({ ...item })),
    })
  } catch (error) {
    dialogVisible.value = false
    ElMessage.error(error.message)
  }
}

function addSchedule() {
  form.schedule.push({ weekday: 1, startTime: '', endTime: '', room: '' })
}

function removeSchedule(index) {
  form.schedule.splice(index, 1)
}

async function saveCourse() {
  const valid = await formRef.value.validate().catch(() => false)
  if (!valid) return
  saving.value = true
  try {
    if (editingId.value) {
      await updateAdminCourse(editingId.value, form)
      ElMessage.success('Course updated.')
    } else {
      await createAdminCourse(form)
      ElMessage.success('Course created.')
    }
    dialogVisible.value = false
    await loadCourses()
  } catch (error) {
    ElMessage.error(error.message)
  } finally {
    saving.value = false
  }
}

function openAssign(course) {
  assignedCourse.value = course
  assignedTeacherId.value = course.teacher_id || ''
  assignVisible.value = true
}

async function saveAssignment() {
  assigning.value = true
  try {
    await assignTeacher(assignedCourse.value.id, assignedTeacherId.value || null)
    ElMessage.success('Teacher assignment updated.')
    assignVisible.value = false
    await loadCourses()
  } catch (error) {
    ElMessage.error(error.message)
  } finally {
    assigning.value = false
  }
}

async function removeCourse(course) {
  try {
    await ElMessageBox.confirm(`Delete ${course.code} — ${course.title}?`, 'Delete course', {
      confirmButtonText: 'Delete',
      cancelButtonText: 'Cancel',
      type: 'warning',
    })
    await deleteAdminCourse(course.id)
    ElMessage.success('Course deleted.')
    await loadCourses()
  } catch (error) {
    if (error !== 'cancel' && error !== 'close') ElMessage.error(error.message)
  }
}

onMounted(async () => {
  try {
    const options = await getCourseOptions()
    categories.value = options.categories
    teachers.value = options.teachers
  } catch (error) {
    ElMessage.error(error.message)
  }
  loadCourses()
})
</script>
