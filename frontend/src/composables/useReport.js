import { ref } from 'vue'
import api, { apiErrorMessage } from '../services/api'

export function useReport() {
  const report = ref(null)
  const errorMessage = ref('')
  const isLoading = ref(false)

  async function fetchReport() {
    isLoading.value = true
    errorMessage.value = ''
    try {
      const res = await api.get('/report/')
      report.value = res.data.report
    } catch (err) {
      errorMessage.value = apiErrorMessage(err)
    } finally {
      isLoading.value = false
    }
  }

  return { report, errorMessage, isLoading, fetchReport }
}
