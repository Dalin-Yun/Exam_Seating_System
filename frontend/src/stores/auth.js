import { defineStore } from 'pinia'
import { ref } from 'vue'
import api, { asForm, refreshCsrfToken, apiErrorMessage } from '../services/api'

// Maps backend role strings to the frontend's dashboard routes.
export const ROLE_TO_ROUTE = {
  teacher: '/dashboard/teacher',
  officer: '/dashboard/exam-officer',
  super_admin: '/dashboard/super-admin',
}

export const useAuthStore = defineStore('auth', () => {
  const isAuthenticated = ref(false)
  const username = ref(null)
  const role = ref(null) // 'teacher' | 'officer' | 'super_admin'
  const checkedSession = ref(false) // true once we've asked the backend at least once

  function setSession(payload) {
    isAuthenticated.value = true
    username.value = payload.username
    role.value = payload.role
  }

  function clearSession() {
    isAuthenticated.value = false
    username.value = null
    role.value = null
  }

  async function login(usernameInput, password) {
    try {
      // Moved inside the try block so errors are caught!
      await refreshCsrfToken()

      const res = await api.post('/', asForm({ username: usernameInput, password }))
      await refreshCsrfToken() // token rotates after a successful login

      setSession({ username: res.data.username, role: res.data.role })
      return { success: true, role: res.data.role }
    } catch (err) {
      return { success: false, message: apiErrorMessage(err) }
    }
  }

  async function register({ username: usernameInput, email, password }) {
    try {
      // Moved inside the try block so errors are caught!
      await refreshCsrfToken()

      const res = await api.post('/register/', asForm({ username: usernameInput, email, password }))
      return { success: true, message: res.data.message }
    } catch (err) {
      return { success: false, message: apiErrorMessage(err) }
    }
  }

  async function logout() {
    try {
      await refreshCsrfToken()
      await api.post('/logout/')
    } catch (err) {
      console.error("Logout error:", err)
    } finally {
      // Even if logout fails, we clear the local session
      try {
        await refreshCsrfToken() // token rotates again after logout
      } catch (e) {
        console.error("Failed to refresh token after logout")
      }
      clearSession()
    }
  }

  /**
   * Asks the backend "who am I logged in as right now" - used on app
   * startup / page refresh, since the session cookie itself can't be
   * read by JS and Pinia's in-memory state doesn't survive a reload.
   */
  async function checkSession() {
    try {
      const res = await api.get('/me/')
      setSession({ username: res.data.username, role: res.data.role })
    } catch {
      clearSession()
    } finally {
      checkedSession.value = true
    }
  }

  return {
    isAuthenticated, username, role, checkedSession,
    login, register, logout, checkSession, clearSession,
  }
})
