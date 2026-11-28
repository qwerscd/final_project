<template>
  <div class="student-page grades-page">
    <header class="student-page-heading">
      <div>
        <div class="student-page-heading__eyebrow">ACADEMIC RESULTS</div>
        <h1>Grades</h1>
        <p>Review your results by course</p>
      </div>
      <router-link to="/student/my-courses">
        <el-button>My courses</el-button>
      </router-link>
    </header>

    <section class="grade-overview-grid">
      <article class="grade-overview-card grade-overview-card--average">
        <span>Average score</span>
        <strong>{{ summary.average_score ?? '—' }}</strong>
        <small>Across selected courses</small>
      </article>
      <article class="grade-overview-card">
        <span>Passed courses</span>
        <strong>{{ gradeDistribution.passed_count || 0 }}</strong>
        <small>Score of 60 or above</small>
      </article>
      <article class="grade-overview-card">
        <span>Pending grades</span>
        <strong>{{ gradeDistribution.pending_count || 0 }}</strong>
        <small>Waiting for an instructor</small>
      </article>
    </section>

    <section class="grades-toolbar">
      <div>
        <h2>Course results</h2>
        <span>{{ total }} records</span>
      </div>
      <div class="grades-toolbar__search">
        <el-input
          v-model="keyword"
          clearable
          placeholder="Search by course name or code"
          @keyup.enter="search"
          @clear="search"
        >
          <template #prefix><el-icon><Search /></el-icon></template>
        </el-input>
        <el-button type="primary" plain @click="search">Search</el-button>
      </div>
    </section>

    <div v-loading="loading" class="grade-list">
      <article v-for="grade in records" :key="grade.course_id" class="grade-card">
        <div class="grade-card__main">
          <div class="grade-card__identity">
            <span class="course-code">{{ grade.code }}</span>
            <span>{{ grade.term }}</span>
          </div>
          <h3>{{ grade.title }}</h3>
          <div class="grade-card__facts">
            <span>{{ grade.credits }} credits</span>
            <span v-if="grade.updated_at">Updated {{ formatDateTime(grade.updated_at) }}</span>
          </div>
          <p v-if="grade.remarks" class="grade-card__remarks">{{ grade.remarks }}</p>
        </div>

        <div class="grade-card__result">
          <el-tag :type="gradeTagType(grade.grade_status_name)" effect="light">
            {{ grade.grade_status_name }}
          </el-tag>
          <div class="grade-card__score">
            <strong>{{ hasScore(grade.score) ? grade.score : '—' }}</strong>
            <span>{{ hasScore(grade.score) ? 'Score' : 'Not graded' }}</span>
          </div>
          <el-progress
            :percentage="scorePercentage(grade.score)"
            :show-text="false"
            :stroke-width="7"
            :color="scoreColor(grade.score)"
          />
          <div class="grade-card__letter">
            Letter grade <strong>{{ grade.letter_grade || '—' }}</strong>
          </div>
        </div>
      </article>
    </div>

    <div v-if="!loading && records.length === 0" class="grades-empty">
      <span class="grades-empty__icon"><el-icon><Document /></el-icon></span>
      <h2>{{ keyword ? 'No matching results' : 'No grades to show yet' }}</h2>
      <p>{{ keyword ? 'Try another course name or code.' : 'Your course results will appear here.' }}</p>
      <router-link v-if="!keyword" to="/student/my-courses">
        <el-button type="primary">View my courses</el-button>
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
import { ElMessage } from 'element-plus'
import { Document, Search } from '@element-plus/icons-vue'
import PaginationBar from '../../components/PaginationBar.vue'
import { getStudentDashboard, getGrades } from '../../api/student'
import { formatDateTime } from '../../utils/date'

const keyword = ref('')
const records = ref([])
const total = ref(0)
const page = ref(1)
const size = ref(9)
const loading = ref(false)
const summary = ref({})
const gradeDistribution = ref({})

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
    const data = await getGrades({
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

async function loadOverview() {
  try {
    const data = await getStudentDashboard()
    summary.value = data.summary || {}
    gradeDistribution.value = data.gradeDistribution || {}
  } catch (error) {
    ElMessage.error(error.message)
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

onMounted(() => {
  loadRecords()
  loadOverview()
})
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

.grade-overview-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 14px;
  margin-bottom: 28px;
}

.grade-overview-card {
  display: grid;
  min-height: 124px;
  align-content: center;
  gap: 7px;
  border: 1px solid #e5eaf2;
  border-radius: 14px;
  padding: 17px 19px;
  background: #ffffff;
}

.grade-overview-card--average {
  border-color: #d7e2f8;
  background: #eef3ff;
}

.grade-overview-card > span {
  color: #728097;
  font-size: 12px;
}

.grade-overview-card strong {
  color: #23334b;
  font-size: 27px;
  font-weight: 750;
  letter-spacing: -0.03em;
}

.grade-overview-card small {
  color: #8a96a8;
  font-size: 11px;
}

.grades-toolbar {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 18px;
  margin-bottom: 14px;
}

.grades-toolbar > div:first-child {
  display: grid;
  gap: 5px;
}

.grades-toolbar h2 {
  margin: 0;
  color: #27364b;
  font-size: 17px;
  font-weight: 700;
}

.grades-toolbar > div:first-child > span {
  color: #8995a6;
  font-size: 12px;
}

.grades-toolbar__search {
  display: flex;
  width: min(100%, 430px);
  gap: 9px;
}

.grade-list {
  display: grid;
  gap: 13px;
  min-height: 180px;
}

.grade-card {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 190px;
  gap: 24px;
  border: 1px solid #e5eaf2;
  border-radius: 15px;
  padding: 19px 21px;
  background: #ffffff;
  box-shadow: 0 4px 16px rgba(30, 55, 96, 0.035);
  transition: border-color 140ms ease, box-shadow 140ms ease;
}

.grade-card:hover {
  border-color: #d0dcf2;
  box-shadow: 0 8px 22px rgba(30, 55, 96, 0.07);
}

.grade-card__identity {
  display: flex;
  align-items: center;
  gap: 10px;
  color: #8490a2;
  font-size: 12px;
}

.course-code {
  color: #4b6caa;
  font-size: 11px;
  font-weight: 700;
  letter-spacing: 0.06em;
}

.grade-card__main h3 {
  margin: 9px 0 8px;
  color: #26364d;
  font-size: 17px;
  font-weight: 700;
}

.grade-card__facts {
  display: flex;
  flex-wrap: wrap;
  gap: 8px 16px;
  color: #8793a4;
  font-size: 12px;
}

.grade-card__remarks {
  margin: 12px 0 0;
  border-left: 2px solid #d6e1f7;
  padding-left: 10px;
  color: #6e7b90;
  font-size: 12px;
  line-height: 1.6;
}

.grade-card__result {
  display: grid;
  align-content: center;
  gap: 9px;
  border-left: 1px solid #edf0f5;
  padding-left: 20px;
}

.grade-card__result .el-tag {
  justify-self: start;
}

.grade-card__score {
  display: flex;
  align-items: baseline;
  gap: 8px;
}

.grade-card__score strong {
  color: #26364d;
  font-size: 28px;
  font-weight: 750;
  line-height: 1;
}

.grade-card__score span {
  color: #8793a4;
  font-size: 11px;
}

.grade-card :deep(.el-progress-bar__outer) {
  background: #edf1f7;
}

.grade-card__letter {
  display: flex;
  justify-content: space-between;
  color: #8995a6;
  font-size: 11px;
}

.grade-card__letter strong {
  color: #51617a;
  font-weight: 650;
}

.grades-empty {
  display: grid;
  min-height: 300px;
  justify-items: center;
  align-content: center;
  border: 1px dashed #d9e0eb;
  border-radius: 16px;
  background: #fbfcfe;
  text-align: center;
}

.grades-empty__icon {
  display: grid;
  width: 54px;
  height: 54px;
  place-items: center;
  border-radius: 16px;
  background: #edf2ff;
  color: #315fc8;
  font-size: 23px;
}

.grades-empty h2 {
  margin: 16px 0 6px;
  color: #293950;
  font-size: 17px;
}

.grades-empty p {
  margin: 0 0 16px;
  color: #8692a3;
  font-size: 13px;
}

@media (max-width: 760px) {
  .student-page-heading,
  .grades-toolbar {
    align-items: flex-start;
    flex-direction: column;
  }

  .grade-overview-grid {
    grid-template-columns: 1fr;
    gap: 10px;
    margin-bottom: 23px;
  }

  .grade-overview-card {
    min-height: 102px;
  }

  .grades-toolbar__search {
    width: 100%;
  }

  .grade-card {
    grid-template-columns: 1fr;
    gap: 15px;
    padding: 17px;
  }

  .grade-card__result {
    grid-template-columns: auto 1fr;
    align-items: center;
    gap: 10px 14px;
    border-top: 1px solid #edf0f5;
    border-left: 0;
    padding: 15px 0 0;
  }

  .grade-card__result .el-tag {
    grid-column: 1 / -1;
  }

  .grade-card__score {
    grid-column: 1 / -1;
  }

  .grade-card__result .el-progress,
  .grade-card__letter {
    grid-column: 1 / -1;
  }
}
</style>
