<template>
  <div class="student-portal">
    <header class="student-header">
      <div class="student-header__inner">
        <router-link class="student-brand" to="/student/dashboard">
          <span class="student-brand__mark">
            <el-icon><Reading /></el-icon>
          </span>
          <span class="student-brand__text">
            <strong>Study System</strong>
            <small>Student portal</small>
          </span>
        </router-link>

        <nav class="student-navigation" aria-label="Student navigation">
          <router-link
            v-for="item in navigationItems"
            :key="item.path"
            :to="item.path"
            exact-active-class="student-navigation__link--active"
            class="student-navigation__link"
          >
            {{ item.label }}
          </router-link>
        </nav>

        <div class="student-account">
          <router-link class="student-account__profile" to="/student/profile">
            <UserAvatar
              :size="36"
              :name="displayName"
              :has-avatar="auth.user?.has_avatar"
              :version="auth.user?.avatar_version"
            />
            <span>{{ displayName }}</span>
          </router-link>
          <el-button
            class="student-account__signout"
            text
            :icon="SwitchButton"
            aria-label="Sign out"
            @click="handleSignOut"
          >
            Sign out
          </el-button>
        </div>
      </div>
    </header>

    <main class="student-main">
      <router-view />
    </main>

    <footer class="student-footer">
      <div class="student-footer__inner">
        <span>Study System</span>
        <span>Student learning portal</span>
      </div>
    </footer>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { useRouter } from 'vue-router'
import { Reading, SwitchButton } from '@element-plus/icons-vue'
import { useAuthStore } from '../stores/auth'
import UserAvatar from '../components/UserAvatar.vue'

const router = useRouter()
const auth = useAuthStore()

const navigationItems = [
  { label: 'Home', path: '/student/dashboard' },
  { label: 'Course selection', path: '/student/courses' },
  { label: 'My courses', path: '/student/my-courses' },
  { label: 'Grades', path: '/student/grades' },
]

const displayName = computed(() => auth.user?.nickname || auth.user?.username || 'Student')

async function handleSignOut() {
  try {
    await auth.signOut()
  } finally {
    router.push('/login')
  }
}
</script>

<style scoped lang="scss">
.student-portal {
  display: flex;
  min-height: 100vh;
  flex-direction: column;
  background: #f6f8fc;
}

.student-header {
  position: sticky;
  top: 0;
  z-index: 5;
  border-bottom: 1px solid #e8edf5;
  background: rgba(255, 255, 255, 0.97);
}

.student-header__inner,
.student-footer__inner {
  width: min(100% - 48px, 1240px);
  margin: 0 auto;
}

.student-header__inner {
  display: flex;
  min-height: 78px;
  align-items: center;
  justify-content: space-between;
  gap: 28px;
}

.student-brand,
.student-account,
.student-account__profile {
  display: flex;
  align-items: center;
}

.student-brand {
  flex: 0 0 auto;
  gap: 11px;
  color: #1d2d45;
}

.student-brand__mark {
  display: grid;
  width: 42px;
  height: 42px;
  place-items: center;
  border-radius: 13px;
  background: #e9f0ff;
  color: #315fc8;
  font-size: 21px;
}

.student-brand__text {
  display: grid;
  gap: 3px;
}

.student-brand__text strong {
  font-size: 15px;
  font-weight: 700;
}

.student-brand__text small {
  color: #8793a5;
  font-size: 11px;
}

.student-navigation {
  display: flex;
  height: 78px;
  align-items: stretch;
  gap: 8px;
}

.student-navigation__link {
  position: relative;
  display: flex;
  align-items: center;
  padding: 0 15px;
  color: #647187;
  font-size: 14px;
  font-weight: 550;
  transition: color 140ms ease, background-color 140ms ease;
}

.student-navigation__link:hover {
  color: #315fc8;
}

.student-navigation__link--active {
  color: #315fc8;
  font-weight: 650;
}

.student-navigation__link--active::after {
  position: absolute;
  right: 13px;
  bottom: 0;
  left: 13px;
  height: 3px;
  border-radius: 3px 3px 0 0;
  background: #315fc8;
  content: '';
}

.student-account {
  flex: 0 0 auto;
  gap: 14px;
}

.student-account__profile {
  gap: 9px;
  color: #3f4e64;
  font-size: 13px;
  font-weight: 550;
}

.student-account__profile :deep(.el-avatar) {
  background: #dce7fb;
  color: #315fc8;
  font-size: 14px;
  font-weight: 700;
}

.student-account__signout.el-button {
  color: #718097;
  font-size: 12px;
}

.student-main {
  width: min(100% - 48px, 1160px);
  flex: 1;
  margin: 0 auto;
  padding: 34px 0 56px;
}

.student-footer {
  border-top: 1px solid #e8edf5;
  background: #ffffff;
}

.student-footer__inner {
  display: flex;
  min-height: 62px;
  align-items: center;
  justify-content: space-between;
  color: #8490a2;
  font-size: 12px;
}

.student-footer__inner span:first-child {
  color: #53627a;
  font-weight: 650;
}

@media (max-width: 980px) {
  .student-header__inner {
    flex-wrap: wrap;
    gap: 0 18px;
    padding-top: 12px;
  }

  .student-navigation {
    order: 3;
    width: 100%;
    height: 54px;
    overflow-x: auto;
  }

  .student-navigation__link {
    flex: 0 0 auto;
    padding: 0 12px;
    font-size: 13px;
  }
}

@media (max-width: 600px) {
  .student-header__inner,
  .student-footer__inner {
    width: min(100% - 28px, 1240px);
  }

  .student-main {
    width: min(100% - 28px, 1160px);
    padding-top: 24px;
    padding-bottom: 38px;
  }

  .student-brand__text small,
  .student-account__profile > span {
    display: none;
  }

  .student-account {
    gap: 6px;
  }

  .student-account__signout.el-button {
    width: 34px;
    overflow: hidden;
    padding: 8px 0;
    font-size: 0;
  }

  .student-account__signout :deep(.el-icon) {
    margin: 0;
    font-size: 16px;
  }

  .student-footer__inner {
    min-height: 54px;
  }
}
</style>
