import { ref } from 'vue'
import api, { asForm, apiErrorMessage } from '../services/api'

export function useAccounts() {
  const accounts = ref([])
  const totalPages = ref(1)
  const totalCount = ref(0)
  const isLoading = ref(false)
  const errorMessage = ref('')

  async function fetchAccounts(search = '', page = 1) {
    isLoading.value = true
    errorMessage.value = ''
    try {
      const res = await api.get('/accounts/', { params: { search, page } })
      accounts.value = res.data.users
      totalPages.value = res.data.total_pages
      totalCount.value = res.data.total_count
    } catch (err) {
      errorMessage.value = apiErrorMessage(err)
    } finally {
      isLoading.value = false
    }
  }

  async function createAccount({ username, email, password, role }) {
    try {
      await api.post('/accounts/create/', asForm({ username, email, password, role }))
      return { success: true }
    } catch (err) {
      return { success: false, message: apiErrorMessage(err) }
    }
  }

  async function updateAccount(id, { email, role, is_active, password }) {
    try {
      await api.post(`/accounts/${id}/update/`, asForm({ email, role, is_active, password }))
      return { success: true }
    } catch (err) {
      return { success: false, message: apiErrorMessage(err) }
    }
  }

  async function deleteAccount(id) {
    try {
      await api.post(`/accounts/${id}/delete/`)
      return { success: true }
    } catch (err) {
      return { success: false, message: apiErrorMessage(err) }
    }
  }

  return {
    accounts, totalPages, totalCount, isLoading, errorMessage,
    fetchAccounts, createAccount, updateAccount, deleteAccount,
  }
}
