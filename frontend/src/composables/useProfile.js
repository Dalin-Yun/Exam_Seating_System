import { ref } from 'vue'
import api, { asForm, apiErrorMessage } from '../services/api'

export function useProfile() {
  const profile = ref({ username: '', email: '', first_name: '', last_name: '', role: '' })
  const errorMessage = ref('')

  async function fetchProfile() {
    try {
      const res = await api.get('/settings/profile/')
      profile.value = res.data.user
    } catch (err) {
      errorMessage.value = apiErrorMessage(err)
    }
  }

  async function updateProfile({ first_name, last_name, email }) {
    try {
      const res = await api.post('/settings/profile/', asForm({ first_name, last_name, email }))
      profile.value = res.data.user
      return { success: true, message: res.data.message }
    } catch (err) {
      return { success: false, message: apiErrorMessage(err) }
    }
  }

  async function changePassword({ current_password, new_password }) {
    try {
      const res = await api.post('/settings/password/', asForm({ current_password, new_password }))
      return { success: true, message: res.data.message }
    } catch (err) {
      return { success: false, message: apiErrorMessage(err) }
    }
  }

  return { profile, errorMessage, fetchProfile, updateProfile, changePassword }
}
