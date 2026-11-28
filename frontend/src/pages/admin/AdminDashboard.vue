<template>
  <div>
    <PageHeader title="Dashboard" />
    <div v-loading="loading">
      <div class="metric-grid">
        <div class="surface-card metric-card">
          <div class="metric-card__label">Active students</div>
          <div class="metric-card__value">{{ counts.student_count || 0 }}</div>
        </div>
        <div class="surface-card metric-card">
          <div class="metric-card__label">Active teachers</div>
          <div class="metric-card__value">{{ counts.teacher_count || 0 }}</div>
        </div>
        <div class="surface-card metric-card">
          <div class="metric-card__label">Courses</div>
          <div class="metric-card__value">{{ counts.course_count || 0 }}</div>
        </div>
        <div class="surface-card metric-card">
          <div class="metric-card__label">Active enrollments</div>
          <div class="metric-card__value">{{ counts.enrollment_count || 0 }}</div>
        </div>
      </div>

      <div class="dashboard-chart-grid">
        <section class="surface-card dashboard-chart-card">
          <div class="dashboard-chart-card__heading">
            <h2 class="section-title">Enrollment by course</h2>
            <span class="dashboard-chart-card__note">Top 6</span>
          </div>
          <BaseEChart
            v-if="courseEnrollment.length"
            class="dashboard-chart"
            :option="courseEnrollmentOption"
            label="Active enrollment by course"
          />
          <div v-else class="dashboard-chart-empty">No course data.</div>
        </section>

        <section class="surface-card dashboard-chart-card">
          <div class="dashboard-chart-card__heading">
            <h2 class="section-title">Enrollment status</h2>
          </div>
          <BaseEChart
            v-if="hasEnrollmentStatus"
            class="dashboard-chart"
            :option="enrollmentStatusOption"
            label="Enrollment status distribution"
          />
          <div v-else class="dashboard-chart-empty">No enrollment records.</div>
        </section>
      </div>

      <div class="surface-card surface-card__body">
        <h2 class="section-title">Recent enrollments</h2>
        <div class="table-wrap">
          <el-table :data="recentEnrollments" style="width: 100%">
            <el-table-column prop="student_name" label="Student" min-width="180" />
            <el-table-column prop="course_code" label="Code" width="120" />
            <el-table-column prop="course_title" label="Course" min-width="240" />
            <el-table-column label="Selected" min-width="165">
              <template #default="scope">{{ formatDateTime(scope.row.enrolled_at) }}</template>
            </el-table-column>
            <el-table-column label="Status" width="125">
              <template #default="scope">
                <el-tag :type="scope.row.status_name === 'Enrolled' ? 'success' : 'info'" effect="light">
                  {{ scope.row.status_name }}
                </el-tag>
              </template>
            </el-table-column>
          </el-table>
        </div>
        <div v-if="!loading && recentEnrollments.length === 0" class="empty-panel">
          No enrollment records.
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
import { getAdminDashboard } from '../../api/admin'
import { formatDateTime } from '../../utils/date'

const loading = ref(true)
const counts = ref({})
const enrollmentStatus = ref([])
const courseEnrollment = ref([])
const recentEnrollments = ref([])

const hasEnrollmentStatus = computed(() =>
  enrollmentStatus.value.some((item) => Number(item.total) > 0),
)

const courseEnrollmentOption = computed(() => ({
  color: ['#315fc8'],
  tooltip: { trigger: 'axis', axisPointer: { type: 'shadow' } },
  grid: { top: 12, right: 20, bottom: 20, left: 20, containLabel: true },
  xAxis: {
    type: 'value',
    minInterval: 1,
    axisLabel: { color: '#7b8798' },
    splitLine: { lineStyle: { color: '#edf1f6' } },
  },
  yAxis: {
    type: 'category',
    inverse: true,
    data: courseEnrollment.value.map((item) => item.code),
    axisTick: { show: false },
    axisLine: { show: false },
    axisLabel: {
      color: '#526075',
      formatter: (value) => (value.length > 14 ? `${value.slice(0, 14)}…` : value),
    },
  },
  series: [
    {
      name: 'Students',
      type: 'bar',
      data: courseEnrollment.value.map((item) => Number(item.enrollment_count)),
      barMaxWidth: 24,
      itemStyle: { borderRadius: [0, 5, 5, 0] },
    },
  ],
}))

const enrollmentStatusOption = computed(() => ({
  color: ['#315fc8', '#aeb8c8'],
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
      name: 'Enrollments',
      type: 'pie',
      radius: ['53%', '76%'],
      center: ['50%', '45%'],
      avoidLabelOverlap: true,
      label: { show: false },
      itemStyle: { borderColor: '#ffffff', borderWidth: 3 },
      data: enrollmentStatus.value.map((item) => ({
        name: item.status_name,
        value: Number(item.total),
      })),
    },
  ],
}))

onMounted(async () => {
  try {
    const data = await getAdminDashboard()
    counts.value = data.counts || {}
    enrollmentStatus.value = data.enrollmentStatus || []
    courseEnrollment.value = data.courseEnrollment || []
    recentEnrollments.value = data.recentEnrollments || []
  } catch (error) {
    ElMessage.error(error.message)
  } finally {
    loading.value = false
  }
})
</script>
