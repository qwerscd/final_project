import { createRouter, createWebHistory } from 'vue-router'

import { useAuthStore } from '../stores/auth'
import AppLayout from '../layouts/AppLayout.vue'
import StudentLayout from '../layouts/StudentLayout.vue'
import LoginPage from '../pages/auth/LoginPage.vue'
import RegisterPage from '../pages/auth/RegisterPage.vue'
import ProfilePage from '../pages/profile/ProfilePage.vue'
import StudentDashboard from '../pages/student/StudentDashboard.vue'
import CourseCatalog from '../pages/student/CourseCatalog.vue'
import MyCourses from '../pages/student/MyCourses.vue'
import StudentGrades from '../pages/student/StudentGrades.vue'
import TeacherDashboard from '../pages/teacher/TeacherDashboard.vue'
import TeacherCourses from '../pages/teacher/TeacherCourses.vue'
import TeacherCourseStudents from '../pages/teacher/TeacherCourseStudents.vue'
import AdminDashboard from '../pages/admin/AdminDashboard.vue'
import AdminUsers from '../pages/admin/AdminUsers.vue'
import AdminCourses from '../pages/admin/AdminCourses.vue'
import AdminEnrollments from '../pages/admin/AdminEnrollments.vue'

const routes = [
  { path: '/login', component: LoginPage, meta: { guest: true } },
  { path: '/register', component: RegisterPage, meta: { guest: true } },
  {
    path: '/student',
    component: StudentLayout,
    meta: { requiresAuth: true, role: 'student' },
    children: [
      { path: '', redirect: '/student/dashboard' },
      {
        path: 'dashboard',
        name: 'student-dashboard',
        component: StudentDashboard,
        meta: { title: 'Home' },
      },
      {
        path: 'courses',
        name: 'student-courses',
        component: CourseCatalog,
        meta: { title: 'Course selection' },
      },
      {
        path: 'my-courses',
        name: 'my-courses',
        component: MyCourses,
        meta: { title: 'My courses' },
      },
      {
        path: 'grades',
        name: 'student-grades',
        component: StudentGrades,
        meta: { title: 'Grades' },
      },
      {
        path: 'profile',
        name: 'student-profile',
        component: ProfilePage,
        meta: { title: 'My profile' },
      },
    ],
  },
  {
    path: '/',
    component: AppLayout,
    meta: { requiresAuth: true, allowedRoles: ['teacher', 'admin'] },
    children: [
      {
        path: 'teacher/dashboard',
        name: 'teacher-dashboard',
        component: TeacherDashboard,
        meta: { role: 'teacher', title: 'Dashboard' },
      },
      {
        path: 'teacher/courses',
        name: 'teacher-courses',
        component: TeacherCourses,
        meta: { role: 'teacher', title: 'Course Management' },
      },
      {
        path: 'teacher/courses/:courseId/students',
        name: 'teacher-course-students',
        component: TeacherCourseStudents,
        meta: { role: 'teacher', title: 'Course Students' },
      },
      {
        path: 'admin/dashboard',
        name: 'admin-dashboard',
        component: AdminDashboard,
        meta: { role: 'admin', title: 'Dashboard' },
      },
      {
        path: 'admin/users',
        name: 'admin-users',
        component: AdminUsers,
        meta: { role: 'admin', title: 'User Management' },
      },
      {
        path: 'admin/courses',
        name: 'admin-courses',
        component: AdminCourses,
        meta: { role: 'admin', title: 'Course Management' },
      },
      {
        path: 'admin/enrollments',
        name: 'admin-enrollments',
        component: AdminEnrollments,
        meta: { role: 'admin', title: 'Enrollment Management' },
      },
      { path: 'profile', name: 'profile', component: ProfilePage, meta: { title: 'My Profile' } },
    ],
  },
  { path: '/:pathMatch(.*)*', redirect: '/' },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

function homePath(role) {
  if (role === 'admin') return '/admin/dashboard'
  if (role === 'teacher') return '/teacher/dashboard'
  if (role === 'student') return '/student/dashboard'
  return '/login'
}

router.beforeEach((to) => {
  const auth = useAuthStore()

  if (!auth.isAuthenticated) {
    if (auth.token || auth.user) auth.clearSession()
    if (to.meta.requiresAuth) return { path: '/login', replace: true }
    return true
  }

  if (to.meta.guest) {
    return { path: homePath(auth.role), replace: true }
  }

  if (to.meta.role && auth.role !== to.meta.role) {
    return { path: homePath(auth.role), replace: true }
  }

  if (to.meta.allowedRoles && !to.meta.allowedRoles.includes(auth.role)) {
    return { path: homePath(auth.role), replace: true }
  }

  if (to.path === '/') {
    return { path: homePath(auth.role), replace: true }
  }

  return true
})

export default router
