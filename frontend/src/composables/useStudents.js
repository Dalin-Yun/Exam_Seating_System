import { ref } from 'vue'
import api, { asForm, apiErrorMessage } from '../services/api'

export function useStudents() {
  const students = ref([])
  const totalPages = ref(1)
  const totalCount = ref(0)
  const isLoading = ref(false)
  const errorMessage = ref('')

  async function fetchStudents(search = '', page = 1, pageSize = 9) {
    isLoading.value = true
    errorMessage.value = ''
    try {
      const res = await api.get('/students/', { params: { search, page, page_size: pageSize } })
      students.value = res.data.students
      totalPages.value = res.data.total_pages
      totalCount.value = res.data.total_count
    } catch (err) {
      errorMessage.value = apiErrorMessage(err)
    } finally {
      isLoading.value = false
    }
  }

  async function addStudent({ student_id, student_name, subject, class_name }) {
    try {
      await api.post('/students/add/', asForm({ student_id, student_name, subject, class_name }))
      return { success: true }
    } catch (err) {
      return { success: false, message: apiErrorMessage(err) }
    }
  }

  async function importStudentsCsv(file) {
    try {
      const formData = new FormData()
      formData.append('csv_file', file)
      const res = await api.post('/students/add/', formData)
      return { success: true, message: res.data.message, errors: res.data.errors }
    } catch (err) {
      return { success: false, message: apiErrorMessage(err) }
    }
  }

  async function editStudent(id, { student_id, student_name, subject, class_name }) {
    try {
      await api.post(`/students/${id}/edit/`, asForm({ student_id, student_name, subject, class_name }))
      return { success: true }
    } catch (err) {
      return { success: false, message: apiErrorMessage(err) }
    }
  }

  async function deleteStudent(id) {
    try {
      await api.post(`/students/${id}/delete/`)
      return { success: true }
    } catch (err) {
      return { success: false, message: apiErrorMessage(err) }
    }
  }

  return {
    students, totalPages, totalCount, isLoading, errorMessage,
    fetchStudents, addStudent, importStudentsCsv, editStudent, deleteStudent,
  }
}
