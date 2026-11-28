<template>
  <div class="register-page">
    <div class="register-card">
      <div class="auth-brand">
        <div class="brand-mark">S</div>
        <strong>Study System</strong>
      </div>
      <h1>Create student account</h1>
      <el-form ref="formRef" :model="form" :rules="rules" label-position="top" @submit.prevent="submit">
        <el-form-item label="Username" prop="username">
          <el-input v-model="form.username" autocomplete="username" />
        </el-form-item>
        <el-form-item label="Name" prop="nickname">
          <el-input v-model="form.nickname" autocomplete="name" />
        </el-form-item>
        <el-form-item label="Email" prop="email">
          <el-input v-model="form.email" autocomplete="email" />
        </el-form-item>
        <el-form-item label="Password" prop="password">
          <el-input v-model="form.password" type="password" show-password autocomplete="new-password" />
        </el-form-item>
        <el-alert v-if="errorMessage" :title="errorMessage" type="error" :closable="false" show-icon />
        <el-button class="register-submit" type="primary" :loading="loading" @click="submit">
          Create account
        </el-button>
      </el-form>
      <div class="register-footer">
        Already registered? <router-link to="/login">Sign in</router-link>
      </div>
    </div>
  </div>
</template>

<script setup>
import { reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { register } from '../../api/auth'

const router = useRouter()
const formRef = ref()
const loading = ref(false)
const errorMessage = ref('')
const form = reactive({ username: '', nickname: '', email: '', password: '' })
const rules = {
  username: [{ required: true, message: 'Enter a username.', trigger: 'blur' }],
  nickname: [{ required: true, message: 'Enter your name.', trigger: 'blur' }],
  email: [{ type: 'email', message: 'Enter a valid email address.', trigger: 'blur' }],
  password: [
    { required: true, message: 'Enter a password.', trigger: 'blur' },
    { min: 6, max: 128, message: 'Use between 6 and 128 characters.', trigger: 'blur' },
  ],
}

async function submit() {
  errorMessage.value = ''
  const valid = await formRef.value.validate().catch(() => false)
  if (!valid) return
  loading.value = true
  try {
    await register(form)
    ElMessage.success('Account created. Sign in to continue.')
    router.push('/login')
  } catch (error) {
    errorMessage.value = error.message
  } finally {
    loading.value = false
  }
}
</script>

<style scoped lang="scss">
.register-page {
  display: grid;
  min-height: 100vh;
  place-items: center;
  padding: 30px 16px;
  background: #f4f6f9;
}

.register-card {
  width: min(100%, 470px);
  border: 1px solid #e5e9ef;
  border-radius: 12px;
  padding: 34px;
  background: #fff;
  box-shadow: 0 14px 42px rgba(30, 49, 75, 0.07);
}

.auth-brand {
  display: flex;
  align-items: center;
  gap: 11px;
  margin-bottom: 28px;
  color: #1c2c43;
  font-size: 15px;
}

h1 {
  margin: 0 0 24px;
  color: #1a2738;
  font-size: 23px;
}

.register-submit {
  width: 100%;
  min-height: 43px;
}

.register-footer {
  margin-top: 20px;
  color: #748095;
  font-size: 13px;
  text-align: center;
}

.register-footer a {
  color: #3567c8;
  font-weight: 600;
}
</style>
