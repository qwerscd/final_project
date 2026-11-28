<template>
  <div class="student-page my-courses-page">
    <header class="student-page-heading">
      <div>
        <div class="student-page-heading__eyebrow">MY LEARNING</div>
        <h1>My courses</h1>
        <p>{{ total }} courses</p>
      </div>
      <router-link to="/student/courses">
        <el-button type="primary">Select another course</el-button>
      </router-link>
    </header>

    <section class="my-courses-toolbar">
      <el-input
        v-model="keyword"
        clearable
        placeholder="Search by course or instructor"
        @keyup.enter="search"
        @clear="search"
      >
        <template #prefix><el-icon><Search /></el-icon></template>
      </el-input>
      <el-button type="primary" plain @click="search">Search</el-button>
    </section>

    <div v-loading="loading" class="my-course-grid">
      <article v-for="course in records" :key="course.enrollment_id" class="my-course-card">
        <div class="my-course-card__header">
          <span class="my-course-card__icon"><el-icon><Reading /></el-icon></span>
          <div class="my-course-card__identity">
            <span class="course-code">{{ course.code }}</span>
            <span>{{ course.term }}</span>
          </div>
          <el-tag :type="gradeTagType(course.grade_status_name)" effect="light">
            {{ course.grade_status_name }}
          </el-tag>
        </div>

        <div class="my-course-card__body">
          <h2>{{ course.title }}</h2>
          <div class="my-course-card__instructor">
            <el-icon><User /></el-icon>
            <span>{{ course.teacher_name || 'Instructor not assigned' }}</span>
          </div>
          <div class="my-course-card__facts">
            <div><span>Credits</span><strong>{{ course.credits }}</strong></div>
            <div><span>Selected</span><strong>{{ formatDateTime(course.enrolled_at) }}</strong></div>
          </div>
        </div>

        <div class="my-course-card__result">
          <div class="my-course-card__score">
            <span>{{ hasScore(course.score) ? 'Course score' : 'Grade status' }}</span>
            <strong>{{ hasScore(course.score) ? course.score : 'Pending' }}</strong>
          </div>
          <el-progress
            :percentage="scorePercentage(course.score)"
            :show-text="false"
            :stroke-width="6"
            :color="scoreColor(course.score)"
          />
        </div>

        <div class="my-course-card__actions">
          <router-link v-if="hasScore(course.score)" to="/student/grades">
            <el-button text type="primary">View grade</el-button>
          </router-link>
          <el-button v-else text type="danger" @click="handleDrop(course)">
            Drop course
          </el-button>
        </div>
      </article>
    </div>

    <div v-if="!loading && records.length === 0" class="my-courses-empty">
      <span class="my-courses-empty__icon"><el-icon><Reading /></el-icon></span>
      <h2>{{ keyword ? 'No matching courses' : 'No courses selected yet' }}</h2>
      <p>{{ keyword ? 'Try another search term.' : 'Choose courses to build your study plan.' }}</p>
      <router-link v-if="!keyword" to="/student/courses">
        <el-button type="primary">Browse courses</el-button>
      </router-link>
      <el-button v-else @click="clearSearch">Clear search</el-button>
    </div>

    <PaginationBar
      v-if="total > 0"
      :total="total"
      :page="page"
      :size="size"
      @update:page="changePage"
      @update:size="changeSize"
    />
  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Reading, Search, User } from '@element-plus/icons-vue'
import PaginationBar from '../../components/PaginationBar.vue'
import { dropCourse, getMyCourses } from '../../api/student'
import { formatDateTime } from '../../utils/date'

const keyword = ref('')
const records = ref([])
const total = ref(0)
const page = ref(1)
const size = ref(9)
const loading = ref(false)

function hasScore(score) {
  return score !== null && score !== undefined
}

function scorePercentage(score) {
  if (!hasScore(score)) return 0
  return Math.min(100, Math.max(0, Number(score)))
}

function scoreColor(score) {
  if (!hasScore(score)) return '#dfe5ee'
  return Number(score) >= 60 ? '#218465' : '#c44e55'
}

function gradeTagType(status) {
  if (status === 'Passed') return 'success'
  if (status === 'Failed') return 'danger'
  return 'warning'
}

async function loadRecords() {
  loading.value = true
  try {
    const data = await getMyCourses({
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
  loadRecords()
}

function clearSearch() {
  keyword.value = ''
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

async function handleDrop(course) {
  try {
    await ElMessageBox.confirm(`Drop ${course.code} — ${course.title}?`, 'Confirm drop', {
      confirmButtonText: 'Drop course',
      cancelButtonText: 'Keep course',
      type: 'warning',
    })
    await dropCourse(course.course_id)
    ElMessage.success('Course dropped.')
    if (records.value.length === 1 && page.value > 1) {
      page.value -= 1
    }
    await loadRecords()
  } catch (error) {
    if (error !== 'cancel' && error !== 'close') ElMessage.error(error.message)
  }
}

onMounted(loadRecords)
</script>

<style scoped lang="scss">
.student-page-heading {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 18px;
  margin-bottom: 22px;
}

.student-page-heading__eyebrow {
  margin-bottom: 8px;
  color: #6982ad;
  font-size: 11px;
  font-weight: 700;
  letter-spacing: 0.12em;
}

.student-page-heading h1 {
  margin: 0;
  color: #1d2d45;
  font-size: 28px;
  font-weight: 720;
  letter-spacing: -0.035em;
}

.student-page-heading p {
  margin: 7px 0 0;
  color: #7e8ba0;
  font-size: 14px;
}

.my-courses-toolbar {
  display: flex;
  max-width: 570px;
  gap: 10px;
  margin-bottom: 20px;
}

.my-courses-toolbar .el-input {
  max-width: 420px;
}

.my-course-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  align-items: stretch;
  gap: 16px;
  min-height: 200px;
}

.my-course-card {
  display: flex;
  min-width: 0;
  flex-direction: column;
  border: 1px solid #e5eaf2;
  border-radius: 16px;
  padding: 19px;
  background: #ffffff;
  box-shadow: 0 4px 16px rgba(30, 55, 96, 0.035);
  transition: transform 160ms ease, box-shadow 160ms ease, border-color 160ms ease;
}

.my-course-card:hover {
  transform: translateY(-2px);
  border-color: #d0dcf2;
  box-shadow: 0 10px 25px rgba(30, 55, 96, 0.08);
}

.my-course-card__header {
  display: flex;
  align-items: center;
  gap: 11px;
}

.my-course-card__icon {
  display: grid;
  width: 44px;
  height: 44px;
  flex: 0 0 44px;
  place-items: center;
  border-radius: 13px;
  background: #edf2ff;
  color: #315fc8;
  font-size: 21px;
}

.my-course-card__identity {
  display: grid;
  min-width: 0;
  gap: 5px;
  color: #8692a3;
  font-size: 11px;
}

.my-course-card__header .el-tag {
  margin-left: auto;
}

.my-course-card__body {
  flex: 1;
  padding: 18px 0 14px;
}

.my-course-card__body h2 {
  margin: 0 0 9px;
  color: #24334a;
  font-size: 18px;
  font-weight: 700;
  line-height: 1.4;
}

.my-course-card__instructor {
  display: flex;
  align-items: center;
  gap: 6px;
  color: #738198;
  font-size: 13px;
}

.my-course-card__instructor .el-icon {
  color: #91a0b5;
  font-size: 15px;
}

.my-course-card__facts {
  display: grid;
  grid-template-columns: minmax(0, 1fr) minmax(0, 1.4fr);
  gap: 14px;
  margin-top: 17px;
  border-radius: 11px;
  padding: 13px;
  background: #f6f8fc;
}

.my-course-card__facts > div {
  display: grid;
  min-width: 0;
  gap: 5px;
}

.my-course-card__facts span,
.my-course-card__score span {
  color: #8995a6;
  font-size: 11px;
}

.my-course-card__facts strong {
  overflow: hidden;
  color: #4b5b72;
  font-size: 12px;
  font-weight: 600;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.my-course-card__result {
  margin-top: auto;
}

.my-course-card__score {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin: 3px 0 8px;
}

.my-course-card__score strong {
  color: #2b3c54;
  font-size: 16px;
  font-weight: 700;
}

.my-course-card :deep(.el-progress-bar__outer) {
  background: #edf1f7;
}

.my-course-card__actions {
  display: flex;
  justify-content: flex-end;
  margin-top: 13px;
  padding-top: 11px;
  border-top: 1px solid #eef1f5;
}

.my-course-card__actions .el-button {
  margin: 0;
}

.my-courses-empty {
  display: grid;
  min-height: 320px;
  justify-items: center;
  align-content: center;
  border: 1px dashed #d9e0eb;
  border-radius: 16px;
  background: #fbfcfe;
  text-align: center;
}

.my-courses-empty__icon {
  display: grid;
  width: 54px;
  height: 54px;
  place-items: center;
  border-radius: 16px;
  background: #edf2ff;
  color: #315fc8;
  font-size: 23px;
}

.my-courses-empty h2 {
  margin: 16px 0 6px;
  color: #293950;
  font-size: 17px;
}

.my-courses-empty p {
  margin: 0 0 16px;
  color: #8692a3;
  font-size: 13px;
}

@media (max-width: 760px) {
  .student-page-heading {
    align-items: flex-start;
    flex-direction: column;
  }

  .my-course-grid {
    grid-template-columns: 1fr;
  }

  .my-courses-toolbar .el-input {
    min-width: 0;
  }
}
</style>
