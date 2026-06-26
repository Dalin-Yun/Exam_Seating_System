<script setup>
import { ref, computed, onMounted, watch } from 'vue'
import { useRouter, useRoute } from 'vue-router' // <-- 1. Added useRoute
import logo from '../assets/logo.jpg'
import api from '../services/api'
import { useAuthStore } from '../stores/auth'
import { useStudents } from '../composables/useStudents'
import { useHalls } from '../composables/useHalls'
import { useSeatingPlans } from '../composables/useSeatingPlans'
import { useProfile } from '../composables/useProfile'
import { useReport } from '../composables/useReport'

const router = useRouter()
const route = useRoute() // <-- 2. Initialized route
const authStore = useAuthStore()
const studentsApi = useStudents()
const hallsApi = useHalls()
const seatingApi = useSeatingPlans()
const profileApi = useProfile()
const reportApi = useReport()

// --- Dynamic Header Mapped Reference Lookup Dictionary ---
const tabTitles = {
  dashboard: 'Dashboard Overview',
  students: 'Student Management',
  halls: 'Exam Hall Management',
  generate: 'Generate Seating Plan',
  seating: 'Seating Plans Layout',
  report: 'Performance Report',
  settings: 'System Settings'
}

// --- Tab Navigation State ---
const currentTab = ref('dashboard')

// --- Profile Dropdown Menu State ---
const isProfileDropdownOpen = ref(false)
const toggleProfileDropdown = () => { isProfileDropdownOpen.value = !isProfileDropdownOpen.value }
const handleLogout = async () => {
  await authStore.logout()
  router.push('/login')
}

// 🛑 3. UPDATED SWITCH TAB LOGIC
const switchTab = (tabName, isFromUrl = false) => {
  currentTab.value = tabName
  isProfileDropdownOpen.value = false

  // Fetch data based on the tab
  if (tabName === 'students') studentsApi.fetchStudents(searchQuery.value, currentPage.value)
  if (tabName === 'halls') hallsApi.fetchHalls()
  if (tabName === 'generate') { hallsApi.fetchHalls(); loadKnownSubjects() }
  if (tabName === 'seating') seatingApi.fetchActivePlans()
  if (tabName === 'report') reportApi.fetchReport()
  if (tabName === 'settings') profileApi.fetchProfile()

  // Tell the browser to save this tab click in its history!
  if (!isFromUrl) {
    router.push({ query: { tab: tabName } })
  }
}

// 🛑 4. WATCH THE URL FOR BACK BUTTON CLICKS
watch(() => route.query.tab, (newTab) => {
  const targetTab = newTab || 'dashboard'
  if (currentTab.value !== targetTab) {
    switchTab(targetTab, true) // true = prevents an infinite loop
  }
})

// --- Generate Seating Working States ---
const selectedSession = ref('') // subject text
const selectedGenerateHallId = ref('')
const isSessionDropdownOpen = ref(false)
const isHallDropdownOpen = ref(false)
const generateErrorMessage = ref('')

const knownSubjects = ref([])
async function loadKnownSubjects() {
  try {
    const res = await api.get('/students/', { params: { page_size: 1000 } })
    const subjects = new Set(res.data.students.map((s) => s.subject))
    knownSubjects.value = Array.from(subjects)
  } catch {
    knownSubjects.value = []
  }
}

const handleGenerateTrigger = async () => {
  generateErrorMessage.value = ''
  if (!selectedSession.value || !selectedGenerateHallId.value) {
    generateErrorMessage.value = 'Please select both an active Exam Session and target Room Hall.'
    return
  }
  const result = await seatingApi.generateSeating(selectedGenerateHallId.value, selectedSession.value)
  if (result.success) {
    await seatingApi.fetchActivePlans()
    selectedHall.value = selectedGenerateHallId.value
    selectedSubject.value = selectedSession.value
    await loadSelectedPlan()
    switchTab('seating')
  } else {
    generateErrorMessage.value = result.message
  }
}

// --- Student Lists tab: search + real backend pagination ---
const searchQuery = ref('')
const currentPage = ref(1)

watch(searchQuery, () => {
  currentPage.value = 1
  studentsApi.fetchStudents(searchQuery.value, 1)
})

const setPage = (p) => {
  if (p >= 1 && p <= studentsApi.totalPages.value) {
    currentPage.value = p
    studentsApi.fetchStudents(searchQuery.value, p)
  }
}
const prevPage = () => setPage(currentPage.value - 1)
const nextPage = () => setPage(currentPage.value + 1)

// --- Exam Hall Table (real data, client-side pagination since hall counts are small) ---
const currentHallPage = ref(1)
const hallsPerPage = 5
const totalHallPages = computed(() => Math.ceil(hallsApi.halls.value.length / hallsPerPage) || 1)
const paginatedHalls = computed(() => hallsApi.halls.value.slice((currentHallPage.value - 1) * hallsPerPage, currentHallPage.value * hallsPerPage))
const hallRangeStart = computed(() => hallsApi.halls.value.length === 0 ? 0 : (currentHallPage.value - 1) * hallsPerPage + 1)
const hallRangeEnd = computed(() => Math.min(currentHallPage.value * hallsPerPage, hallsApi.halls.value.length))
const prevHallPage = () => { if (currentHallPage.value > 1) currentHallPage.value-- }
const nextHallPage = () => { if (currentHallPage.value < totalHallPages.value) currentHallPage.value++ }
const setHallPage = (p) => { if (p >= 1 && p <= totalHallPages.value) currentHallPage.value = p }

// --- Seating Plans tab: hall/subject dropdowns from currently active plans ---
const selectedHall = ref('')
const selectedSubject = ref('')

const availableHalls = computed(() => {
  const seen = new Map()
  seatingApi.activePlans.value.forEach((p) => seen.set(p.hall_id, p.hall_name))
  return Array.from(seen, ([hall_id, hall_name]) => ({ hall_id, hall_name }))
})
const availableSubjectsForSelectedHall = computed(() => {
  return seatingApi.activePlans.value
    .filter((p) => String(p.hall_id) === String(selectedHall.value))
    .map((p) => p.subject)
})

async function loadSelectedPlan() {
  if (selectedHall.value && selectedSubject.value) {
    await seatingApi.fetchPlanGrid(selectedHall.value, selectedSubject.value)
  }
}
watch(() => seatingApi.activePlans.value, (plans) => {
  if (plans.length && !selectedHall.value) {
    selectedHall.value = plans[0].hall_id
    selectedSubject.value = plans[0].subject
    loadSelectedPlan()
  }
})
watch(selectedHall, () => {
  const options = availableSubjectsForSelectedHall.value
  selectedSubject.value = options.length ? options[0] : ''
  loadSelectedPlan()
})
watch(selectedSubject, loadSelectedPlan)

const seatingDesks = computed(() => {
  const flat = []
  seatingApi.grid.value.forEach((row) => {
    row.forEach((cell) => {
      flat.push({
        seatNum: cell ? cell.seat_number : '-',
        studentId: cell && cell.student_id ? cell.student_id : 'Empty',
      })
    })
  })
  return flat
})
const activeHallMeta = computed(() => ({
  total: seatingApi.hall.value ? seatingApi.hall.value.total_capacity : 0,
  rows: seatingApi.hall.value ? seatingApi.hall.value.rows : 0,
  cols: seatingApi.hall.value ? seatingApi.hall.value.columns : 0,
}))

const isExportModalOpen = ref(false)
const selectedExportFormat = ref('PDF')
const launchBrowserPrint = () => { window.print() }
const processExportAction = async () => {
  if (!selectedHall.value || !selectedSubject.value) return
  if (selectedExportFormat.value === 'CSV') {
    await seatingApi.downloadExport('csv', selectedHall.value, selectedSubject.value, {
      inc_numbers: 'true', inc_ids: 'true', inc_details: 'true',
    })
  } else {
    await seatingApi.downloadExport('pdf', selectedHall.value, selectedSubject.value)
  }
  isExportModalOpen.value = false
}

// --- Modal Display Controls ---
const isAddModalOpen = ref(false)
const isEditModalOpen = ref(false)
const isAddHallModalOpen = ref(false)
const currentEditingId = ref(null)
const modalErrorMessage = ref('')

const studentForm = ref({ id: '', name: '', subject: '', class: '' })
const hallForm = ref({ id: null, name: '', rows: '', cols: '' })
const csvFileInput = ref(null)

// --- Student Action Methods ---
const openAddModal = () => {
  modalErrorMessage.value = ''
  studentForm.value = { id: '', name: '', subject: '', class: '' }
  isAddModalOpen.value = true
}
const handleAddStudent = async () => {
  modalErrorMessage.value = ''
  const result = await studentsApi.addStudent({
    student_id: studentForm.value.id,
    student_name: studentForm.value.name,
    subject: studentForm.value.subject,
    class_name: studentForm.value.class,
  })
  if (result.success) {
    isAddModalOpen.value = false
    studentsApi.fetchStudents(searchQuery.value, currentPage.value)
  } else {
    modalErrorMessage.value = result.message
  }
}
const openEditModal = (student) => {
  modalErrorMessage.value = ''
  currentEditingId.value = student.id
  studentForm.value = { id: student.student_id, name: student.name, subject: student.subject, class: student.class_name }
  isEditModalOpen.value = true
}
const handleEditStudent = async () => {
  modalErrorMessage.value = ''
  const result = await studentsApi.editStudent(currentEditingId.value, {
    student_id: studentForm.value.id,
    student_name: studentForm.value.name,
    subject: studentForm.value.subject,
    class_name: studentForm.value.class,
  })
  if (result.success) {
    isEditModalOpen.value = false
    studentsApi.fetchStudents(searchQuery.value, currentPage.value)
  } else {
    modalErrorMessage.value = result.message
  }
}
const handleDeleteStudent = async (id) => {
  if (confirm('Are you sure you want to remove this student record?')) {
    await studentsApi.deleteStudent(id)
    studentsApi.fetchStudents(searchQuery.value, currentPage.value)
  }
}

const triggerFileUpload = () => { csvFileInput.value.click() }
const handleFileSelected = async (event) => {
  const file = event.target.files[0]
  if (!file) return
  const result = await studentsApi.importStudentsCsv(file)
  event.target.value = ''
  if (result.success) {
    let msg = result.message
    if (result.errors && result.errors.length) msg += '\n\n' + result.errors.join('\n')
    alert(msg)
    studentsApi.fetchStudents(searchQuery.value, currentPage.value)
  } else {
    alert(result.message)
  }
}

// --- Hall Action Methods ---
const openAddHallModal = () => {
  modalErrorMessage.value = ''
  hallForm.value = { id: null, name: '', rows: '', cols: '' }
  isAddHallModalOpen.value = true
}
const openEditHallModal = (hall) => {
  modalErrorMessage.value = ''
  hallForm.value = { id: hall.id, name: hall.name, rows: hall.rows, cols: hall.columns }
  isAddHallModalOpen.value = true
}
const handleAddHall = async () => {
  modalErrorMessage.value = ''
  const result = await hallsApi.saveHall({
    hall_id: hallForm.value.id,
    name: hallForm.value.name,
    rows: hallForm.value.rows,
    columns: hallForm.value.cols,
  })
  if (result.success) {
    isAddHallModalOpen.value = false
    hallsApi.fetchHalls()
  } else {
    modalErrorMessage.value = result.message
  }
}
const handleDeleteHall = async (hall) => {
  if (confirm(`Delete ${hall.name}? This cannot be undone.`)) {
    await hallsApi.deleteHall(hall.id)
    hallsApi.fetchHalls()
  }
}

// --- Settings tab ---
const profile = computed(() => profileApi.profile.value)
const passwordForm = ref({ current: '', new: '', confirm: '' })
const profileAlertMessage = ref('')
const profileAlertType = ref('success')
const passwordAlertMessage = ref('')
const passwordAlertType = ref('success')

const handleUpdateProfile = async () => {
  const result = await profileApi.updateProfile({
    first_name: profile.value.first_name,
    last_name: profile.value.last_name,
    email: profile.value.email,
  })
  profileAlertType.value = result.success ? 'success' : 'error'
  profileAlertMessage.value = result.success ? 'Profile updated successfully!' : result.message
  setTimeout(() => { profileAlertMessage.value = '' }, 4000)
}
const handleUpdatePassword = async () => {
  if (!passwordForm.value.current || !passwordForm.value.new || !passwordForm.value.confirm) {
    passwordAlertType.value = 'error'
    passwordAlertMessage.value = 'Please complete all password fields.'
    return
  }
  if (passwordForm.value.new.length < 8) {
    passwordAlertType.value = 'error'
    passwordAlertMessage.value = 'New password must be at least 8 characters.'
    return
  }
  if (passwordForm.value.new !== passwordForm.value.confirm) {
    passwordAlertType.value = 'error'
    passwordAlertMessage.value = 'New password and confirmation do not match.'
    return
  }
  const result = await profileApi.changePassword({
    current_password: passwordForm.value.current,
    new_password: passwordForm.value.new,
  })
  passwordAlertType.value = result.success ? 'success' : 'error'
  passwordAlertMessage.value = result.success ? 'Password changed! Please log in again next time.' : result.message
  if (result.success) passwordForm.value = { current: '', new: '', confirm: '' }
  setTimeout(() => { passwordAlertMessage.value = '' }, 4000)
}

// --- Report tab: export the real fetched report data as CSV client-side ---
const handleExportReport = () => {
  const report = reportApi.report.value
  if (!report) return
  let csv = 'Hall,Total Capacity,Active Plans,Occupied Seats\n'
  report.halls.forEach((h) => {
    csv += `${h.hall_name},${h.total_capacity},${h.active_plans},${h.occupied_seats}\n`
  })
  const blob = new Blob([csv], { type: 'text/csv' })
  const url = window.URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = 'report.csv'
  document.body.appendChild(link)
  link.click()
  document.body.removeChild(link)
  window.URL.revokeObjectURL(url)
}

// 🛑 5. ON LOAD, OPEN THE TAB IN THE URL
onMounted(() => {
  const initialTab = route.query.tab || 'dashboard'
  switchTab(initialTab, true)
})
</script>

<template>
  <div class="h-screen w-screen bg-white flex font-sans text-black antialiased select-none overflow-hidden">

    <aside class="w-64 bg-[#E5FCFE] border-r border-cyan-100 flex flex-col items-center py-6 shrink-0 text-black h-full sticky top-0">
      <div class="flex items-center gap-3 px-5 mb-10 w-full justify-start">
        <img :src="logo" alt="Logo" class="w-11 h-11 rounded-xl object-contain bg-white p-0.5 shadow-sm border border-cyan-100" />
        <span class="font-black text-xs text-black tracking-tight leading-tight uppercase">
          Exam Hall<br><span class="text-black font-medium lowercase">generator</span>
        </span>
      </div>
      <nav class="w-full flex-1 px-2.5 space-y-1">
        <button @click="switchTab('dashboard')" :class="['w-full flex items-center gap-3.5 px-4 py-3 rounded-xl font-bold text-sm transition-all duration-200 outline-none text-left text-slate-700', currentTab === 'dashboard' ? 'bg-[#bdf0ff] text-black' : 'hover:bg-cyan-50/50']"><span>📊</span> Dashboard</button>
        <button @click="switchTab('students')" :class="['w-full flex items-center gap-3.5 px-4 py-3 rounded-xl font-bold text-sm transition-all duration-200 outline-none text-left text-slate-700', currentTab === 'students' ? 'bg-[#bdf0ff] text-black' : 'hover:bg-cyan-50/50']"><span>👤</span> Student Lists</button>
        <button @click="switchTab('halls')" :class="['w-full flex items-center gap-3.5 px-4 py-3 rounded-xl font-bold text-sm transition-all duration-200 outline-none text-left text-slate-700', currentTab === 'halls' ? 'bg-[#bdf0ff] text-black' : 'hover:bg-cyan-50/50']"><span>🏫</span> Exam Hall Management</button>
        <button @click="switchTab('generate')" :class="['w-full flex items-center gap-3.5 px-4 py-3 rounded-xl font-bold text-sm transition-all duration-200 outline-none text-left text-slate-700', currentTab === 'generate' ? 'bg-[#bdf0ff] text-black' : 'hover:bg-cyan-50/50']"><span>🎲</span> Generate Seating</button>
        <button @click="switchTab('seating')" :class="['w-full flex items-center gap-3.5 px-4 py-3 rounded-xl font-bold text-sm transition-all duration-200 outline-none text-left text-slate-700', currentTab === 'seating' ? 'bg-[#bdf0ff] text-black' : 'hover:bg-cyan-50/50']"><span>📅</span> Seating Plans</button>
        <button @click="switchTab('report')" :class="['w-full flex items-center gap-3.5 px-4 py-3 rounded-xl font-bold text-sm duration-200 outline-none text-left text-slate-700', currentTab === 'report' ? 'bg-[#bdf0ff] text-black' : 'hover:bg-cyan-50/50']"><span>📋</span> Report</button>
        <button @click="switchTab('settings')" :class="['w-full flex items-center gap-3.5 px-4 py-3 rounded-xl font-bold text-sm duration-200 outline-none text-left text-slate-700', currentTab === 'settings' ? 'bg-[#bdf0ff] text-black' : 'hover:bg-cyan-50/50']"><span>⚙️</span> Settings</button>
      </nav>
    </aside>

    <div class="flex-1 flex flex-col min-w-0 h-full overflow-hidden relative text-black">

      <header class="bg-[#ccf2f4] h-16 px-8 flex items-center justify-between border-b border-cyan-200 shrink-0 relative z-30 shadow-sm">
        <div class="flex items-center gap-3">
          <svg class="w-5 h-5 text-slate-700" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2.5"><path stroke-linecap="round" stroke-linejoin="round" d="M4 6h16M4 12h16M4 18h16" /></svg>
          <span class="text-slate-800 font-bold text-base">
            {{ tabTitles[currentTab] || 'Exam Hall Seating System' }}
          </span>
        </div>

        <div class="relative">
          <button @click="toggleProfileDropdown" class="flex items-center gap-3 text-black font-medium text-sm transition-opacity hover:opacity-95">
            <span class="font-bold text-slate-700">Welcome, {{ authStore.username || 'Exam Officer' }}</span>
            <div class="w-9 h-9 bg-black rounded-full flex items-center justify-center border-2 border-white shadow-sm overflow-hidden text-white">
              <svg class="w-6 h-6" fill="currentColor" viewBox="0 0 24 24"><path d="M12 12c2.21 0 4-1.79 4-4s-1.79-4-4-4-4 1.79-4 4 1.79 4 4 4zm0 2c-2.67 0-8 1.34-8 4v2h16v-2c0-2.66-5.33-4-8-4z" /></svg>
            </div>
          </button>
          <div v-if="isProfileDropdownOpen" class="absolute right-0 mt-2 w-56 bg-[#dbf6fc] border border-cyan-200 rounded-xl shadow-xl p-3 animate-fade">
            <button @click="handleLogout" class="w-full text-left font-bold text-xs text-black flex items-center gap-2 hover:text-red-500 transition-colors">🚪 Log out</button>
          </div>
        </div>
      </header>

      <div class="bg-[#e0f7fa]/40 border-b border-slate-100 px-8 py-2.5 text-xs font-bold text-slate-500 text-left capitalize shrink-0">
        Dashboard / {{ tabTitles[currentTab] }}
      </div>

      <main class="flex-1 p-10 overflow-y-auto bg-slate-50 text-black">

        <div v-if="currentTab === 'dashboard'" class="animate-fade text-left max-w-5xl mx-auto">
          <h1 class="text-3xl font-black text-slate-800 mb-1">Welcome back, Exam Officer!</h1>
          <p class="text-sm text-slate-500 mb-6 font-medium">Manage your exam seating efficiently.</p>
          <hr class="border-slate-200 mb-8" />

          <div class="grid grid-cols-1 md:grid-cols-2 gap-8 max-w-4xl">
            <div class="bg-white border border-slate-200 rounded-2xl shadow-md overflow-hidden flex flex-col justify-between transition-all hover:shadow-lg">
              <div class="p-6 flex items-start gap-4 bg-[#cffafe]/40 border-b border-slate-100">
                <span class="text-4xl">👤</span>
                <div>
                  <h3 class="font-black text-slate-800 text-lg uppercase tracking-tight">Student Lists</h3>
                  <p class="text-xs text-slate-500 mt-0.5">Add / Edit / Upload Students</p>
                </div>
              </div>
              <div class="p-6 bg-slate-50/50 text-center">
                <button @click="switchTab('students')" class="bg-[#79cbd4] hover:bg-cyan-500 hover:scale-105 active:scale-95 text-white font-bold text-xs px-10 py-3 rounded-xl shadow transition-all duration-200">Manage Students</button>
              </div>
            </div>

            <div class="bg-white border border-slate-200 rounded-2xl shadow-md overflow-hidden flex flex-col justify-between transition-all hover:shadow-lg">
              <div class="p-6 flex items-start gap-4 bg-[#cffafe]/40 border-b border-slate-100">
                <span class="text-4xl">🏫</span>
                <div>
                  <h3 class="font-black text-slate-800 text-lg uppercase tracking-tight">Exam Hall Management</h3>
                  <p class="text-xs text-slate-500 mt-0.5">Add Hall & Seat Capacity</p>
                </div>
              </div>
              <div class="p-6 bg-slate-50/50 text-center">
                <button @click="switchTab('halls')" class="bg-[#79cbd4] hover:bg-cyan-500 hover:scale-105 active:scale-95 text-white font-bold text-xs px-10 py-3 rounded-xl shadow transition-all duration-200">Manage Halls</button>
              </div>
            </div>

            <div class="bg-white border border-slate-200 rounded-2xl shadow-md overflow-hidden flex flex-col justify-between transition-all hover:shadow-lg">
              <div class="p-6 flex items-start gap-4 bg-[#cffafe]/40 border-b border-slate-100">
                <span class="text-4xl">🎲</span>
                <div>
                  <h3 class="font-black text-slate-800 text-lg uppercase tracking-tight">Generate Seating Plan</h3>
                  <p class="text-xs text-slate-500 mt-0.5">Random Allocation & Spacing Rules</p>
                </div>
              </div>
              <div class="p-6 bg-slate-50/50 text-center">
                <button @click="switchTab('generate')" class="bg-[#79cbd4] hover:bg-cyan-500 hover:scale-105 active:scale-95 text-white font-bold text-xs px-10 py-3 rounded-xl shadow transition-all duration-200">Generate Plan</button>
              </div>
            </div>

            <div class="bg-white border border-slate-200 rounded-2xl shadow-md overflow-hidden flex flex-col justify-between transition-all hover:shadow-lg">
              <div class="p-6 flex items-start gap-4 bg-[#cffafe]/40 border-b border-slate-100">
                <span class="text-4xl">🖨️</span>
                <div>
                  <h3 class="font-black text-slate-800 text-lg uppercase tracking-tight">View/ Print Seating Plan</h3>
                  <p class="text-xs text-slate-500 mt-0.5">Export PDF / Print Layout</p>
                </div>
              </div>
              <div class="p-6 bg-slate-50/50 text-center">
                <button @click="switchTab('seating')" class="bg-[#79cbd4] hover:bg-cyan-500 hover:scale-105 active:scale-95 text-white font-bold text-xs px-10 py-3 rounded-xl shadow transition-all duration-200">View / Print</button>
              </div>
            </div>
          </div>
        </div>

        <div v-else-if="currentTab === 'students'" class="animate-fade text-left max-w-6xl mx-auto">
          <div class="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4 mb-6">
            <h2 class="text-2xl font-extrabold text-slate-800 tracking-tight">Student Lists</h2>
            <div class="flex items-center gap-3 w-full sm:w-auto">
              <button @click="openAddModal" class="flex items-center gap-1.5 bg-[#cdebf3] border border-[#b2e0ec] text-slate-800 font-bold text-sm px-4 py-2 rounded-xl shadow-sm transition-all hover:bg-[#bee4ee] active:scale-95">
                <span>＋</span> Add Student
              </button>
              <input ref="csvFileInput" type="file" accept=".csv" class="hidden" @change="handleFileSelected" />
              <button @click="triggerFileUpload" class="flex items-center gap-1.5 bg-white border border-slate-200 text-slate-700 font-bold text-sm px-4 py-2 rounded-xl shadow-sm transition-all hover:bg-slate-50 active:scale-95">
                <span>📤</span> Upload Files
              </button>
            </div>
          </div>

          <div class="flex flex-wrap items-center gap-4 mb-6">
            <div class="relative w-full sm:max-w-xs shadow-sm rounded-xl overflow-hidden bg-white border border-slate-200">
              <span class="absolute left-4 top-2 text-slate-400">🔍</span>
              <input v-model="searchQuery" type="text" placeholder="Search...." class="w-full bg-transparent pl-11 pr-4 py-2 text-sm outline-none font-medium text-slate-800 placeholder-slate-400" />
            </div>
          </div>

          <div class="bg-white rounded-2xl border border-slate-200 shadow-xl overflow-hidden">
            <table class="w-full text-left border-collapse text-sm">
              <thead>
                <tr class="bg-[#d7f3f9] border-b border-cyan-200 text-slate-800 font-bold">
                  <th class="p-4 border-r border-cyan-100 text-center w-32">Student ID</th>
                  <th class="p-4 border-r border-cyan-100">Name</th>
                  <th class="p-4 border-r border-cyan-100">Subject</th>
                  <th class="p-4 border-r border-cyan-100 text-center w-28">Class</th>
                  <th class="p-4 border-r border-cyan-100 text-center w-28">Current Seat</th>
                  <th class="p-4 text-center w-36">Actions</th>
                </tr>
              </thead>
              <tbody class="divide-y divide-slate-100 font-semibold text-slate-700 text-xs">
                <tr v-if="studentsApi.isLoading.value">
                  <td colspan="6" class="p-6 text-center text-slate-400">Loading students...</td>
                </tr>
                <tr v-else-if="studentsApi.students.value.length === 0">
                  <td colspan="6" class="p-6 text-center text-slate-400">No students found.</td>
                </tr>
                <tr v-for="(student, idx) in studentsApi.students.value" :key="student.id" :class="idx % 2 === 1 ? 'bg-[#e0f7fa]/20' : 'bg-white'">
                  <td class="p-4 border-r border-slate-100 text-center font-bold text-slate-600">{{ student.student_id }}</td>
                  <td class="p-4 border-r border-slate-100 font-bold text-slate-800 text-sm">{{ student.name }}</td>
                  <td class="p-4 border-r border-slate-100 text-slate-600">{{ student.subject }}</td>
                  <td class="p-4 border-r border-slate-100 text-center text-slate-600 font-bold">{{ student.class_name }}</td>
                  <td class="p-4 border-r border-slate-100 text-center text-cyan-700 font-extrabold text-sm bg-cyan-50/20">
                    {{ student.seat ? String(student.seat).padStart(2, '0') : '--' }}
                  </td>
                  <td class="p-4 text-center">
                    <div class="flex items-center justify-center gap-2">
                      <button @click="openEditModal(student)" class="flex items-center gap-1 bg-slate-100 border border-slate-200 text-slate-700 font-bold px-3 py-1.5 rounded-lg text-[11px] hover:bg-slate-200 transition-colors">📝 Edit</button>
                      <button @click="handleDeleteStudent(student.id)" class="bg-red-50 border border-red-200 text-red-600 p-1.5 rounded-lg hover:bg-red-100 transition-colors">🗑️</button>
                    </div>
                  </td>
                </tr>
              </tbody>
            </table>

            <div class="bg-slate-50 border-t border-slate-100 px-6 py-4 flex items-center justify-between text-xs font-bold text-slate-500">
              <span>Showing {{ studentsApi.students.value.length }} of {{ studentsApi.totalCount.value }} entries</span>
              <div class="flex items-center gap-1">
                <button @click="prevPage" :disabled="currentPage === 1" class="px-3 py-2 rounded-lg bg-white border border-slate-200 text-slate-700 transition-colors hover:bg-slate-50 disabled:opacity-50">Previous</button>
                <button v-for="page in studentsApi.totalPages.value" :key="page" @click="setPage(page)" :class="['w-8 h-8 flex items-center justify-center rounded-lg border font-extrabold transition-all', currentPage === page ? 'bg-[#79cbd4] border-[#79cbd4] text-white' : 'bg-white border-slate-200 text-slate-700 hover:bg-slate-50']">{{ page }}</button>
                <button @click="nextPage" :disabled="currentPage === studentsApi.totalPages.value" class="px-3 py-2 rounded-lg bg-white border border-slate-200 text-slate-700 transition-colors hover:bg-slate-50 disabled:opacity-50">Next</button>
              </div>
            </div>
          </div>
        </div>

        <div v-else-if="currentTab === 'halls'" class="animate-fade text-left max-w-5xl mx-auto">
          <div class="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4 mb-6">
            <h2 class="text-2xl font-extrabold text-slate-800 tracking-tight">Exam Hall Management</h2>
            <button @click="openAddHallModal" class="flex items-center gap-1.5 bg-[#cdebf3] border border-[#b2e0ec] text-slate-800 font-bold text-sm px-4 py-2 rounded-xl shadow-sm transition-all hover:bg-[#bee4ee] active:scale-95">
              <span>＋</span> Add Hall
            </button>
          </div>

          <div class="bg-white border border-slate-200 rounded-2xl shadow-xl p-6">
            <h3 class="text-2xl font-bold text-slate-800 tracking-tight mb-4 font-serif">Exam Hall</h3>

            <div class="border border-slate-200 rounded-xl overflow-hidden shadow-sm">
              <table class="w-full text-left border-collapse text-sm">
                <thead>
                  <tr class="bg-[#d7f3f9] border-b border-cyan-200 text-slate-800 font-bold">
                    <th class="p-4 border-r border-cyan-100 w-1/4">Hall Name</th>
                    <th class="p-4 border-r border-cyan-100 text-center w-1/5">Total Seats</th>
                    <th class="p-4 border-r border-cyan-100 text-center w-1/5">Rows</th>
                    <th class="p-4 border-r border-cyan-100 text-center w-1/5">Columns</th>
                    <th class="p-4 text-center w-1/5">Actions</th>
                  </tr>
                </thead>
                <tbody class="divide-y divide-slate-100 font-semibold text-slate-700 text-xs">
                  <tr v-if="hallsApi.isLoading.value">
                    <td colspan="5" class="p-6 text-center text-slate-400">Loading halls...</td>
                  </tr>
                  <tr v-else-if="hallsApi.halls.value.length === 0">
                    <td colspan="5" class="p-6 text-center text-slate-400">No exam halls yet. Click "Add Hall" to create one.</td>
                  </tr>
                  <tr v-for="(hall, idx) in paginatedHalls" :key="hall.id" :class="idx % 2 === 1 ? 'bg-[#e0f7fa]/20' : 'bg-white'">
                    <td class="p-4 border-r border-slate-100 font-bold text-slate-800 text-sm">{{ hall.name }}</td>
                    <td class="p-4 border-r border-slate-100 text-center text-slate-600 font-bold">{{ hall.total_capacity }}</td>
                    <td class="p-4 border-r border-slate-100 text-center text-slate-600">{{ hall.rows }}</td>
                    <td class="p-4 border-r border-slate-100 text-center text-slate-600">{{ hall.columns }}</td>
                    <td class="p-4 text-center">
                      <div class="flex items-center justify-center gap-2">
                        <button @click="openEditHallModal(hall)" class="flex items-center gap-1 bg-slate-100 border border-slate-200 text-slate-700 font-bold px-3 py-1.5 rounded-lg text-[11px] hover:bg-slate-200 transition-colors">📝 Edit</button>
                        <button @click="handleDeleteHall(hall)" class="bg-red-50 border border-red-200 text-red-600 p-1.5 rounded-lg hover:bg-red-100 transition-colors">🗑️</button>
                      </div>
                    </td>
                  </tr>
                </tbody>
              </table>

              <div class="bg-slate-50 border-t border-slate-100 px-6 py-4 flex items-center justify-between text-xs font-bold text-slate-400">
                <span>Showing {{ hallRangeStart }} to {{ hallRangeEnd }} of {{ hallsApi.halls.value.length }} entries</span>
                <div class="flex items-center gap-1">
                  <button @click="prevHallPage" :disabled="currentHallPage === 1" class="px-2.5 py-1.5 text-slate-700 bg-white border border-slate-200 rounded-lg hover:bg-slate-50 disabled:opacity-40 disabled:cursor-not-allowed text-xs transition-colors">Prev</button>
                  <button v-for="page in totalHallPages" :key="page" @click="setHallPage(page)" :class="['w-8 h-8 flex items-center justify-center rounded-lg border font-extrabold transition-all duration-150', currentHallPage === page ? 'border-[#79cbd4] bg-[#bdf0ff] text-slate-800' : 'border-slate-200 bg-white text-slate-700 hover:bg-slate-50']">{{ page }}</button>
                  <button @click="nextHallPage" :disabled="currentHallPage === totalHallPages" :class="['px-3 py-1.5 flex items-center gap-1 rounded-lg border text-xs font-bold transition-all', currentHallPage === totalHallPages ? 'border-slate-200 bg-white text-slate-300 cursor-not-allowed' : 'border-slate-300 bg-white text-slate-700 hover:bg-slate-50']">Next ➔</button>
                </div>
              </div>
            </div>
          </div>
        </div>

        <div v-if="currentTab === 'generate'" class="animate-fade text-left max-w-5xl mx-auto">
          <div class="mb-6">
            <h2 class="text-3xl font-bold text-slate-800 tracking-tight font-sans">Generate Seating Plan</h2>
            <p class="text-sm text-slate-400 font-medium mt-1">Customize and generate a seating plan for your exam session</p>
          </div>

          <div class="bg-white border border-slate-200 rounded-2xl shadow-xl p-10 relative min-h-[440px] flex flex-col justify-between">
            <div class="space-y-8 max-w-2xl">
              <h3 class="text-2xl font-black text-slate-800 tracking-tight pb-3 border-b border-slate-200">Generate Seating Plan</h3>

              <p v-if="generateErrorMessage" class="text-red-500 text-sm font-semibold">{{ generateErrorMessage }}</p>

              <div class="relative">
                <label class="block text-slate-800 font-extrabold text-lg mb-2">Exam Session (Subject):</label>
                <button @click="isSessionDropdownOpen = !isSessionDropdownOpen; isHallDropdownOpen = false" type="button" class="w-full flex items-center justify-between bg-white border border-slate-300 rounded-xl px-4 py-3.5 text-slate-700 font-medium text-base focus:outline-none shadow-sm transition-colors hover:bg-slate-50">
                  <span :class="{ 'text-slate-300': !selectedSession }">{{ selectedSession || 'Select Subject' }}</span>
                  <svg class="w-5 h-5 text-slate-600 transition-transform duration-200" :class="{ 'rotate-180': isSessionDropdownOpen }" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2.5"><path stroke-linecap="round" stroke-linejoin="round" d="m19.5 8.25-7.5 7.5-7.5-7.5" /></svg>
                </button>
                <Transition name="dropdown-scale">
                  <ul v-if="isSessionDropdownOpen" class="absolute z-40 mt-1.5 w-full bg-white border border-slate-200 rounded-xl shadow-xl overflow-hidden divide-y divide-slate-100 origin-top text-sm">
                    <li v-if="knownSubjects.length === 0" class="px-4 py-3 text-slate-400">No students added yet</li>
                    <li v-for="subj in knownSubjects" :key="subj" @click="selectedSession = subj; isSessionDropdownOpen = false" class="px-4 py-3 text-slate-700 hover:bg-cyan-50/50 cursor-pointer transition-colors">{{ subj }}</li>
                  </ul>
                </Transition>
              </div>

              <div class="relative">
                <label class="block text-slate-800 font-extrabold text-lg mb-2">Select Hall:</label>
                <button @click="isHallDropdownOpen = !isHallDropdownOpen; isSessionDropdownOpen = false" type="button" class="w-full flex items-center justify-between bg-white border border-slate-300 rounded-xl px-4 py-3.5 text-slate-700 font-medium text-base focus:outline-none shadow-sm transition-colors hover:bg-slate-50">
                  <span :class="{ 'text-slate-300': !selectedGenerateHallId }">{{ hallsApi.halls.value.find(h => h.id === selectedGenerateHallId)?.name || 'Select Hall' }}</span>
                  <svg class="w-5 h-5 text-slate-600 transition-transform duration-200" :class="{ 'rotate-180': isHallDropdownOpen }" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2.5"><path stroke-linecap="round" stroke-linejoin="round" d="m19.5 8.25-7.5 7.5-7.5-7.5" /></svg>
                </button>
                <Transition name="dropdown-scale">
                  <ul v-if="isHallDropdownOpen" class="absolute z-40 mt-1.5 w-full bg-white border border-slate-200 rounded-xl shadow-xl overflow-hidden divide-y divide-slate-100 origin-top text-sm">
                    <li v-if="hallsApi.halls.value.length === 0" class="px-4 py-3 text-slate-400">No halls created yet</li>
                    <li v-for="hall in hallsApi.halls.value" :key="hall.id" @click="selectedGenerateHallId = hall.id; isHallDropdownOpen = false" class="px-4 py-3 text-slate-700 hover:bg-cyan-50/50 cursor-pointer transition-colors">{{ hall.name }} ({{ hall.total_capacity }} seats)</li>
                  </ul>
                </Transition>
              </div>
            </div>

            <div class="flex justify-end pt-6">
              <button @click="handleGenerateTrigger" type="button" class="flex items-center gap-2 bg-[#79cbd4] border border-[#61b8c1] text-slate-900 font-black text-sm px-8 py-3.5 rounded-xl shadow transition-all hover:scale-105 active:scale-95">
                <span>📑</span> Generate
              </button>
            </div>
          </div>
        </div>

        <div v-else-if="currentTab === 'seating'" class="animate-fade text-left max-w-7xl mx-auto">
          <div class="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4 mb-6">
            <div>
              <h2 class="text-3xl font-black text-slate-800 tracking-tight font-sans">Seating Plans</h2>
              <p class="text-xs font-bold text-slate-400 mt-1">Select customizable criteria filters to toggle active visual layouts maps.</p>
            </div>
            <div class="flex items-center gap-2">
              <button @click="switchTab('generate')" class="flex items-center gap-1.5 bg-white border border-slate-200 text-slate-700 shadow-sm font-bold text-xs px-4 py-2 rounded-xl hover:bg-slate-50 transition-all">🔄 Regenerate</button>
              <button @click="launchBrowserPrint" class="flex items-center gap-1.5 bg-white border border-slate-200 text-slate-700 shadow-sm font-bold text-xs px-4 py-2 rounded-xl hover:bg-slate-50 transition-all">🖨️ Print</button>
              <button @click="isExportModalOpen = true" class="flex items-center gap-1.5 bg-white border border-slate-200 text-slate-700 shadow-sm font-bold text-xs px-4 py-2 rounded-xl hover:bg-slate-50 transition-all">📥 Export</button>
            </div>
          </div>

          <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 mb-8 text-xs font-bold text-black print:hidden">
            <div class="bg-white border border-slate-300 rounded-xl px-4 py-2.5 shadow-sm flex flex-col justify-center">
              <span class="text-[10px] text-slate-400 uppercase font-bold">Target Room:</span>
              <select v-model="selectedHall" class="font-black bg-transparent border-none outline-none w-full text-slate-800 p-0 mt-0.5 cursor-pointer">
                <option v-if="availableHalls.length === 0" value="">No active plans yet</option>
                <option v-for="h in availableHalls" :key="h.hall_id" :value="h.hall_id">{{ h.hall_name }}</option>
              </select>
            </div>
            <div class="bg-white border border-slate-300 rounded-xl px-4 py-2.5 shadow-sm flex flex-col justify-center">
              <span class="text-[10px] text-slate-400 uppercase font-bold">Exam Session:</span>
              <select v-model="selectedSubject" class="font-black bg-transparent border-none outline-none w-full text-slate-800 p-0 mt-0.5 cursor-pointer">
                <option v-for="s in availableSubjectsForSelectedHall" :key="s" :value="s">{{ s }}</option>
              </select>
            </div>
            <div class="bg-white border border-slate-300 rounded-xl px-4 py-3 shadow-sm flex items-center justify-start gap-2">
              <span class="text-sm font-bold text-slate-900">Total Seats:</span>
              <span class="text-sm font-black text-slate-800">{{ activeHallMeta.total }}</span>
            </div>
            <div class="bg-white border border-slate-300 rounded-xl px-4 py-3 shadow-sm flex items-center justify-start gap-2">
              <span class="text-sm font-bold text-slate-900">Generated:</span>
              <span class="text-sm font-black text-slate-800">{{ seatingApi.generatedAt.value ? new Date(seatingApi.generatedAt.value).toLocaleDateString() : '—' }}</span>
            </div>
          </div>

          <div v-if="availableHalls.length === 0" class="text-center text-slate-400 font-bold text-sm py-10 print:hidden">
            No seating plans are currently active. Go to "Generate Seating" to create one.
          </div>

          <div v-else class="relative w-full">

            <div class="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start print:hidden">
              <div class="lg:col-span-9 bg-white border border-slate-200 rounded-3xl p-8 shadow-md">
                <div class="w-52 bg-[#ccf2f4]/60 border border-cyan-200 text-slate-800 font-bold text-center text-xs py-2 rounded-xl mx-auto mb-10">Teacher Desk</div>
                <div class="grid gap-x-4 gap-y-5" :style="{ gridTemplateColumns: `repeat(${activeHallMeta.cols}, minmax(0, 1fr))` }">
                  <div v-for="desk in seatingDesks" :key="desk.seatNum" class="bg-white border border-cyan-100 rounded-xl p-2.5 text-center shadow-sm flex flex-col justify-between items-center h-20 min-w-0">
                    <div class="text-slate-800 font-black text-xs leading-none">{{ desk.seatNum }}</div>
                    <div class="text-[10px] text-slate-900 font-black tracking-tight w-full py-1 bg-slate-50 border border-slate-100 rounded-md truncate">{{ desk.studentId }}</div>
                  </div>
                </div>
              </div>
              <div class="lg:col-span-3 bg-[#e5fcfe]/30 border border-cyan-100 rounded-2xl p-5 shadow-sm space-y-4">
                <h4 class="font-black text-slate-800 text-sm border-b border-cyan-100 pb-2.5">Seating Plan Info</h4>
                <div class="space-y-3.5 text-xs font-bold text-slate-600">
                  <div class="flex justify-between items-center"><span>Hall:</span> <span class="text-slate-900 font-extrabold">{{ seatingApi.hall.value ? seatingApi.hall.value.name : '—' }}</span></div>
                  <div class="flex justify-between items-center"><span>Subject:</span> <span class="text-slate-900 font-extrabold">{{ seatingApi.subject.value || '—' }}</span></div>
                  <div class="flex justify-between items-center"><span>Rows:</span> <span class="text-slate-900 font-extrabold">{{ activeHallMeta.rows }}</span></div>
                  <div class="flex justify-between items-center"><span>Columns:</span> <span class="text-slate-900 font-extrabold">{{ activeHallMeta.cols }}</span></div>
                  <div class="flex justify-between items-center pt-2.5 border-t border-cyan-100/60"><span>Total Seats:</span> <span class="text-slate-900 font-extrabold">{{ activeHallMeta.total }}</span></div>
                </div>
              </div>
            </div>

            <div class="hidden print:block w-full bg-white text-black font-sans absolute top-0 left-0 m-0 p-0">
              <div class="text-center border-b-2 border-black pb-3 mb-6">
                <h1 class="text-2xl font-bold text-black mb-2">
                  Seating Plan - {{ seatingApi.hall.value ? seatingApi.hall.value.name : '' }} ({{ seatingApi.subject.value || 'N/A' }})
                </h1>
                <p class="text-sm font-medium text-gray-700">
                  Total Seats: {{ activeHallMeta.total }} | Rows: {{ activeHallMeta.rows }} | Columns: {{ activeHallMeta.cols }} | Generated: {{ seatingApi.generatedAt.value ? new Date(seatingApi.generatedAt.value).toLocaleString('en-CA', { year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', hour12: false }).replace(',', '') : new Date().toLocaleString('en-CA', { year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', hour12: false }).replace(',', '') }}
                </p>
              </div>

              <div class="grid gap-y-6 gap-x-2 w-full mx-auto" :style="{ gridTemplateColumns: `repeat(${activeHallMeta.cols}, minmax(0, 1fr))` }">
                <div v-for="desk in seatingDesks" :key="desk.seatNum" class="flex flex-col items-center justify-center border border-gray-400 p-2 text-center h-20 break-inside-avoid">
                  <span class="text-sm font-semibold text-gray-600 mb-1 border-b border-gray-300 w-full pb-1">
                    Seat {{ desk.seatNum }}
                  </span>
                  <span class="text-lg font-bold text-black tracking-widest mt-1">
                    {{ desk.studentId !== 'Empty' ? desk.studentId : '' }}
                  </span>
                </div>
              </div>
            </div>

          </div>
        </div>

        <div v-else-if="currentTab === 'report'" class="animate-fade text-left max-w-6xl mx-auto">
          <div class="flex justify-between items-center mb-6">
            <h2 class="text-2xl font-black text-slate-800 tracking-tight font-sans">Reports</h2>
            <button @click="handleExportReport" :disabled="!reportApi.report.value" class="flex items-center gap-1.5 bg-[#7ecbc5] border border-[#6bb1ab] text-white font-bold text-xs px-4 py-2 rounded-lg shadow-sm transition-all hover:bg-[#68b5af] active:scale-95 disabled:opacity-50">
              <span>📤</span> Export Report
            </button>
          </div>

          <div v-if="reportApi.isLoading.value" class="text-center text-slate-400 font-bold py-10">Loading report...</div>

          <template v-else-if="reportApi.report.value">
            <div class="grid grid-cols-2 lg:grid-cols-4 gap-4 mb-8">
              <div class="bg-[#d7f3f6]/40 border-2 border-[#b5e6e9] rounded-xl p-4 flex items-center gap-4 shadow-sm">
                <div class="text-3xl text-slate-700">🎓</div>
                <div>
                  <div class="text-[11px] font-black text-slate-800 uppercase tracking-tight">Total Students</div>
                  <div class="text-2xl font-black text-slate-900 mt-0.5">{{ reportApi.report.value.total_students }}</div>
                </div>
              </div>
              <div class="bg-[#d7f3f6]/40 border-2 border-[#b5e6e9] rounded-xl p-4 flex items-center gap-4 shadow-sm">
                <div class="text-3xl text-slate-700">🏫</div>
                <div>
                  <div class="text-[11px] font-black text-slate-800 uppercase tracking-tight">Total Halls</div>
                  <div class="text-2xl font-black text-slate-900 mt-0.5">{{ reportApi.report.value.total_halls }}</div>
                </div>
              </div>
              <div class="bg-[#d7f3f6]/40 border-2 border-[#b5e6e9] rounded-xl p-4 flex items-center gap-4 shadow-sm">
                <div class="text-3xl text-slate-700">📅</div>
                <div>
                  <div class="text-[11px] font-black text-slate-800 uppercase tracking-tight">Currently Active Plans</div>
                  <div class="text-2xl font-black text-slate-900 mt-0.5">{{ reportApi.report.value.currently_active_plans }}</div>
                </div>
              </div>
              <div class="bg-[#d7f3f6]/40 border-2 border-[#b5e6e9] rounded-xl p-4 flex items-center gap-4 shadow-sm">
                <div class="text-3xl text-slate-700">📥</div>
                <div>
                  <div class="text-[11px] font-black text-slate-800 uppercase tracking-tight">Plans Ever Generated</div>
                  <div class="text-2xl font-black text-slate-900 mt-0.5">{{ reportApi.report.value.total_seating_plans_ever_generated }}</div>
                </div>
              </div>
            </div>

            <div class="bg-white border-2 border-slate-200 rounded-xl overflow-hidden shadow-md">
              <div class="bg-slate-50 border-b border-slate-100 px-5 py-3">
                <h3 class="font-black text-slate-800 text-sm tracking-tight">Halls Overview (Currently Active Plans)</h3>
              </div>
              <table class="w-full text-left border-collapse text-xs font-semibold">
                <thead>
                  <tr class="bg-[#d4f2f6] border-b border-cyan-100 text-slate-800 font-bold text-xs">
                    <th class="p-3.5 border-r border-cyan-100/60 w-1/4">Hall</th>
                    <th class="p-3.5 border-r border-cyan-100/60 w-1/4">Total Capacity</th>
                    <th class="p-3.5 border-r border-cyan-100/60 w-1/4">Active Plans</th>
                    <th class="p-3.5 w-1/4">Occupied Seats</th>
                  </tr>
                </thead>
                <tbody class="divide-y divide-slate-100 text-slate-600">
                  <tr v-if="reportApi.report.value.halls.length === 0">
                    <td colspan="4" class="p-4 text-center text-slate-400">No exam halls yet.</td>
                  </tr>
                  <tr v-for="row in reportApi.report.value.halls" :key="row.hall_name" class="hover:bg-cyan-50/10">
                    <td class="p-3.5 border-r border-slate-100 font-bold text-slate-700 bg-cyan-50/5">{{ row.hall_name }}</td>
                    <td class="p-3.5 border-r border-slate-100">{{ row.total_capacity }}</td>
                    <td class="p-3.5 border-r border-slate-100">{{ row.active_plans }}</td>
                    <td class="p-3.5 text-cyan-800 font-medium">{{ row.occupied_seats }}</td>
                  </tr>
                </tbody>
              </table>
            </div>
          </template>
        </div>

        <div v-else-if="currentTab === 'settings'" class="animate-fade text-left max-w-4xl mx-auto space-y-6">
          <div class="flex justify-between items-center pb-2">
            <h2 class="text-2xl font-black text-slate-800 tracking-tight font-sans">Settings</h2>
            <button @click="handleLogout" class="flex items-center gap-1.5 bg-[#78cbd5] text-white font-bold text-xs px-5 py-1.5 rounded-lg shadow transition-all hover:bg-[#60b5be] active:scale-95">
              🚪 Log out
            </button>
          </div>

          <div class="bg-white border-2 border-slate-200 rounded-xl overflow-hidden shadow-md">
            <div class="bg-[#e5fcfe]/50 border-b border-slate-100 px-5 py-2.5 flex items-center gap-2">
              <span class="text-base">👤</span>
              <h3 class="font-bold text-slate-700 text-xs uppercase tracking-wider">Profile Settings</h3>
            </div>

            <div class="p-6 grid grid-cols-1 md:grid-cols-12 gap-8 items-start">
              <div class="md:col-span-7 space-y-4 text-xs font-bold text-slate-700">
                <p v-if="profileAlertMessage" :class="profileAlertType === 'success' ? 'text-emerald-500' : 'text-red-500'" class="text-[12px] font-semibold">{{ profileAlertMessage }}</p>
                <div class="flex items-center gap-4">
                  <label class="w-24 shrink-0 text-slate-600 font-semibold">First Name</label>
                  <input v-model="profile.first_name" type="text" class="w-full bg-white border border-slate-300 rounded px-3 py-1.5 outline-none text-slate-800 font-medium" />
                </div>
                <div class="flex items-center gap-4">
                  <label class="w-24 shrink-0 text-slate-600 font-semibold">Last Name</label>
                  <input v-model="profile.last_name" type="text" class="w-full bg-white border border-slate-300 rounded px-3 py-1.5 outline-none text-slate-800 font-medium" />
                </div>
                <div class="flex items-center gap-4">
                  <label class="w-24 shrink-0 text-slate-600 font-semibold">Username</label>
                  <input :value="profile.username" disabled type="text" class="w-full bg-slate-100 border border-slate-300 rounded px-3 py-1.5 outline-none text-slate-400 cursor-not-allowed" />
                </div>
                <div class="flex items-center gap-4">
                  <label class="w-24 shrink-0 text-slate-600 font-semibold">Email</label>
                  <input v-model="profile.email" type="email" class="w-full bg-white border border-slate-300 rounded px-3 py-1.5 outline-none text-slate-800 font-medium" />
                </div>
              </div>

              <div class="md:col-span-5 flex flex-col items-center justify-center text-center border-l border-dashed border-slate-200 pl-4">
                <span class="text-xs font-bold text-slate-500 mb-3 tracking-wide">Profile Picture</span>
                <div class="w-24 h-24 bg-slate-900 rounded-full flex items-center justify-center shadow-inner text-white mb-4">
                  <svg class="w-14 h-14" fill="currentColor" viewBox="0 0 24 24"><path d="M12 12c2.21 0 4-1.79 4-4s-1.79-4-4-4-4 1.79-4 4 1.79 4 4 4zm0 2c-2.67 0-8 1.34-8 4v2h16v-2c0-2.66-5.33-4-8-4z" /></svg>
                </div>
                <button @click="handleUpdateProfile" class="bg-[#78cbd5] text-white text-[10px] font-black tracking-wide px-5 py-1 rounded shadow hover:bg-[#60b5be] transition-colors">Edit Profile</button>
              </div>
            </div>
          </div>

          <div class="bg-white border-2 border-slate-200 rounded-xl overflow-hidden shadow-md">
            <div class="bg-[#e5fcfe]/50 border-b border-slate-100 px-5 py-2.5 flex items-center gap-2">
              <span class="text-base">🛡️</span>
              <h3 class="font-bold text-slate-700 text-xs uppercase tracking-wider">Manage Password</h3>
            </div>

            <div class="p-6 space-y-4 max-w-2xl text-xs font-bold text-slate-700">
              <p v-if="passwordAlertMessage" :class="passwordAlertType === 'success' ? 'text-emerald-500' : 'text-red-500'" class="text-[12px] font-semibold">{{ passwordAlertMessage }}</p>
              <div class="flex items-center gap-4">
                <label class="w-36 shrink-0 text-slate-600 font-semibold">Current Password</label>
                <input v-model="passwordForm.current" type="password" class="w-full md:w-80 bg-white border border-slate-300 rounded px-3 py-1.5 outline-none" />
              </div>
              <div class="flex items-center gap-4">
                <label class="w-36 shrink-0 text-slate-600 font-semibold">New Password</label>
                <input v-model="passwordForm.new" type="password" class="w-full md:w-80 bg-white border border-slate-300 rounded px-3 py-1.5 outline-none" />
              </div>
              <div class="flex items-center gap-4">
                <label class="w-36 shrink-0 text-slate-600 font-semibold">Confirm Password</label>
                <input v-model="passwordForm.confirm" type="password" class="w-full md:w-80 bg-white border border-slate-300 rounded px-3 py-1.5 outline-none" />
              </div>

              <div class="pt-2 pl-40">
                <button @click="handleUpdatePassword" class="bg-[#78cbd5] text-white text-[11px] font-bold px-6 py-1.5 rounded shadow hover:bg-[#60b5be] transition-colors">Update Password</button>
              </div>
            </div>
          </div>
        </div>

      </main>
    </div>

    <div v-if="isExportModalOpen" class="fixed inset-0 z-50 bg-slate-900/40 backdrop-blur-sm flex items-center justify-center p-4">
      <div class="bg-white rounded-xl w-full max-w-lg shadow-2xl p-6 border border-slate-100 text-left">
        <div class="flex justify-between items-center border-b border-slate-100 pb-3 mb-5">
          <h3 class="font-extrabold text-slate-800 text-base flex items-center gap-2">💾 Export Seating Plan</h3>
          <button @click="isExportModalOpen = false" class="text-slate-400 hover:text-slate-600 font-bold text-lg">×</button>
        </div>
        <div class="space-y-4 text-xs font-bold text-slate-600">
          <div class="flex items-center">
            <span class="w-28 text-slate-500">Select Format:</span>
            <div class="flex gap-2">
              <button @click="selectedExportFormat = 'PDF'" type="button" :class="['px-4 py-1.5 rounded-lg border font-bold text-[12px] transition-all', selectedExportFormat === 'PDF' ? 'bg-[#bdf0ff] border-[#79cbd4] text-slate-800' : 'bg-white border-slate-300 text-slate-600']">📁 PDF</button>
              <button @click="selectedExportFormat = 'CSV'" type="button" :class="['px-4 py-1.5 rounded-lg border font-bold text-[12px] transition-all', selectedExportFormat === 'CSV' ? 'bg-[#bdf0ff] border-[#79cbd4] text-slate-800' : 'bg-white border-slate-300 text-slate-600']">📊 CSV</button>
            </div>
          </div>
          <div class="flex items-center"><span class="w-28 text-slate-500">File Name:</span><input type="text" readonly :value="`Seating_Plan_${seatingApi.hall.value ? seatingApi.hall.value.name : ''}_${seatingApi.subject.value || ''}`" class="flex-1 bg-slate-50 border border-slate-200 rounded-lg px-3 py-1.5 font-medium text-slate-700" /></div>
        </div>
        <div class="flex justify-end gap-2 mt-6 pt-4 border-t border-slate-100">
          <button @click="isExportModalOpen = false" type="button" class="px-4 py-2 border border-slate-300 rounded-lg font-bold text-[12px] text-slate-700">Cancel</button>
          <button @click="processExportAction" type="button" class="px-5 py-2 bg-[#79cbd4] text-white font-bold text-[12px] rounded-lg shadow-sm hover:bg-cyan-500">📥 {{ selectedExportFormat === 'CSV' ? 'Export CSV' : 'Export PDF' }}</button>
        </div>
      </div>
    </div>

    <div v-if="isAddModalOpen" class="fixed inset-0 z-50 bg-slate-900/40 backdrop-blur-sm flex items-center justify-center p-4">
      <div class="bg-white rounded-2xl w-full max-w-md shadow-2xl p-6 border border-slate-100 text-left animate-fade">
        <h3 class="font-extrabold text-slate-800 text-lg border-b pb-3 mb-4">＋ Add Student Record</h3>
        <p v-if="modalErrorMessage" class="text-red-500 text-xs font-semibold mb-3">{{ modalErrorMessage }}</p>
        <div class="space-y-4 text-xs font-bold text-slate-600">
          <div><label class="block mb-1">Student ID</label><input v-model="studentForm.id" type="text" placeholder="e.g. 202543" class="w-full bg-white border border-slate-200 rounded-lg px-3 py-2 outline-none font-semibold text-slate-800 focus:border-cyan-400" /></div>
          <div><label class="block mb-1">Full Name</label><input v-model="studentForm.name" type="text" placeholder="e.g. Long Oudom" class="w-full bg-white border border-slate-200 rounded-lg px-3 py-2 outline-none font-semibold text-slate-800 focus:border-cyan-400" /></div>
          <div class="grid grid-cols-2 gap-3">
            <div><label class="block mb-1">Subject</label><input v-model="studentForm.subject" type="text" class="w-full bg-white border border-slate-200 rounded-lg px-3 py-2 outline-none font-semibold text-slate-800 focus:border-cyan-400" /></div>
            <div><label class="block mb-1">Class</label><input v-model="studentForm.class" type="text" class="w-full bg-white border border-slate-200 rounded-lg px-3 py-2 outline-none font-semibold text-slate-800 focus:border-cyan-400" /></div>
          </div>
        </div>
        <div class="flex justify-end gap-2 mt-6 pt-3 border-t">
          <button @click="isAddModalOpen = false" class="px-4 py-2 border rounded-xl font-bold text-xs text-slate-600">Cancel</button>
          <button @click="handleAddStudent" class="px-4 py-2 bg-[#79cbd4] text-white font-bold text-xs rounded-xl shadow">Save Student</button>
        </div>
      </div>
    </div>

    <div v-if="isEditModalOpen" class="fixed inset-0 z-50 bg-slate-900/40 backdrop-blur-sm flex items-center justify-center p-4">
      <div class="bg-white rounded-2xl w-full max-w-md shadow-2xl p-6 border border-slate-100 text-left animate-fade">
        <h3 class="font-extrabold text-slate-800 text-lg border-b pb-3 mb-4">📝 Edit Student Record</h3>
        <p v-if="modalErrorMessage" class="text-red-500 text-xs font-semibold mb-3">{{ modalErrorMessage }}</p>
        <div class="space-y-4 text-xs font-bold text-slate-600">
          <div><label class="block mb-1">Student ID</label><input v-model="studentForm.id" type="text" class="w-full bg-white border border-slate-200 rounded-lg px-3 py-2 outline-none font-semibold text-slate-800 focus:border-cyan-400" /></div>
          <div><label class="block mb-1">Full Name</label><input v-model="studentForm.name" type="text" class="w-full bg-white border border-slate-200 rounded-lg px-3 py-2 outline-none font-semibold text-slate-800 focus:border-cyan-400" /></div>
          <div class="grid grid-cols-2 gap-3">
            <div><label class="block mb-1">Subject</label><input v-model="studentForm.subject" type="text" class="w-full bg-white border border-slate-200 rounded-lg px-3 py-2 outline-none font-semibold text-slate-800 focus:border-cyan-400" /></div>
            <div><label class="block mb-1">Class</label><input v-model="studentForm.class" type="text" class="w-full bg-white border border-slate-200 rounded-lg px-3 py-2 outline-none font-semibold text-slate-800 focus:border-cyan-400" /></div>
          </div>
        </div>
        <div class="flex justify-end gap-2 mt-6 pt-3 border-t">
          <button @click="isEditModalOpen = false" class="px-4 py-2 border rounded-xl font-bold text-xs text-slate-600">Cancel</button>
          <button @click="handleEditStudent" class="px-4 py-2 bg-[#79cbd4] text-white font-bold text-xs rounded-xl shadow">Update Changes</button>
        </div>
      </div>
    </div>

    <div v-if="isAddHallModalOpen" class="fixed inset-0 z-50 bg-slate-900/40 backdrop-blur-sm flex items-center justify-center p-4">
      <div class="bg-white rounded-2xl w-full max-w-md shadow-2xl p-6 border border-slate-100 text-left animate-fade">
        <h3 class="font-extrabold text-slate-800 text-lg border-b pb-3 mb-4">{{ hallForm.id ? '📝 Edit Exam Hall' : '＋ Add Exam Hall Configuration' }}</h3>
        <p v-if="modalErrorMessage" class="text-red-500 text-xs font-semibold mb-3">{{ modalErrorMessage }}</p>
        <div class="space-y-4 text-xs font-bold text-slate-600">
          <div><label class="block mb-1">Hall Name</label><input v-model="hallForm.name" type="text" placeholder="e.g. Hall D" class="w-full bg-white border border-slate-200 rounded-lg px-3 py-2 outline-none font-semibold text-slate-800 focus:border-cyan-400" /></div>
          <div class="grid grid-cols-2 gap-3">
            <div><label class="block mb-1">Rows</label><input v-model="hallForm.rows" type="number" placeholder="e.g. 6" class="w-full bg-white border border-slate-200 rounded-lg px-3 py-2 outline-none font-semibold text-slate-800 focus:border-cyan-400" /></div>
            <div><label class="block mb-1">Columns</label><input v-model="hallForm.cols" type="number" placeholder="e.g. 10" class="w-full bg-white border border-slate-200 rounded-lg px-3 py-2 outline-none font-semibold text-slate-800 focus:border-cyan-400" /></div>
          </div>
        </div>
        <div class="flex justify-end gap-2 mt-6 pt-3 border-t">
          <button @click="isAddHallModalOpen = false" class="px-4 py-2 border rounded-xl font-bold text-xs text-slate-600">Cancel</button>
          <button @click="handleAddHall" class="px-4 py-2 bg-[#79cbd4] text-white font-bold text-xs rounded-xl shadow">Save Room Matrix</button>
        </div>
      </div>
    </div>

  </div>
</template>

<style scoped>
.animate-fade { animation: fadeIn 0.3s ease-out forwards; }
@keyframes fadeIn { from { opacity: 0; transform: translateY(6px); } to { opacity: 1; transform: translateY(0); } }

.dropdown-scale-enter-active,
.dropdown-scale-leave-active {
  transition: all 0.2s cubic-bezier(0.16, 1, 0.3, 1);
}
.dropdown-scale-enter-from,
.dropdown-scale-leave-to {
  opacity: 0;
  transform: scaleY(0.95);
}

@media print {
  @page {
    size: A4 landscape;
    margin: 10mm;
  }
  body {
    background-color: white !important;
    -webkit-print-color-adjust: exact !important;
    print-color-adjust: exact !important;
  }
  .print\:hidden { display: none !important; }
  .print\:block { display: block !important; }
}
</style>
