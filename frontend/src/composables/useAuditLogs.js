import { ref } from 'vue'
import api, { apiErrorMessage } from '../services/api'

export function useAuditLogs() {
  const logs = ref([])
  const totalPages = ref(1)
  const totalCount = ref(0)
  const isLoading = ref(false)
  const errorMessage = ref('')

  async function fetchLogs({ user = '', action = '', page = 1 } = {}) {
    isLoading.value = true
    errorMessage.value = ''
    try {
      const res = await api.get('/audit-logs/', { params: { user, action, page } })
      logs.value = res.data.logs
      totalPages.value = res.data.total_pages
      totalCount.value = res.data.total_count
    } catch (err) {
      errorMessage.value = apiErrorMessage(err)
    } finally {
      isLoading.value = false
    }
  }

  async function downloadLogs() {
    try {
      const res = await api.get('/audit-logs/download/', { responseType: 'blob' })
      const blob = new Blob([res.data])
      const url = window.URL.createObjectURL(blob)
      const link = document.createElement('a')
      link.href = url
      link.download = 'audit_logs.csv'
      document.body.appendChild(link)
      link.click()
      document.body.removeChild(link)
      window.URL.revokeObjectURL(url)
      return { success: true }
    } catch (err) {
      return { success: false, message: apiErrorMessage(err) }
    }
  }

  return { logs, totalPages, totalCount, isLoading, errorMessage, fetchLogs, downloadLogs }
}
