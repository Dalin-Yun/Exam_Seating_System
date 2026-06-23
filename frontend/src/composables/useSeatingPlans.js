import { ref } from 'vue'
import api, { asForm, apiErrorMessage } from '../services/api'

export function useSeatingPlans() {
  const activePlans = ref([]) // [{ plan_id, hall_id, hall_name, subject, generated_at }]
  const activeDaysWindow = ref(7)
  const grid = ref([]) // 2D array of { seat_number, student_id, student_name } | null
  const hall = ref(null)
  const subject = ref(null)
  const generatedAt = ref(null)
  const isLoading = ref(false)
  const errorMessage = ref('')

  async function fetchActivePlans() {
    try {
      const res = await api.get('/seating-plans/active/')
      activePlans.value = res.data.active_plans
      activeDaysWindow.value = res.data.active_days_window
    } catch (err) {
      errorMessage.value = apiErrorMessage(err)
    }
  }

  async function fetchPlanGrid(hallId, subjectName) {
    isLoading.value = true
    errorMessage.value = ''
    try {
      const res = await api.get('/seating-plan/', { params: { hall_id: hallId, subject: subjectName } })
      grid.value = res.data.grid
      hall.value = res.data.hall
      subject.value = res.data.subject
      generatedAt.value = res.data.generated_at
      return true
    } catch (err) {
      grid.value = []
      errorMessage.value = apiErrorMessage(err)
      return false
    } finally {
      isLoading.value = false
    }
  }

  async function generateSeating(hallId, subjectName) {
    try {
      const res = await api.post('/generate-seating/', asForm({ hall_id: hallId, subject: subjectName }))
      return { success: true, planId: res.data.plan_id }
    } catch (err) {
      return { success: false, message: apiErrorMessage(err) }
    }
  }

  /** Triggers a real file download in the browser for CSV/PDF exports. */
  async function downloadExport(format, hallId, subjectName, options = {}) {
    const path = format === 'pdf' ? '/export-seating-pdf/' : '/export-seating/'
    const params = { hall_id: hallId, subject: subjectName, ...options }
    try {
      const res = await api.get(path, { params, responseType: 'blob' })
      const blob = new Blob([res.data])
      const url = window.URL.createObjectURL(blob)
      const link = document.createElement('a')
      link.href = url
      link.download = `seating_plan_${hallId}_${subjectName}.${format === 'pdf' ? 'pdf' : 'csv'}`
      document.body.appendChild(link)
      link.click()
      document.body.removeChild(link)
      window.URL.revokeObjectURL(url)
      return { success: true }
    } catch (err) {
      return { success: false, message: 'Could not export the file. Make sure a plan is currently selected.' }
    }
  }

  return {
    activePlans, activeDaysWindow, grid, hall, subject, generatedAt, isLoading, errorMessage,
    fetchActivePlans, fetchPlanGrid, generateSeating, downloadExport,
  }
}
