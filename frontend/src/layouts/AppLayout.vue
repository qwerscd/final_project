<template>
  <div class="app-shell">
    <aside class="sidebar">
      <div class="brand-block">
        <div class="brand-mark">S</div>
        <div>
          <div class="brand-name">Study System</div>
        </div>
      </div>

      <div class="sidebar-section-label">Workspace</div>
      <el-menu
        class="navigation-menu"
        :default-active="activePath"
        :router="true"
        :collapse-transition="false"
      >
        <el-menu-item v-for="item in menuItems" :key="item.path" :index="item.path">
          <el-icon><component :is="item.icon" /></el-icon>
          <span>{{ item.label }}</span>
        </el-menu-item>
      </el-menu>

      <div class="sidebar-bottom">
        <div class="account-chip">
          <UserAvatar
            :size="34"
            :name="displayName"
            :has-avatar="auth.user?.has_avatar"
            :version="auth.user?.avatar_version"
          />
          <div class="account-chip__details">
            <strong>{{ displayName }}</strong>
            <span>{{ roleName }}</span>
          </div>
        </div>
        <el-button class="signout-button" text @click="handleSignOut">
          <el-icon><SwitchButton /></el-icon>
          <span>Sign out</span>
        </el-button>
      </div>
    </aside>

    <main class="main-shell">
      <header class="topbar">
        <div class="topbar__breadcrumb">
          <span>Workspace</span>
          <el-icon><ArrowRight /></el-icon>
          <strong>{{ pageTitle }}</strong>
        </div>
        <div class="topbar__user">
          <span>{{ displayName }}</span>
          <UserAvatar
            :size="32"
            :name="displayName"
            :has-avatar="auth.user?.has_avatar"
            :version="auth.user?.avatar_version"
          />
        </div>
      </header>
      <section class="page-content">
        <router-view />
      </section>
    </main>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useAuthStore } from '../stores/auth'
import UserAvatar from '../components/UserAvatar.vue'
import {
  Avatar,
  DataAnalysis,
  EditPen,
  Files,
  School,
  SwitchButton,
  User,
  ArrowRight,
} from '@element-plus/icons-vue'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()

const menus = {
  teacher: [
    { label: 'Dashboard', path: '/teacher/dashboard', icon: DataAnalysis },
    { label: 'Course Management', path: '/teacher/courses', icon: School },
    { label: 'My Profile', path: '/profile', icon: Avatar },
  ],
  admin: [
    { label: 'Dashboard', path: '/admin/dashboard', icon: DataAnalysis },
    { label: 'User Management', path: '/admin/users', icon: User },
    { label: 'Course Management', path: '/admin/courses', icon: Files },
    { label: 'Enrollment Management', path: '/admin/enrollments', icon: EditPen },
    { label: 'My Profile', path: '/profile', icon: Avatar },
  ],
}

const menuItems = computed(() => menus[auth.role] || [])
const activePath = computed(() => {
  if (route.name === 'teacher-course-students') return '/teacher/courses'
  return route.path
})
const pageTitle = computed(() => route.meta.title || 'Study System')
const displayName = computed(() => auth.user?.nickname || auth.user?.username || 'User')
const roleLabels = {
  admin: 'Administrator',
  teacher: 'Teacher',
  student: 'Student',
}
const roleName = computed(() => {
  return auth.user?.roleName || auth.user?.role_name || roleLabels[auth.role] || 'Student'
})

async function handleSignOut() {
  try {
    await auth.signOut()
  } finally {
    router.push('/login')
  }
}
</script>
