import { computed, ref } from 'vue'
import { defineStore } from 'pinia'
import * as authApi from '../api/auth'

const SUPPORTED_ROLES = new Set(['admin', 'teacher', 'student'])

function getUserRole(user) {
  return String(user?.roleCode || user?.role_code || user?.role || '').toLowerCase()
}

export const useAuthStore = defineStore('auth', () => {
  let initialToken = localStorage.getItem('token') || ''
  const cachedUser = localStorage.getItem('user')
  let initialUser = null
  try {
    initialUser = cachedUser ? JSON.parse(cachedUser) : null
  } catch {
    localStorage.removeItem('user')
  }

  if (
    !initialToken
    || !initialUser
    || typeof initialUser !== 'object'
    || !SUPPORTED_ROLES.has(getUserRole(initialUser))
  ) {
    initialToken = ''
    initialUser = null
    localStorage.removeItem('token')
    localStorage.removeItem('user')
  }

  const token = ref(initialToken)
  const user = ref(initialUser)

  const role = computed(() => getUserRole(user.value))
  const isAuthenticated = computed(() =>
    Boolean(token.value && user.value && SUPPORTED_ROLES.has(role.value)),
  )

  function setSession(session) {
    const sessionRole = getUserRole(session?.user)
    if (!session?.token || !SUPPORTED_ROLES.has(sessionRole)) {
      clearSession()
      throw new Error('Unable to establish a valid session.')
    }

    token.value = session.token
    user.value = session.user
    localStorage.setItem('token', session.token)
    localStorage.setItem('user', JSON.stringify(session.user))
  }

  function clearSession() {
    token.value = ''
    user.value = null
    localStorage.removeItem('token')
    localStorage.removeItem('user')
  }

  async function signOut() {
    try {
      if (token.value) {
        await authApi.logout()
      }
    } catch {
      clearSession()
    } finally {
      clearSession()
    }
  }

  return { token, user, role, isAuthenticated, setSession, clearSession, signOut }
})
