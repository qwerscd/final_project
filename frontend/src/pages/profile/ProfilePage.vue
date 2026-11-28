<template>
  <div class="profile-settings">
    <div
      class="profile-settings-nav"
      role="group"
      aria-label="Profile settings"
    >
      <button
        id="profile-tab-profile"
        class="profile-settings-nav__item"
        :class="{ 'is-active': activeSection === 'profile' }"
        :aria-pressed="activeSection === 'profile'"
        aria-controls="profile-panel-profile"
        type="button"
        @click="activeSection = 'profile'"
      >
        <el-icon><User /></el-icon>
        <span>Personal information</span>
      </button>
      <button
        id="profile-tab-security"
        class="profile-settings-nav__item"
        :class="{ 'is-active': activeSection === 'security' }"
        :aria-pressed="activeSection === 'security'"
        aria-controls="profile-panel-security"
        type="button"
        @click="activeSection = 'security'"
      >
        <el-icon><Lock /></el-icon>
        <span>Password and security</span>
      </button>
    </div>

    <div v-loading="loading" class="profile-settings-panel">
      <section
        v-show="activeSection === 'profile'"
        id="profile-panel-profile"
        class="profile-section"
        aria-labelledby="profile-tab-profile"
      >
        <header class="profile-section__header">
          <h1>Basic information</h1>
        </header>

        <div class="profile-section__content">
          <el-form
            ref="profileFormRef"
            class="profile-form"
            :model="profileForm"
            :rules="profileRules"
            label-position="left"
            label-width="112px"
          >
            <el-form-item label="Username">
              <el-input :model-value="profile.username || ''" disabled />
            </el-form-item>
            <el-form-item label="Nickname" prop="nickname">
              <el-input
                v-model="profileForm.nickname"
                maxlength="120"
                autocomplete="name"
              />
            </el-form-item>
            <el-form-item label="Email" prop="email">
              <el-input
                v-model="profileForm.email"
                type="email"
                maxlength="160"
                autocomplete="email"
              />
            </el-form-item>
            <el-form-item label="Phone">
              <el-input
                v-model="profileForm.phone"
                type="tel"
                maxlength="32"
                autocomplete="tel"
              />
            </el-form-item>
            <el-form-item v-if="profile.role_code === 'student'" label="Major">
              <el-input v-model="profileForm.major" maxlength="120" />
            </el-form-item>
            <el-form-item v-if="profile.role_code === 'student'" label="Grade level">
              <el-input v-model="profileForm.gradeLevel" maxlength="32" />
            </el-form-item>
            <el-form-item v-if="profile.role_code === 'teacher'" label="Title">
              <el-input v-model="profileForm.title" maxlength="80" />
            </el-form-item>
          </el-form>

          <aside class="profile-summary">
            <UserAvatar
              :size="126"
              :name="profile.nickname || profile.username"
              :has-avatar="profile.has_avatar"
              :version="avatarVersion"
              class="profile-summary__avatar"
            />
            <strong>{{ profile.nickname || profile.username || 'User' }}</strong>
            <span class="profile-summary__role">{{ roleName }}</span>
            <el-tag :type="statusTagType" effect="light" size="small">
              {{ statusName }}
            </el-tag>
            <el-button
              class="profile-summary__change-avatar"
              :loading="uploadingAvatar"
              plain
              size="small"
              @click="openAvatarPicker"
            >
              Change photo
            </el-button>
            <input
              ref="avatarFileInputRef"
              class="profile-summary__file-input"
              type="file"
              accept="image/jpeg,image/png,image/gif,image/webp,image/bmp"
              @change="handleAvatarChange"
            />
            <span class="profile-summary__hint">
              JPG, PNG, GIF, WebP or BMP · Max 5 MB
            </span>

            <dl class="profile-summary__facts">
              <div v-if="roleIdentifier">
                <dt>{{ roleIdentifier.label }}</dt>
                <dd>{{ roleIdentifier.value || '—' }}</dd>
              </div>
              <div v-if="departmentName">
                <dt>Department</dt>
                <dd>{{ departmentName }}</dd>
              </div>
            </dl>
          </aside>
        </div>

        <footer class="profile-section__footer">
          <el-button type="primary" :loading="savingProfile" @click="saveProfile">
            Save profile
          </el-button>
        </footer>
      </section>

      <section
        v-show="activeSection === 'security'"
        id="profile-panel-security"
        class="profile-section"
        aria-labelledby="profile-tab-security"
      >
        <header class="profile-section__header">
          <h1>Password and security</h1>
        </header>

        <el-form
          ref="passwordFormRef"
          class="profile-form profile-form--security"
          :model="passwordForm"
          :rules="passwordRules"
          label-position="left"
          label-width="172px"
        >
          <el-form-item label="Current password" prop="currentPassword">
            <el-input
              v-model="passwordForm.currentPassword"
              type="password"
              show-password
              autocomplete="current-password"
            />
          </el-form-item>
          <el-form-item label="New password" prop="newPassword">
            <el-input
              v-model="passwordForm.newPassword"
              type="password"
              show-password
              autocomplete="new-password"
            />
          </el-form-item>
          <el-form-item label="Confirm new password" prop="confirmPassword">
            <el-input
              v-model="passwordForm.confirmPassword"
              type="password"
              show-password
              autocomplete="new-password"
            />
          </el-form-item>

          <div class="profile-password-rule">
            <span class="profile-password-rule__mark">6–128</span>
            <span>Password length must be between 6 and 128 characters.</span>
          </div>
        </el-form>

        <footer class="profile-section__footer">
          <el-button :loading="savingPassword" @click="savePassword">
            Update password
          </el-button>
        </footer>
      </section>
    </div>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { Lock, User } from '@element-plus/icons-vue'
import {
  changePassword,
  getProfile,
  updateProfile,
  uploadAvatar,
} from '../../api/profile'
import { useAuthStore } from '../../stores/auth'
import UserAvatar from '../../components/UserAvatar.vue'

const MAX_AVATAR_SIZE = 5 * 1024 * 1024
const AVATAR_MIME_TYPES = new Set([
  'image/jpeg',
  'image/png',
  'image/gif',
  'image/webp',
  'image/bmp',
])

const auth = useAuthStore()
const activeSection = ref('profile')
const loading = ref(true)
const savingProfile = ref(false)
const savingPassword = ref(false)
const uploadingAvatar = ref(false)
const avatarVersion = ref(0)
const profileFormRef = ref()
const passwordFormRef = ref()
const avatarFileInputRef = ref()
const profile = ref({})
const profileForm = reactive({
  nickname: '',
  email: '',
  phone: '',
  major: '',
  gradeLevel: '',
  title: '',
})
const passwordForm = reactive({
  currentPassword: '',
  newPassword: '',
  confirmPassword: '',
})

const roleName = computed(() => profile.value.role_name || 'User')

const statusName = computed(() =>
  profile.value.status === 'active' ? 'Active' : 'Disabled',
)

const statusTagType = computed(() =>
  profile.value.status === 'active' ? 'success' : 'info',
)

const roleIdentifier = computed(() => {
  if (profile.value.role_code === 'student') {
    return { label: 'Student number', value: profile.value.student_no }
  }
  if (profile.value.role_code === 'teacher') {
    return { label: 'Teacher number', value: profile.value.teacher_no }
  }
  if (profile.value.role_code === 'admin') {
    return { label: 'Staff number', value: profile.value.staff_no }
  }
  return null
})

const departmentName = computed(() =>
  profile.value.student_department || profile.value.teacher_department || '',
)

function openAvatarPicker() {
  avatarFileInputRef.value?.click()
}

function updateCachedUser(value, avatarChanged = false) {
  const previousAvatarVersion = Number(auth.user?.avatar_version || 0)
  auth.user = {
    ...auth.user,
    nickname: value.nickname,
    email: value.email,
    phone: value.phone,
    has_avatar: Boolean(value.has_avatar),
    avatar_version: avatarChanged ? previousAvatarVersion + 1 : previousAvatarVersion,
  }
  localStorage.setItem('user', JSON.stringify(auth.user))
}

async function handleAvatarChange(event) {
  const input = event.target
  const file = input.files?.[0]
  input.value = ''

  if (!file) return
  if (file.size > MAX_AVATAR_SIZE) {
    ElMessage.error('Choose an image that is 5 MB or smaller.')
    return
  }
  if (file.type && !AVATAR_MIME_TYPES.has(file.type)) {
    ElMessage.error('Choose a JPG, PNG, GIF, WebP, or BMP image.')
    return
  }

  uploadingAvatar.value = true
  try {
    const data = await uploadAvatar(file)
    applyProfile(data)
    avatarVersion.value += 1
    updateCachedUser(data, true)
    ElMessage.success('Profile photo updated.')
  } catch (error) {
    ElMessage.error(error.message)
  } finally {
    uploadingAvatar.value = false
  }
}

const profileRules = {
  nickname: [{ required: true, message: 'Enter your name.', trigger: 'blur' }],
  email: [{ type: 'email', message: 'Enter a valid email address.', trigger: 'blur' }],
}

const passwordRules = {
  currentPassword: [
    { required: true, message: 'Enter your current password.', trigger: 'blur' },
  ],
  newPassword: [
    {
      required: true,
      min: 6,
      max: 128,
      message: 'Use between 6 and 128 characters.',
      trigger: 'blur',
    },
  ],
  confirmPassword: [
    { required: true, message: 'Confirm your new password.', trigger: 'blur' },
    {
      validator: (_rule, value, callback) => {
        if (value !== passwordForm.newPassword) {
          callback(new Error('Passwords do not match.'))
        } else {
          callback()
        }
      },
      trigger: 'blur',
    },
  ],
}

function applyProfile(value) {
  profile.value = value
  Object.assign(profileForm, {
    nickname: value.nickname || '',
    email: value.email || '',
    phone: value.phone || '',
    major: value.major || '',
    gradeLevel: value.grade_level || '',
    title: value.title || '',
  })
}

async function saveProfile() {
  const valid = await profileFormRef.value.validate().catch(() => false)
  if (!valid) return

  savingProfile.value = true
  try {
    const data = await updateProfile(profileForm)
    applyProfile(data)
    updateCachedUser(data)
    ElMessage.success('Profile updated.')
  } catch (error) {
    ElMessage.error(error.message)
  } finally {
    savingProfile.value = false
  }
}

async function savePassword() {
  const valid = await passwordFormRef.value.validate().catch(() => false)
  if (!valid) return

  savingPassword.value = true
  try {
    await changePassword({
      currentPassword: passwordForm.currentPassword,
      newPassword: passwordForm.newPassword,
    })
    passwordForm.currentPassword = ''
    passwordForm.newPassword = ''
    passwordForm.confirmPassword = ''
    passwordFormRef.value.clearValidate()
    ElMessage.success('Password updated.')
  } catch (error) {
    ElMessage.error(error.message)
  } finally {
    savingPassword.value = false
  }
}

onMounted(async () => {
  try {
    const data = await getProfile()
    applyProfile(data)
    updateCachedUser(data)
  } catch (error) {
    ElMessage.error(error.message)
  } finally {
    loading.value = false
  }
})
</script>

<style scoped lang="scss">
.profile-settings {
  display: grid;
  grid-template-columns: 236px minmax(0, 1fr);
  align-items: stretch;
  width: 100%;
  max-width: 1240px;
  gap: 20px;
  margin: 0 auto;
}

.profile-settings-nav,
.profile-settings-panel {
  border: 1px solid #e7ebf0;
  border-radius: 9px;
  background: #ffffff;
}

.profile-settings-nav {
  display: flex;
  min-height: 560px;
  flex-direction: column;
  gap: 6px;
  padding: 14px;
}

.profile-settings-nav__item {
  display: flex;
  align-items: center;
  gap: 13px;
  width: 100%;
  min-height: 54px;
  border: 0;
  border-radius: 7px;
  padding: 0 14px;
  background: transparent;
  color: #59697f;
  cursor: pointer;
  font: inherit;
  font-size: 14px;
  font-weight: 550;
  text-align: left;
  transition: background-color 140ms ease, color 140ms ease;
}

.profile-settings-nav__item:hover {
  background: #f5f8fd;
  color: #315fc8;
}

.profile-settings-nav__item.is-active {
  background: #eaf2ff;
  color: #315fc8;
  font-weight: 650;
}

.profile-settings-nav__item :deep(.el-icon) {
  flex: 0 0 auto;
  color: #718096;
  font-size: 18px;
}

.profile-settings-nav__item.is-active :deep(.el-icon) {
  color: #315fc8;
}

.profile-settings-panel {
  min-width: 0;
  min-height: 560px;
  padding: 32px 38px 28px;
}

.profile-section {
  display: flex;
  min-height: 498px;
  flex-direction: column;
}

.profile-section__header {
  margin-bottom: 30px;
}

.profile-section__header h1 {
  margin: 0;
  color: #344255;
  font-size: 21px;
  font-weight: 700;
}

.profile-section__content {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 190px;
  align-items: start;
  gap: 36px;
}

.profile-form {
  min-width: 0;
}

.profile-form :deep(.el-form-item) {
  margin-bottom: 16px;
}

.profile-form :deep(.el-form-item__label) {
  justify-content: flex-end;
  padding-right: 18px;
  color: #647187;
  font-size: 14px;
  font-weight: 500;
}

.profile-form :deep(.el-input__wrapper) {
  min-height: 46px;
  border-radius: 6px;
  padding: 0 14px;
  background: #f1f3f6;
  box-shadow: none;
}

.profile-form :deep(.el-input__wrapper:hover) {
  background: #edf0f4;
}

.profile-form :deep(.el-input__wrapper.is-focus) {
  background: #ffffff;
  box-shadow: 0 0 0 1px #6b91d8 inset;
}

.profile-form :deep(.el-input.is-disabled .el-input__wrapper) {
  background: #f1f3f6;
  box-shadow: none;
}

.profile-form :deep(.el-input.is-disabled .el-input__inner) {
  color: #778397;
  -webkit-text-fill-color: #778397;
}

.profile-summary {
  display: flex;
  align-items: center;
  flex-direction: column;
  padding-top: 4px;
  text-align: center;
}

.profile-summary__avatar.el-avatar {
  border: 1px solid #d9e3f3;
  background: #eaf0fb;
  color: #315fc8;
  font-size: 38px;
  font-weight: 700;
}

.profile-summary > strong {
  max-width: 100%;
  overflow: hidden;
  margin-top: 14px;
  color: #344255;
  font-size: 15px;
  font-weight: 650;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.profile-summary__role {
  margin-top: 5px;
  color: #8490a1;
  font-size: 13px;
}

.profile-summary :deep(.el-tag) {
  margin-top: 12px;
}

.profile-summary__change-avatar {
  margin-top: 14px;
}

.profile-summary__file-input {
  display: none;
}

.profile-summary__hint {
  max-width: 190px;
  margin-top: 8px;
  color: #929dad;
  font-size: 12px;
  line-height: 1.6;
}

.profile-summary__facts {
  width: 100%;
  margin: 23px 0 0;
  border-top: 1px solid #edf0f4;
  text-align: left;
}

.profile-summary__facts > div {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  border-bottom: 1px solid #edf0f4;
  padding: 11px 0;
}

.profile-summary__facts dt {
  color: #8490a1;
  font-size: 12px;
}

.profile-summary__facts dd {
  max-width: 110px;
  overflow: hidden;
  margin: 0;
  color: #46566c;
  font-size: 12px;
  font-weight: 600;
  text-align: right;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.profile-form--security {
  max-width: 760px;
  margin-top: 7px;
}

.profile-password-rule {
  display: flex;
  align-items: center;
  gap: 10px;
  margin: 2px 0 4px 172px;
  border-radius: 6px;
  padding: 12px 14px;
  background: #f1f3f6;
  color: #748198;
  font-size: 13px;
  line-height: 1.5;
}

.profile-password-rule__mark {
  flex: 0 0 auto;
  color: #536883;
  font-size: 12px;
  font-weight: 700;
  letter-spacing: 0.02em;
}

.profile-section__footer {
  display: flex;
  justify-content: flex-end;
  margin-top: auto;
  border-top: 1px solid #edf0f4;
  padding-top: 22px;
}

.profile-section__footer :deep(.el-button) {
  min-width: 134px;
  min-height: 44px;
  font-size: 14px;
}

@media (max-width: 1000px) {
  .profile-settings {
    grid-template-columns: minmax(0, 1fr);
    gap: 14px;
  }

  .profile-settings-nav {
    min-height: 0;
    flex-direction: row;
    padding: 10px;
  }

  .profile-settings-nav__item {
    flex: 1;
    justify-content: center;
    width: auto;
    padding: 0 10px;
  }

  .profile-settings-panel {
    min-height: 520px;
  }
}

@media (max-width: 700px) {
  .profile-settings-nav__item {
    flex-direction: column;
    gap: 4px;
    min-height: 64px;
    font-size: 12px;
    text-align: center;
  }

  .profile-settings-panel {
    min-height: 0;
    padding: 24px 18px 20px;
  }

  .profile-section {
    min-height: 0;
  }

  .profile-section__header {
    margin-bottom: 24px;
  }

  .profile-section__header h1 {
    font-size: 19px;
  }

  .profile-section__content {
    grid-template-columns: minmax(0, 1fr);
    gap: 24px;
  }

  .profile-summary {
    grid-row: 1;
  }

  .profile-summary__facts {
    max-width: 300px;
  }

  .profile-form {
    grid-row: 2;
  }

  .profile-form :deep(.el-form-item__label) {
    padding-right: 10px;
    font-size: 13px;
  }

  .profile-form--security :deep(.el-form-item__label) {
    width: 132px !important;
  }

  .profile-form--security .profile-password-rule {
    margin-left: 132px;
  }

  .profile-section__footer {
    margin-top: 28px;
    padding-top: 18px;
  }

  .profile-section__footer :deep(.el-button) {
    width: 100%;
  }
}
</style>
