import { ref } from 'vue'
import api, { asForm, apiErrorMessage } from '../services/api'

export function useHalls() {
  const halls = ref([])
  const isLoading = ref(false)
  const errorMessage = ref('')

  async function fetchHalls() {
    isLoading.value = true
    errorMessage.value = ''
    try {
      const res = await api.get('/halls/')
      halls.value = res.data.halls
    } catch (err) {
      errorMessage.value = apiErrorMessage(err)
    } finally {
      isLoading.value = false
    }
  }

  async function saveHall({ hall_id, name, rows, columns }) {
    try {
      await api.post('/halls/save/', asForm({ hall_id, name, rows, columns }))
      return { success: true }
    } catch (err) {
      return { success: false, message: apiErrorMessage(err) }
    }
  }

  async function deleteHall(id) {
    try {
      await api.post(`/halls/${id}/delete/`)
      return { success: true }
    } catch (err) {
      return { success: false, message: apiErrorMessage(err) }
    }
  }

  return { halls, isLoading, errorMessage, fetchHalls, saveHall, deleteHall }
}
