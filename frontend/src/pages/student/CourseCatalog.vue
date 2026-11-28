<template>
  <div class="student-page course-selection-page">
    <header class="student-page-heading">
      <div>
        <div class="student-page-heading__eyebrow">COURSE REGISTRATION</div>
        <h1>Course selection</h1>
        <p>{{ total }} courses found</p>
      </div>
    </header>

    <section class="course-filter-panel">
      <div class="course-filter-panel__search">
        <el-input
          v-model="filters.q"
          clearable
          placeholder="Search courses, codes or instructors"
          @keyup.enter="applyFilters"
          @clear="applyFilters"
        >
          <template #prefix><el-icon><Search /></el-icon></template>
        </el-input>
        <el-input
          v-model="filters.term"
          clearable
          placeholder="Term"
          @keyup.enter="applyFilters"
          @clear="applyFilters"
        />
        <el-button type="primary" @click="applyFilters">Search</el-button>
        <el-button @click="resetFilters">Reset</el-button>
      </div>

      <div class="course-category-list" aria-label="Filter by course category">
        <button
          type="button"
          class="course-category-pill"
          :class="{ 'is-active': !filters.categoryId }"
          @click="selectCategory('')"
        >
          All courses
        </button>
        <button
          v-for="category in categories"
          :key="category.id"
          type="button"
          class="course-category-pill"
          :class="{ 'is-active': filters.categoryId === category.id }"
          @click="selectCategory(category.id)"
        >
          {{ category.name }}
        </button>
      </div>
    </section>

    <div class="student-results-heading">
      <h2>Available courses</h2>
      <span>{{ total }} results</span>
    </div>

    <div v-loading="loading" class="course-grid">
      <article v-for="course in records" :key="course.id" class="course-card">
        <div class="course-card__topline">
          <span class="course-card__icon"><el-icon><Reading /></el-icon></span>
          <div class="course-card__identity">
            <span class="course-code">{{ course.code }}</span>
            <span class="course-category">{{ course.category_name || 'General' }}</span>
          </div>
          <el-tag v-if="course.is_enrolled" type="success" effect="light">Selected</el-tag>
          <el-tag v-else-if="isFull(course)" type="info" effect="light">Full</el-tag>
        </div>

        <div class="course-card__main">
          <div class="course-card__term">{{ course.term }}</div>
          <h2>{{ course.title }}</h2>
          <p v-if="course.description" class="course-card__description">
            {{ course.description }}
          </p>
        </div>

        <div class="course-card__meta">
          <div>
            <span>Instructor</span>
            <strong>{{ course.teacher_name || 'To be assigned' }}</strong>
          </div>
          <div>
            <span>Credits</span>
            <strong>{{ course.credits }}</strong>
          </div>
        </div>

        <div class="course-card__seats">
          <div class="course-card__seats-label">
            <span>Enrollment</span>
            <strong>{{ remainingSeats(course) }} seats available</strong>
          </div>
          <el-progress
            :percentage="seatPercentage(course)"
            :show-text="false"
            :stroke-width="6"
            :color="seatColor(course)"
          />
        </div>

        <div class="course-card__actions">
          <el-button text type="primary" @click="openDetails(course.id)">Course details</el-button>
          <el-button
            v-if="course.is_enrolled"
            disabled
            type="success"
            plain
          >
            In my courses
          </el-button>
          <el-button
            v-else
            type="primary"
            :disabled="isFull(course)"
            @click="handleSelect(course)"
          >
            Select course
          </el-button>
        </div>
      </article>
    </div>

    <div v-if="!loading && records.length === 0" class="course-empty-state">
      <span class="course-empty-state__icon"><el-icon><Search /></el-icon></span>
      <h2>No courses found</h2>
      <p>Try another search or clear the filters.</p>
      <el-button @click="resetFilters">Clear filters</el-button>
    </div>

    <PaginationBar
      v-if="total > 0"
      :total="total"
      :page="page"
      :size="size"
      @update:page="changePage"
      @update:size="changeSize"
    />

    <el-dialog v-model="detailVisible" class="student-course-dialog" title="Course details" width="640px">
      <div v-if="detailLoading"><el-skeleton :rows="5" animated /></div>
      <div v-else-if="detail" class="course-detail">
        <div class="course-detail__heading">
          <div>
            <span class="course-code">{{ detail.code }}</span>
            <h2>{{ detail.title }}</h2>
            <span class="course-detail__term">{{ detail.term }}</span>
          </div>
          <el-tag effect="light">{{ detail.credits }} credits</el-tag>
        </div>

        <p v-if="detail.description" class="course-detail__description">
          {{ detail.description }}
        </p>

        <div class="course-detail__facts">
          <div><span>Instructor</span><strong>{{ detail.teacher_name || 'To be assigned' }}</strong></div>
          <div><span>Category</span><strong>{{ detail.category_name || 'General' }}</strong></div>
          <div><span>Enrollment</span><strong>{{ detail.enrolled_count }} / {{ detail.capacity }}</strong></div>
          <div><span>Availability</span><strong>{{ remainingSeats(detail) }} seats</strong></div>
        </div>

        <div class="course-detail__schedule">
          <h3>Class schedule</h3>
          <div v-if="detail.schedule?.length" class="schedule-list">
            <div v-for="(item, index) in detail.schedule" :key="index" class="schedule-item">
              <strong>{{ weekdays[item.weekday - 1] }}</strong>
              <span>{{ item.startTime }}–{{ item.endTime }}</span>
              <span>{{ item.room || 'Room to be assigned' }}</span>
            </div>
          </div>
          <div v-else class="course-detail__empty">No schedule has been added.</div>
        </div>
      </div>
      <template #footer>
        <el-button @click="detailVisible = false">Close</el-button>
        <el-button
          v-if="detail && !detail.is_enrolled"
          type="primary"
          :disabled="isFull(detail)"
          @click="handleSelect(detail)"
        >
          Select course
        </el-button>
        <el-button v-else-if="detail?.is_enrolled" type="success" plain disabled>
          In my courses
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Reading, Search } from '@element-plus/icons-vue'
import PaginationBar from '../../components/PaginationBar.vue'
import { getCourse, getCourseCategories, getCourses, selectCourse } from '../../api/student'

const weekdays = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
const filters = reactive({ q: '', categoryId: '', term: '' })
const categories = ref([])
const records = ref([])
const total = ref(0)
const page = ref(1)
const size = ref(9)
const loading = ref(false)
const detailVisible = ref(false)
const detailLoading = ref(false)
const detail = ref(null)

async function loadCourses() {
  loading.value = true
  try {
    const data = await getCourses({
      page: page.value,
      size: size.value,
      q: filters.q || undefined,
      term: filters.term || undefined,
      categoryId: filters.categoryId || undefined,
    })
    records.value = data.records
    total.value = data.total
  } catch (error) {
    ElMessage.error(error.message)
  } finally {
    loading.value = false
  }
}

function applyFilters() {
  page.value = 1
  loadCourses()
}

function resetFilters() {
  filters.q = ''
  filters.categoryId = ''
  filters.term = ''
  applyFilters()
}

function selectCategory(categoryId) {
  filters.categoryId = categoryId
  applyFilters()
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

function remainingSeats(course) {
  return Math.max(Number(course.capacity) - Number(course.enrolled_count), 0)
}

function isFull(course) {
  return remainingSeats(course) === 0
}

function seatPercentage(course) {
  if (!Number(course.capacity)) return 0
  return Math.min(100, Math.round((Number(course.enrolled_count) / Number(course.capacity)) * 100))
}

function seatColor(course) {
  return seatPercentage(course) >= 90 ? '#b7791f' : '#315fc8'
}

async function openDetails(courseId) {
  detailVisible.value = true
  detailLoading.value = true
  detail.value = null
  try {
    detail.value = await getCourse(courseId)
  } catch (error) {
    ElMessage.error(error.message)
    detailVisible.value = false
  } finally {
    detailLoading.value = false
  }
}

async function handleSelect(course) {
  try {
    await ElMessageBox.confirm(`Select ${course.code} — ${course.title}?`, 'Confirm selection', {
      confirmButtonText: 'Select course',
      cancelButtonText: 'Keep browsing',
      type: 'info',
    })
    await selectCourse(course.id)
    ElMessage.success('Course added to My courses.')
    detailVisible.value = false
    await loadCourses()
  } catch (error) {
    if (error !== 'cancel' && error !== 'close') ElMessage.error(error.message)
  }
}

onMounted(async () => {
  try {
    categories.value = await getCourseCategories()
  } catch (error) {
    ElMessage.error(error.message)
  }
  await loadCourses()
})
</script>

<style scoped lang="scss">
.student-page-heading {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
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

.course-filter-panel {
  margin-bottom: 24px;
  border: 1px solid #e6ebf3;
  border-radius: 15px;
  padding: 18px;
  background: #ffffff;
  box-shadow: 0 4px 16px rgba(30, 55, 96, 0.035);
}

.course-filter-panel__search {
  display: grid;
  grid-template-columns: minmax(220px, 1fr) minmax(150px, 220px) auto auto;
  gap: 10px;
}

.course-category-list {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-top: 16px;
  padding-top: 15px;
  border-top: 1px solid #eef1f5;
}

.course-category-pill {
  min-height: 34px;
  border: 1px solid transparent;
  border-radius: 18px;
  padding: 0 13px;
  background: #f4f6fa;
  color: #69778d;
  cursor: pointer;
  font: inherit;
  font-size: 12px;
  transition: color 140ms ease, background-color 140ms ease, border-color 140ms ease;
}

.course-category-pill:hover {
  border-color: #d8e2f5;
  color: #315fc8;
}

.course-category-pill.is-active {
  border-color: #d4e0fa;
  background: #eaf0ff;
  color: #315fc8;
  font-weight: 650;
}

.student-results-heading {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  margin-bottom: 14px;
}

.student-results-heading h2 {
  margin: 0;
  color: #27364b;
  font-size: 17px;
  font-weight: 700;
}

.student-results-heading span {
  color: #8692a3;
  font-size: 12px;
}

.course-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  align-items: stretch;
  gap: 16px;
  min-height: 220px;
}

.course-card {
  display: flex;
  min-width: 0;
  min-height: 340px;
  flex-direction: column;
  border: 1px solid #e5eaf2;
  border-radius: 16px;
  padding: 18px;
  background: #ffffff;
  box-shadow: 0 4px 16px rgba(30, 55, 96, 0.035);
  transition: transform 160ms ease, box-shadow 160ms ease, border-color 160ms ease;
}

.course-card:hover {
  transform: translateY(-2px);
  border-color: #d0dcf2;
  box-shadow: 0 10px 25px rgba(30, 55, 96, 0.08);
}

.course-card__topline {
  display: flex;
  align-items: center;
  gap: 10px;
}

.course-card__icon {
  display: grid;
  width: 42px;
  height: 42px;
  flex: 0 0 42px;
  place-items: center;
  border-radius: 12px;
  background: #edf2ff;
  color: #315fc8;
  font-size: 20px;
}

.course-card__identity {
  display: grid;
  min-width: 0;
  gap: 4px;
}

.course-code {
  color: #4b6caa;
  font-size: 11px;
  font-weight: 700;
  letter-spacing: 0.06em;
}

.course-category {
  overflow: hidden;
  color: #8995a6;
  font-size: 11px;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.course-card__topline .el-tag {
  margin-left: auto;
}

.course-card__main {
  flex: 1;
  padding-top: 17px;
}

.course-card__term {
  color: #7e8ba0;
  font-size: 12px;
}

.course-card__main h2 {
  display: -webkit-box;
  overflow: hidden;
  margin: 7px 0 8px;
  color: #23334b;
  font-size: 18px;
  font-weight: 700;
  line-height: 1.4;
  -webkit-box-orient: vertical;
  -webkit-line-clamp: 2;
}

.course-card__description {
  display: -webkit-box;
  overflow: hidden;
  min-height: 38px;
  margin: 0;
  color: #7a879a;
  font-size: 12px;
  line-height: 1.6;
  -webkit-box-orient: vertical;
  -webkit-line-clamp: 2;
}

.course-card__meta {
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto;
  gap: 12px;
  margin-top: 15px;
}

.course-card__meta > div {
  display: grid;
  min-width: 0;
  gap: 5px;
}

.course-card__meta span,
.course-card__seats-label span {
  color: #8995a6;
  font-size: 11px;
}

.course-card__meta strong {
  overflow: hidden;
  color: #46566d;
  font-size: 12px;
  font-weight: 600;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.course-card__seats {
  margin-top: 17px;
}

.course-card__seats-label {
  display: flex;
  justify-content: space-between;
  gap: 8px;
  margin-bottom: 8px;
}

.course-card__seats-label strong {
  color: #52627a;
  font-size: 11px;
  font-weight: 600;
}

.course-card :deep(.el-progress-bar__outer) {
  background: #edf1f7;
}

.course-card__actions {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  margin-top: 16px;
  padding-top: 13px;
  border-top: 1px solid #eef1f5;
}

.course-card__actions .el-button {
  margin: 0;
}

.course-empty-state {
  display: grid;
  min-height: 300px;
  justify-items: center;
  align-content: center;
  border: 1px dashed #d9e0eb;
  border-radius: 16px;
  background: #fbfcfe;
  text-align: center;
}

.course-empty-state__icon {
  display: grid;
  width: 52px;
  height: 52px;
  place-items: center;
  border-radius: 16px;
  background: #edf2ff;
  color: #315fc8;
  font-size: 22px;
}

.course-empty-state h2 {
  margin: 16px 0 5px;
  color: #293950;
  font-size: 17px;
}

.course-empty-state p {
  margin: 0 0 17px;
  color: #8692a3;
  font-size: 13px;
}

.course-detail__heading {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 16px;
}

.course-detail__heading h2 {
  margin: 8px 0 6px;
  color: #223149;
  font-size: 22px;
  line-height: 1.35;
}

.course-detail__term {
  color: #7f8ca0;
  font-size: 13px;
}

.course-detail__description {
  margin: 20px 0;
  color: #68768b;
  font-size: 14px;
  line-height: 1.7;
}

.course-detail__facts {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 14px;
  border-radius: 12px;
  padding: 16px;
  background: #f5f7fb;
}

.course-detail__facts > div {
  display: grid;
  gap: 5px;
}

.course-detail__facts span,
.course-detail__empty {
  color: #8692a3;
  font-size: 12px;
}

.course-detail__facts strong {
  color: #3e4f66;
  font-size: 13px;
  font-weight: 600;
}

.course-detail__schedule {
  margin-top: 22px;
}

.course-detail__schedule h3 {
  margin: 0 0 11px;
  color: #2d3d54;
  font-size: 15px;
}

.schedule-list {
  display: grid;
  gap: 8px;
}

.schedule-item {
  display: grid;
  grid-template-columns: 100px 135px minmax(0, 1fr);
  gap: 12px;
  border: 1px solid #edf0f5;
  border-radius: 9px;
  padding: 11px 13px;
  background: #ffffff;
  color: #69778b;
  font-size: 12px;
}

.schedule-item strong {
  color: #3e4f66;
}

.course-detail__empty {
  border-radius: 9px;
  padding: 14px;
  background: #f5f7fb;
}

@media (max-width: 1020px) {
  .course-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

@media (max-width: 700px) {
  .student-page-heading h1 {
    font-size: 24px;
  }

  .course-filter-panel {
    padding: 14px;
  }

  .course-filter-panel__search {
    grid-template-columns: 1fr 1fr;
  }

  .course-filter-panel__search .el-input:first-child {
    grid-column: span 2;
  }

  .course-grid {
    grid-template-columns: 1fr;
  }

  .course-card {
    min-height: 310px;
  }

  .schedule-item {
    grid-template-columns: 1fr 1fr;
  }

  .schedule-item span:last-child {
    grid-column: span 2;
  }
}
</style>
