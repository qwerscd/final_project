<template>
  <div class="student-dashboard">
    <section class="student-welcome surface-card">
      <div>
        <div class="student-welcome__eyebrow">Your learning space</div>
        <h1>{{ greeting }}, {{ studentName }}</h1>
      </div>
    </section>

    <div v-loading="loading">
      <section class="student-entry-section">
        <div class="student-section-heading">
          <h2>Study shortcuts</h2>
          <span>Choose where to go next</span>
        </div>
        <div class="student-entry-grid">
          <router-link
            class="student-entry-card student-entry-card--featured"
            to="/student/courses"
          >
            <span class="student-entry-card__icon"><el-icon><Reading /></el-icon></span>
            <span class="student-entry-card__content">
              <strong>Course selection</strong>
              <small>Browse and add courses</small>
            </span>
            <el-icon class="student-entry-card__arrow"><ArrowRight /></el-icon>
          </router-link>

          <router-link class="student-entry-card" to="/student/my-courses">
            <span class="student-entry-card__icon"><el-icon><Collection /></el-icon></span>
            <span class="student-entry-card__content">
              <strong>My courses</strong>
              <small>{{ summary.selected_courses || 0 }} selected</small>
            </span>
            <el-icon class="student-entry-card__arrow"><ArrowRight /></el-icon>
          </router-link>

          <router-link class="student-entry-card" to="/student/grades">
            <span class="student-entry-card__icon"><el-icon><Document /></el-icon></span>
            <span class="student-entry-card__content">
              <strong>Grades</strong>
              <small>{{ summary.graded_courses || 0 }} results · average {{ summary.average_score ?? '—' }}</small>
            </span>
            <el-icon class="student-entry-card__arrow"><ArrowRight /></el-icon>
          </router-link>
        </div>
      </section>

      <div class="dashboard-chart-grid">
        <section class="surface-card dashboard-chart-card">
          <div class="dashboard-chart-card__heading">
            <h2 class="section-title">Score by course</h2>
            <span class="dashboard-chart-card__note">Latest 8 graded courses</span>
          </div>
          <BaseEChart
            v-if="courseScores.length"
            class="dashboard-chart"
            :option="courseScoresOption"
            label="Scores by course"
          />
          <div v-else class="dashboard-chart-empty">No grades recorded yet.</div>
        </section>

        <section class="surface-card dashboard-chart-card">
          <div class="dashboard-chart-card__heading">
            <h2 class="section-title">Grade status</h2>
          </div>
          <BaseEChart
            v-if="hasGrades"
            class="dashboard-chart"
            :option="gradeDistributionOption"
            label="Course grade status distribution"
          />
          <div v-else class="dashboard-chart-empty">No selected courses yet.</div>
        </section>
      </div>

      <section class="student-course-section">
        <div class="student-course-section__heading">
          <h2 class="section-title">Recent courses</h2>
          <router-link to="/student/my-courses">View all</router-link>
        </div>

        <div v-if="recentCourses.length" class="student-course-grid">
          <article
            v-for="course in recentCourses"
            :key="course.id"
            class="surface-card student-course-card"
          >
            <div class="student-course-card__topline">
              <span class="student-course-card__code">{{ course.code }}</span>
              <el-tag :type="gradeTagType(course.grade_status_name)" effect="light">
                {{ course.grade_status_name }}
              </el-tag>
            </div>
            <h3>{{ course.title }}</h3>
            <div class="student-course-card__details">
              <span>{{ course.teacher_name || 'Instructor not assigned' }}</span>
              <span>{{ course.term }}</span>
            </div>
            <div class="student-course-card__score">
              <span>{{ hasScore(course.score) ? 'Course score' : 'Awaiting grade' }}</span>
              <strong>{{ hasScore(course.score) ? course.score : '—' }}</strong>
            </div>
            <el-progress
              :percentage="scorePercentage(course.score)"
              :show-text="false"
              :stroke-width="6"
              :color="scoreColor(course.score)"
            />
          </article>
        </div>
        <div v-else class="surface-card student-course-empty">
          <p>No courses selected yet.</p>
          <router-link to="/student/courses">
            <el-button type="primary">Browse courses</el-button>
          </router-link>
        </div>
      </section>
    </div>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { ArrowRight, Collection, Document, Reading } from '@element-plus/icons-vue'
import BaseEChart from '../../components/BaseEChart.vue'
import { getStudentDashboard } from '../../api/student'
import { useAuthStore } from '../../stores/auth'

const auth = useAuthStore()
const loading = ref(true)
const summary = ref({})
const gradeDistribution = ref({})
const courseScores = ref([])
const recentCourses = ref([])

const studentName = computed(() =>
  auth.user?.nickname || auth.user?.username || 'Student',
)

const greeting = computed(() => {
  const hour = new Date().getHours()
  if (hour < 12) return 'Good morning'
  if (hour < 18) return 'Good afternoon'
  return 'Good evening'
})

const hasGrades = computed(() =>
  ['pending_count', 'passed_count', 'failed_count'].some(
    (key) => Number(gradeDistribution.value[key]) > 0,
  ),
)

const courseScoresOption = computed(() => ({
  color: ['#315fc8'],
  tooltip: { trigger: 'axis', axisPointer: { type: 'shadow' } },
  grid: { top: 24, right: 18, bottom: 52, left: 32, containLabel: true },
  xAxis: {
    type: 'category',
    data: courseScores.value.map((item) => item.code),
    axisTick: { show: false },
    axisLine: { lineStyle: { color: '#dfe5ee' } },
    axisLabel: {
      color: '#627087',
      interval: 0,
      rotate: courseScores.value.length > 5 ? 24 : 0,
      formatter: (value) => (value.length > 12 ? `${value.slice(0, 12)}…` : value),
    },
  },
  yAxis: {
    type: 'value',
    min: 0,
    max: 100,
    interval: 25,
    axisLabel: { color: '#7b8798' },
    splitLine: { lineStyle: { color: '#edf1f6' } },
  },
  series: [
    {
      name: 'Score',
      type: 'bar',
      data: courseScores.value.map((item) => Number(item.score)),
      barMaxWidth: 32,
      itemStyle: { borderRadius: [5, 5, 0, 0] },
      label: { show: true, position: 'top', color: '#526075', fontSize: 11 },
    },
  ],
}))

const gradeDistributionOption = computed(() => ({
  color: ['#218465', '#c44e55', '#b7791f'],
  tooltip: { trigger: 'item', formatter: '{b}: {c} ({d}%)' },
  legend: {
    bottom: 4,
    left: 'center',
    itemWidth: 10,
    itemHeight: 10,
    textStyle: { color: '#627087', fontSize: 12 },
  },
  series: [
    {
      name: 'Courses',
      type: 'pie',
      radius: ['53%', '76%'],
      center: ['50%', '45%'],
      avoidLabelOverlap: true,
      label: { show: false },
      itemStyle: { borderColor: '#ffffff', borderWidth: 3 },
      data: [
        { name: 'Passed', value: Number(gradeDistribution.value.passed_count || 0) },
        { name: 'Failed', value: Number(gradeDistribution.value.failed_count || 0) },
        { name: 'Pending', value: Number(gradeDistribution.value.pending_count || 0) },
      ].filter((item) => item.value > 0),
    },
  ],
}))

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

onMounted(async () => {
  try {
    const data = await getStudentDashboard()
    summary.value = data.summary || {}
    gradeDistribution.value = data.gradeDistribution || {}
    courseScores.value = data.courseScores || []
    recentCourses.value = data.recentCourses || []
  } catch (error) {
    ElMessage.error(error.message)
  } finally {
    loading.value = false
  }
})
</script>

<style scoped>
.student-entry-section {
  margin-bottom: 22px;
}

.student-section-heading {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 12px;
}

.student-section-heading h2 {
  margin: 0;
  color: #253247;
  font-size: 16px;
  font-weight: 700;
}

.student-section-heading > span {
  color: #8995a6;
  font-size: 12px;
}

.student-entry-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 14px;
}

.student-entry-card {
  display: flex;
  min-height: 106px;
  align-items: center;
  gap: 13px;
  border: 1px solid #e5eaf2;
  border-radius: 14px;
  padding: 18px;
  background: #ffffff;
  box-shadow: 0 4px 16px rgba(30, 55, 96, 0.035);
  transition: transform 160ms ease, box-shadow 160ms ease, border-color 160ms ease;
}

.student-entry-card:hover {
  transform: translateY(-2px);
  border-color: #c8d7f3;
  box-shadow: 0 9px 24px rgba(30, 55, 96, 0.09);
}

.student-entry-card--featured {
  border-color: #315fc8;
  background: #315fc8;
  color: #ffffff;
}

.student-entry-card--featured:hover {
  border-color: #244b9f;
  background: #244b9f;
}

.student-entry-card__icon {
  display: grid;
  width: 46px;
  height: 46px;
  flex: 0 0 46px;
  place-items: center;
  border-radius: 13px;
  background: #edf2ff;
  color: #315fc8;
  font-size: 22px;
}

.student-entry-card--featured .student-entry-card__icon {
  background: rgba(255, 255, 255, 0.16);
  color: #ffffff;
}

.student-entry-card__content {
  display: grid;
  min-width: 0;
  gap: 6px;
}

.student-entry-card__content strong {
  color: #27364c;
  font-size: 15px;
  font-weight: 700;
}

.student-entry-card--featured .student-entry-card__content strong {
  color: #ffffff;
}

.student-entry-card__content small {
  overflow: hidden;
  color: #7d899c;
  font-size: 12px;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.student-entry-card--featured .student-entry-card__content small {
  color: #e5edff;
}

.student-entry-card__arrow {
  flex: 0 0 auto;
  margin-left: auto;
  color: #9aa6b8;
  font-size: 16px;
}

.student-entry-card--featured .student-entry-card__arrow {
  color: #ffffff;
}

.student-welcome {
  display: flex;
  min-height: 112px;
  align-items: center;
  justify-content: space-between;
  gap: 20px;
  margin-bottom: 20px;
  border-color: #dbe5fb;
  padding: 20px 24px;
  background: #edf3ff;
}

.student-welcome__eyebrow {
  margin-bottom: 8px;
  color: #60769f;
  font-size: 11px;
  font-weight: 650;
  letter-spacing: 0.1em;
  text-transform: uppercase;
}

.student-welcome h1 {
  margin: 0;
  color: #1d2d45;
  font-size: 24px;
  font-weight: 700;
  letter-spacing: -0.025em;
}

.student-course-section {
  margin-top: 2px;
}

.student-course-section__heading {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 14px;
}

.student-course-section__heading .section-title {
  margin: 0;
}

.student-course-section__heading a {
  color: #315fc8;
  font-size: 13px;
  font-weight: 600;
}

.student-course-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 14px;
}

.student-course-card {
  min-width: 0;
  padding: 18px;
}

.student-course-card__topline,
.student-course-card__score {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
}

.student-course-card__code {
  color: #718097;
  font-size: 12px;
  font-weight: 650;
  letter-spacing: 0.04em;
}

.student-course-card h3 {
  overflow: hidden;
  margin: 14px 0 9px;
  color: #24334a;
  font-size: 16px;
  font-weight: 650;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.student-course-card__details {
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  gap: 8px;
  color: #7d899b;
  font-size: 12px;
}

.student-course-card__score {
  margin: 20px 0 9px;
  color: #748198;
  font-size: 12px;
}

.student-course-card__score strong {
  color: #24334a;
  font-size: 18px;
  font-weight: 700;
}

.student-course-card :deep(.el-progress-bar__outer) {
  background: #eef1f6;
}

.student-course-empty {
  display: grid;
  min-height: 180px;
  place-content: center;
  justify-items: center;
  gap: 8px;
  padding: 22px;
}

.student-course-empty p {
  margin: 0 0 6px;
  color: #778397;
}

@media (max-width: 700px) {
  .student-entry-grid {
    grid-template-columns: 1fr;
    gap: 10px;
  }

  .student-entry-card {
    min-height: 84px;
    padding: 14px;
  }

  .student-welcome {
    align-items: flex-start;
    flex-direction: column;
    padding: 18px;
  }

  .student-welcome h1 {
    font-size: 21px;
  }

  .student-course-grid {
    grid-template-columns: 1fr;
  }
}
</style>
