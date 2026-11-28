<template>
  <div>
    <PageHeader title="Dashboard" />
    <div v-loading="loading">
      <div class="metric-grid">
        <div class="surface-card metric-card">
          <div class="metric-card__label">My courses</div>
          <div class="metric-card__value">{{ summary.course_count || 0 }}</div>
        </div>
        <div class="surface-card metric-card">
          <div class="metric-card__label">Enrolled students</div>
          <div class="metric-card__value">{{ summary.student_count || 0 }}</div>
        </div>
        <div class="surface-card metric-card">
          <div class="metric-card__label">Grades recorded</div>
          <div class="metric-card__value">{{ summary.graded_count || 0 }}</div>
        </div>
        <div class="surface-card metric-card">
          <div class="metric-card__label">Average score</div>
          <div class="metric-card__value">{{ summary.average_score ?? '—' }}</div>
        </div>
      </div>

      <div class="dashboard-chart-grid">
        <section class="surface-card dashboard-chart-card">
          <div class="dashboard-chart-card__heading">
            <h2 class="section-title">Active course capacity</h2>
            <span class="dashboard-chart-card__note">Enrolled and remaining seats</span>
          </div>
          <BaseEChart
            v-if="activeCourses.length"
            class="dashboard-chart"
            :option="courseCapacityOption"
            label="Enrolled students and remaining capacity by course"
          />
          <div v-else class="dashboard-chart-empty">No active courses.</div>
        </section>

        <section class="surface-card dashboard-chart-card">
          <div class="dashboard-chart-card__heading">
            <h2 class="section-title">Grade status</h2>
          </div>
          <BaseEChart
            v-if="hasEnrollments"
            class="dashboard-chart"
            :option="gradeDistributionOption"
            label="Grade status distribution"
          />
          <div v-else class="dashboard-chart-empty">No enrolled students.</div>
        </section>
      </div>

      <div class="surface-card surface-card__body">
        <div class="section-heading-row">
          <h2 class="section-title">Course overview</h2>
          <router-link to="/teacher/courses">
            <el-button text type="primary">Manage courses</el-button>
          </router-link>
        </div>
        <div class="table-wrap">
          <el-table :data="courses" style="width: 100%">
            <el-table-column prop="code" label="Code" width="120" />
            <el-table-column prop="title" label="Course" min-width="240" />
            <el-table-column prop="term" label="Term" min-width="140" />
            <el-table-column label="Students" width="120">
              <template #default="scope">
                {{ scope.row.enrolled_count }} / {{ scope.row.capacity }}
              </template>
            </el-table-column>
            <el-table-column label="Status" width="120">
              <template #default="scope">
                <el-tag :type="scope.row.status === 'active' ? 'success' : 'info'" effect="light">
                  {{ scope.row.status_name }}
                </el-tag>
              </template>
            </el-table-column>
          </el-table>
        </div>
        <div v-if="!loading && courses.length === 0" class="empty-panel">
          No courses assigned.
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { ElMessage } from 'element-plus'
import BaseEChart from '../../components/BaseEChart.vue'
import PageHeader from '../../components/PageHeader.vue'
import { getTeacherDashboard } from '../../api/teacher'

const loading = ref(true)
const summary = ref({})
const courses = ref([])

const activeCourses = computed(() =>
  courses.value.filter((course) => course.status === 'active'),
)

const hasEnrollments = computed(() => Number(summary.value.enrollment_count) > 0)

const courseCapacityOption = computed(() => ({
  color: ['#315fc8', '#dfe8fb'],
  tooltip: { trigger: 'axis', axisPointer: { type: 'shadow' } },
  legend: {
    bottom: 2,
    left: 'center',
    itemWidth: 10,
    itemHeight: 10,
    textStyle: { color: '#627087', fontSize: 12 },
  },
  grid: { top: 10, right: 24, bottom: 42, left: 20, containLabel: true },
  xAxis: {
    type: 'value',
    minInterval: 1,
    axisLabel: { color: '#7b8798' },
    splitLine: { lineStyle: { color: '#edf1f6' } },
  },
  yAxis: {
    type: 'category',
    inverse: true,
    data: activeCourses.value.map((course) => course.code),
    axisTick: { show: false },
    axisLine: { show: false },
    axisLabel: {
      color: '#526075',
      formatter: (value) => (value.length > 14 ? `${value.slice(0, 14)}…` : value),
    },
  },
  series: [
    {
      name: 'Enrolled',
      type: 'bar',
      stack: 'capacity',
      data: activeCourses.value.map((course) => Number(course.enrolled_count)),
      barMaxWidth: 22,
      itemStyle: { borderRadius: [4, 0, 0, 4] },
    },
    {
      name: 'Remaining seats',
      type: 'bar',
      stack: 'capacity',
      data: activeCourses.value.map((course) => Number(course.available_seats)),
      barMaxWidth: 22,
      itemStyle: { borderRadius: [0, 4, 4, 0] },
    },
  ],
}))

const gradeDistributionOption = computed(() => {
  const pendingCount = Math.max(
    Number(summary.value.enrollment_count || 0) - Number(summary.value.graded_count || 0),
    0,
  )

  return {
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
        name: 'Grades',
        type: 'pie',
        radius: ['53%', '76%'],
        center: ['50%', '45%'],
        avoidLabelOverlap: true,
        label: { show: false },
        itemStyle: { borderColor: '#ffffff', borderWidth: 3 },
        data: [
          { name: 'Passed', value: Number(summary.value.passed_count || 0) },
          { name: 'Failed', value: Number(summary.value.failed_count || 0) },
          { name: 'Pending', value: pendingCount },
        ].filter((item) => item.value > 0),
      },
    ],
  }
})

onMounted(async () => {
  try {
    const data = await getTeacherDashboard()
    summary.value = data.summary || {}
    courses.value = data.courses || []
  } catch (error) {
    ElMessage.error(error.message)
  } finally {
    loading.value = false
  }
})
</script>

<style scoped>
.section-heading-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
}
</style>
