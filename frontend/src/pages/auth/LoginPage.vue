<template>
  <div class="auth-page">
    <div class="auth-panel">
      <div class="auth-brand">
        <div class="brand-mark">S</div>
        <strong>Study System</strong>
      </div>

      <div class="auth-heading">
        <h1>Sign in</h1>
      </div>

      <el-form ref="formRef" :model="form" :rules="rules" size="large" @submit.prevent="submit">
        <el-form-item prop="username">
          <el-input v-model="form.username" placeholder="Username" autocomplete="username">
            <template #prefix><el-icon><User /></el-icon></template>
          </el-input>
        </el-form-item>
        <el-form-item prop="password">
          <el-input
            v-model="form.password"
            placeholder="Password"
            type="password"
            show-password
            autocomplete="current-password"
            @keyup.enter="submit"
          >
            <template #prefix><el-icon><Lock /></el-icon></template>
          </el-input>
        </el-form-item>
        <el-alert v-if="errorMessage" :title="errorMessage" type="error" :closable="false" show-icon />
        <el-button class="auth-submit" type="primary" :loading="loading" @click="submit">
          Sign in
        </el-button>
      </el-form>

      <div class="auth-footer">
        New student? <router-link to="/register">Create an account</router-link>
      </div>
    </div>
    <div class="auth-side">
      <img class="auth-side__image" src="/assets/login-library-unsplash.jpg" alt="" />
      <div class="auth-side__content">
        <div class="auth-side__eyebrow">STUDY SYSTEM</div>
        <div class="auth-side__rule"></div>
        <div class="auth-side__index">01 / 03</div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { Lock, User } from '@element-plus/icons-vue'
import { login } from '../../api/auth'
import { useAuthStore } from '../../stores/auth'

const router = useRouter()
const auth = useAuthStore()
const formRef = ref()
const loading = ref(false)
const errorMessage = ref('')
const form = reactive({ username: '', password: '' })
const rules = {
  username: [{ required: true, message: 'Enter your username.', trigger: 'blur' }],
  password: [{ required: true, message: 'Enter your password.', trigger: 'blur' }],
}

function homePath(role) {
  if (role === 'admin') return '/admin/dashboard'
  if (role === 'teacher') return '/teacher/dashboard'
  return '/student/dashboard'
}

async function submit() {
  errorMessage.value = ''
  const valid = await formRef.value.validate().catch(() => false)
  if (!valid) return
  loading.value = true
  try {
    const session = await login(form)
    auth.setSession(session)
    ElMessage.success('Welcome back.')
    router.push(homePath(session.user.role_code))
  } catch (error) {
    errorMessage.value = error.message
  } finally {
    loading.value = false
  }
}
</script>

<style scoped lang="scss">
.auth-page {
  display: grid;
  min-height: 100vh;
  grid-template-columns: minmax(390px, 0.78fr) 1.22fr;
  background: #fff;
}

.auth-panel {
  display: flex;
  width: 100%;
  max-width: 460px;
  flex-direction: column;
  justify-content: center;
  margin: 0 auto;
  padding: 48px 40px;
}

.auth-brand {
  display: flex;
  align-items: center;
  gap: 11px;
  margin-bottom: 74px;
  color: #1c2c43;
  font-size: 15px;
}

.auth-heading {
  margin-bottom: 27px;
}

.auth-heading h1 {
  margin: 0;
  color: #1a2738;
  font-size: 27px;
  letter-spacing: -0.04em;
}

.auth-panel :deep(.el-input__wrapper) {
  min-height: 48px;
  box-shadow: 0 0 0 1px #e1e6ed inset;
}

.auth-panel :deep(.el-input__wrapper.is-focus) {
  box-shadow: 0 0 0 1px #3567c8 inset;
}

.auth-panel :deep(.el-alert) {
  margin: 4px 0 16px;
}

.auth-submit {
  width: 100%;
  min-height: 46px;
  margin-top: 5px;
  font-weight: 600;
}

.auth-footer {
  margin-top: 26px;
  color: #748095;
  font-size: 13px;
  text-align: center;
}

.auth-footer a {
  margin-left: 4px;
  color: #3567c8;
  font-weight: 600;
}

.auth-side {
  position: relative;
  display: flex;
  min-height: 100vh;
  align-items: flex-end;
  overflow: hidden;
  padding: 64px;
  background: #26364a;
}

.auth-side__image {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  object-fit: cover;
  object-position: center;
}

.auth-side::after {
  position: absolute;
  inset: 0;
  z-index: 1;
  background: rgba(17, 29, 44, 0.15);
  content: "";
}

.auth-side__content {
  position: relative;
  z-index: 2;
  width: fit-content;
  max-width: 100%;
  border: 1px solid rgba(255, 255, 255, 0.2);
  border-radius: 9px;
  padding: 16px 20px;
  background: rgba(21, 35, 53, 0.72);
  color: #fff;
  backdrop-filter: blur(5px);
}

.auth-side__eyebrow {
  font-size: 11px;
  font-weight: 700;
  letter-spacing: 0.18em;
}

.auth-side__rule {
  width: 44px;
  height: 2px;
  margin: 14px 0 15px;
  background: #d7e3f1;
}

.auth-side__index {
  color: #ced9e7;
  font-size: 10px;
  letter-spacing: 0.1em;
}

@media (max-width: 780px) {
  .auth-page {
    grid-template-columns: 1fr;
  }

  .auth-panel {
    max-width: 500px;
    padding: 36px 28px;
  }

  .auth-brand {
    margin-bottom: 54px;
  }

  .auth-side {
    display: none;
  }
}
</style>
