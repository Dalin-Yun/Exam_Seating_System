<script setup>
import { ref, computed, onMounted, watch } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import logo from '../assets/logo.jpg'
import api from '../services/api'
import { useAuthStore } from '../stores/auth'
import { useStudents } from '../composables/useStudents'
import { useHalls } from '../composables/useHalls'
import { useSeatingPlans } from '../composables/useSeatingPlans'
import { useProfile } from '../composables/useProfile'
import { useReport } from '../composables/useReport'
import { useAccounts } from '../composables/useAccounts'
import { useAuditLogs } from '../composables/useAuditLogs'
import { useSystemConfig } from '../composables/useSystemConfig'

const router = useRouter()
const route = useRoute() // <-- Required to read the URL
const authStore = useAuthStore()
const studentsApi = useStudents()
const hallsApi = useHalls()
const seatingApi = useSeatingPlans()
const profileApi = useProfile()
const reportApi = useReport()
const accountsApi = useAccounts()
const auditApi = useAuditLogs()
const configApi = useSystemConfig()

// --- Dynamic Header Mapped Reference Lookup Dictionary ---
const tabTitles = {
  dashboard: 'Dashboard Overview',
  students: 'Student Management',
  halls: 'Exam Hall Management',
  generate: 'Generate Seating Plan',
  seating: 'Seating Plans Layout',
  audit: 'View Audit Logs',
  account: 'Manage User Accounts',
  config: 'Manage System Configuration',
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

// 🛑 1. URL SYNC: switchTab strictly defines `isFromUrl`
const switchTab = (tabName, isFromUrl = false) => {
  currentTab.value = tabName
  isProfileDropdownOpen.value = false

  if (tabName === 'students') studentsApi.fetchStudents(searchQuery.value, currentPage.value)
  if (tabName === 'halls') hallsApi.fetchHalls()
  if (tabName === 'generate') { hallsApi.fetchHalls(); loadKnownSubjects() }
  if (tabName === 'seating') seatingApi.fetchActivePlans()
  if (tabName === 'audit') auditApi.fetchLogs({ user: auditSearchQuery.value })
  if (tabName === 'account') accountsApi.fetchAccounts(accountSearchQuery.value)
  if (tabName === 'config') configApi.fetchConfig()
  if (tabName === 'report') reportApi.fetchReport()
  if (tabName === 'settings') profileApi.fetchProfile()

  // Tell the browser to save this tab click in its history!
  if (!isFromUrl) {
    router.push({ query: { tab: tabName } })
  }
}

// 🛑 2. URL SYNC: Watch for Back/Forward arrows
watch(() => route.query.tab, (newTab) => {
  const targetTab = newTab || 'dashboard'
  if (currentTab.value !== targetTab) {
    switchTab(targetTab, true)
  }
})

// --- Generate Seating Working States ---
const selectedSession = ref('')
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
const hallsPerPage = 3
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

// --- Modal Display Controls (Student / Hall) ---
const isAddModalOpen = ref(false)
const isEditModalOpen = ref(false)
const isAddHallModalOpen = ref(false)
const currentEditingId = ref(null)
const modalErrorMessage = ref('')

const studentForm = ref({ id: '', name: '', subject: '', class: '' })
const hallForm = ref({ id: null, name: '', rows: '', cols: '' })
const csvFileInput = ref(null)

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

// ==========================================
// --- MANAGE USER ACCOUNTS WORKING LOGIC ---
// ==========================================
const accountSearchQuery = ref('')
const currentAccountPage = ref(1)
const isAddAccountModalOpen = ref(false)
const isEditAccountModalOpen = ref(false)
const currentEditingAccountId = ref(null)
const accountModalError = ref('')

const accountForm = ref({ username: '', email: '', password: '', role: 'teacher', is_active: true })

watch(accountSearchQuery, () => {
  currentAccountPage.value = 1
  accountsApi.fetchAccounts(accountSearchQuery.value, 1)
})
const setAccountPage = (p) => {
  if (p >= 1 && p <= accountsApi.totalPages.value) {
    currentAccountPage.value = p
    accountsApi.fetchAccounts(accountSearchQuery.value, p)
  }
}

const openAddAccountModal = () => {
  accountModalError.value = ''
  accountForm.value = { username: '', email: '', password: '', role: 'teacher', is_active: true }
  isAddAccountModalOpen.value = true
}
const handleAddAccount = async () => {
  accountModalError.value = ''
  const result = await accountsApi.createAccount(accountForm.value)
  if (result.success) {
    isAddAccountModalOpen.value = false
    accountsApi.fetchAccounts(accountSearchQuery.value, currentAccountPage.value)
  } else {
    accountModalError.value = result.message
  }
}
const openEditAccountModal = (user) => {
  accountModalError.value = ''
  currentEditingAccountId.value = user.id
  accountForm.value = { username: user.username, email: user.email, password: '', role: user.role, is_active: user.is_active }
  isEditAccountModalOpen.value = true
}
const handleEditAccount = async () => {
  accountModalError.value = ''
  const result = await accountsApi.updateAccount(currentEditingAccountId.value, {
    email: accountForm.value.email,
    role: accountForm.value.role,
    is_active: accountForm.value.is_active ? 'true' : 'false',
    password: accountForm.value.password || undefined,
  })
  if (result.success) {
    isEditAccountModalOpen.value = false
    accountsApi.fetchAccounts(accountSearchQuery.value, currentAccountPage.value)
  } else {
    accountModalError.value = result.message
  }
}
const handleDeleteAccount = async (user) => {
  if (confirm(`Remove account "${user.username}"? This cannot be undone.`)) {
    const result = await accountsApi.deleteAccount(user.id)
    if (!result.success) alert(result.message)
    accountsApi.fetchAccounts(accountSearchQuery.value, currentAccountPage.value)
  }
}
const toggleAccountActive = async (user) => {
  await accountsApi.updateAccount(user.id, { is_active: (!user.is_active) ? 'true' : 'false' })
  accountsApi.fetchAccounts(accountSearchQuery.value, currentAccountPage.value)
}

// ==========================================
// --- VIEW AUDIT LOGS WORKING LOGIC ---
// ==========================================
const auditSearchQuery = ref('')
const currentAuditPage = ref(1)
watch(auditSearchQuery, () => {
  currentAuditPage.value = 1
  auditApi.fetchLogs({ user: auditSearchQuery.value, page: 1 })
})
const setAuditPage = (p) => {
  if (p >= 1 && p <= auditApi.totalPages.value) {
    currentAuditPage.value = p
    auditApi.fetchLogs({ user: auditSearchQuery.value, page: p })
  }
}
const handleDownloadAuditLogs = () => { auditApi.downloadLogs() }

// ==========================================
// --- SYSTEM CONFIGURATION WORKING LOGIC ---
// ==========================================
const configSaveMessage = ref('')
const handleSaveConfig = async () => {
  const result = await configApi.updateConfig(configApi.config.value)
  configSaveMessage.value = result.success ? 'Configuration saved.' : result.message
  setTimeout(() => { configSaveMessage.value = '' }, 3000)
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

// 🛑 3. URL SYNC: Load the correct tab when hitting the page directly or back button
onMounted(() => {
  studentsApi.fetchStudents()
  const initialTab = route.query.tab || 'dashboard'
  switchTab(initialTab, true)
})
</script>

<template>
  <div class="h-screen w-screen bg-[#F0F9FA] flex font-sans text-black antialiased select-none overflow-hidden">

    <aside class="w-64 bg-[#E5FCFE] border-r border-cyan-100 flex flex-col items-center py-5 shrink-0 text-black h-full sticky top-0 z-40 print:hidden">
      <div class="flex items-center gap-3 px-5 mb-8 w-full justify-start">
        <img :src="logo" alt="Logo" class="w-10 h-10 rounded-xl object-contain bg-white p-0.5 shadow-sm border border-cyan-50" />
        <span class="font-black text-xs text-slate-800 tracking-tight uppercase">
          Exam Hall<br><span class="text-slate-500 font-medium lowercase">generator</span>
        </span>
      </div>

      <nav class="w-full flex-1 px-3 space-y-1 overflow-y-auto">
        <button @click="switchTab('dashboard')" :class="['w-full flex items-center gap-3 px-4 py-2.5 rounded-xl font-bold text-xs transition-all duration-150 text-left outline-none', currentTab === 'dashboard' ? 'bg-[#A8E6ED] text-slate-900' : 'text-slate-700 hover:bg-cyan-50/50']">
          <span class="text-sm">📊</span> Dashboard
        </button>
        <button @click="switchTab('students')" :class="['w-full flex items-center justify-between px-4 py-2.5 rounded-xl font-bold text-xs transition-all duration-150 text-left outline-none', currentTab === 'students' ? 'bg-[#A8E6ED] text-slate-900' : 'text-slate-700 hover:bg-cyan-50/50']">
          <div class="flex items-center gap-3"><span class="text-sm">👤</span> Student Lists</div>
          <span class="text-[9px] text-slate-400 font-normal">>></span>
        </button>
        <button @click="switchTab('halls')" :class="['w-full flex items-center justify-between px-4 py-2.5 rounded-xl font-bold text-xs transition-all duration-150 text-left outline-none', currentTab === 'halls' ? 'bg-[#A8E6ED] text-slate-900' : 'text-slate-700 hover:bg-cyan-50/50']">
          <div class="flex items-center gap-3"><span class="text-sm">🏫</span> Exam Hall Management</div>
          <span class="text-[9px] text-slate-400 font-normal">>></span>
        </button>
        <button @click="switchTab('generate')" :class="['w-full flex items-center justify-between px-4 py-2.5 rounded-xl font-bold text-xs transition-all duration-150 text-left outline-none', currentTab === 'generate' ? 'bg-[#A8E6ED] text-slate-900' : 'text-slate-700 hover:bg-cyan-50/50']">
          <div class="flex items-center gap-3"><span class="text-sm">🎲</span> Generate Seating</div>
          <span class="text-[9px] text-slate-400 font-normal">>></span>
        </button>
        <button @click="switchTab('seating')" :class="['w-full flex items-center justify-between px-4 py-2.5 rounded-xl font-bold text-xs transition-all duration-150 text-left outline-none', currentTab === 'seating' ? 'bg-[#A8E6ED] text-slate-900' : 'text-slate-700 hover:bg-cyan-50/50']">
          <div class="flex items-center gap-3"><span class="text-sm">📅</span> Seating Plans</div>
          <span class="text-[9px] text-slate-400 font-normal">>></span>
        </button>
        <button @click="switchTab('audit')" :class="['w-full flex items-center justify-between px-4 py-2.5 rounded-xl font-bold text-xs transition-all duration-150 text-left outline-none', currentTab === 'audit' ? 'bg-[#A8E6ED] text-slate-900' : 'text-slate-700 hover:bg-cyan-50/50']">
          <div class="flex items-center gap-3"><span class="text-sm">🔍</span> View Audit Logs</div>
          <span class="text-[9px] text-slate-400 font-normal">>></span>
        </button>
        <button @click="switchTab('account')" :class="['w-full flex items-center justify-between px-4 py-2.5 rounded-xl font-bold text-xs transition-all duration-150 text-left outline-none', currentTab === 'account' ? 'bg-[#A8E6ED] text-slate-900' : 'text-slate-700 hover:bg-cyan-50/50']">
          <div class="flex items-center gap-3"><span class="text-sm">👥</span> Manage Accounts</div>
          <span class="text-[9px] text-slate-400 font-normal">>></span>
        </button>
        <button @click="switchTab('config')" :class="['w-full flex items-center justify-between px-4 py-2.5 rounded-xl font-bold text-xs transition-all duration-150 text-left outline-none', currentTab === 'config' ? 'bg-[#A8E6ED] text-slate-900' : 'text-slate-700 hover:bg-cyan-50/50']">
          <div class="flex items-center gap-3"><span class="text-sm">🖥️</span> System Config</div>
          <span class="text-[9px] text-slate-400 font-normal">>></span>
        </button>
        <button @click="switchTab('report')" :class="['w-full flex items-center justify-between px-4 py-2.5 rounded-xl font-bold text-xs transition-all duration-150 text-left outline-none', currentTab === 'report' ? 'bg-[#A8E6ED] text-slate-900' : 'text-slate-700 hover:bg-cyan-50/50']">
          <div class="flex items-center gap-3"><span class="text-sm">📋</span> Report</div>
          <span class="text-[9px] text-slate-400 font-normal">>></span>
        </button>
        <button @click="switchTab('settings')" :class="['w-full flex items-center justify-between px-4 py-2.5 rounded-xl font-bold text-xs transition-all duration-150 text-left outline-none', currentTab === 'settings' ? 'bg-[#A8E6ED] text-slate-900' : 'text-slate-700 hover:bg-cyan-50/50']">
          <div class="flex items-center gap-3"><span class="text-sm">⚙️</span> Settings</div>
          <span class="text-[9px] text-slate-400 font-normal">>></span>
        </button>
      </nav>
    </aside>

    <div class="flex-1 flex flex-col min-w-0 h-full overflow-hidden relative text-black print:p-0">

      <header class="bg-[#CCF2F4] h-14 px-8 flex items-center justify-between border-b border-cyan-200 shrink-0 relative z-30 shadow-sm print:hidden">
        <div class="flex items-center gap-3">
          <svg class="w-4 h-4 text-slate-600" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2.5"><path stroke-linecap="round" stroke-linejoin="round" d="M4 6h16M4 12h16M4 18h16" /></svg>
          <span class="text-[#1A334E] font-extrabold text-base tracking-wide">
            {{ tabTitles[currentTab] }}
          </span>
        </div>

        <div class="relative">
          <button @click="toggleProfileDropdown" class="flex items-center gap-2 text-black font-medium text-xs transition-opacity hover:opacity-95 outline-none">
            <span class="font-bold text-slate-700">Welcome, {{ authStore.username || 'Super Admin' }}</span>
            <div class="w-8 h-8 bg-black rounded-full flex items-center justify-center shadow-sm overflow-hidden text-white">
              <svg class="w-5 h-5" fill="currentColor" viewBox="0 0 24 24"><path d="M12 12c2.21 0 4-1.79 4-4s-1.79-4-4-4-4 1.79-4 4 1.79 4 4 4zm0 2c-2.67 0-8 1.34-8 4v2h16v-2c0-2.66-5.33-4-8-4z" /></svg>
            </div>
          </button>
          <div v-if="isProfileDropdownOpen" class="absolute right-0 mt-2 w-48 bg-[#dbf6fc] border border-cyan-200 rounded-xl shadow-xl p-2.5 z-50 animate-fade">
            <button @click="handleLogout" class="w-full text-left font-bold text-xs text-black flex items-center gap-2 hover:text-red-500 transition-colors outline-none">🚪 Log out</button>
          </div>
        </div>
      </header>

      <div class="bg-white border-b border-slate-100 px-8 py-2.5 text-[11px] font-bold text-slate-400 text-left shrink-0 print:hidden">
        Dashboard / {{ tabTitles[currentTab] }}
      </div>

      <main class="flex-1 p-10 overflow-y-auto bg-[#F5FAFB] text-black print:p-0 print:overflow-visible">

        <div v-if="currentTab === 'dashboard'" class="animate-fade text-left max-w-7xl mx-auto pt-2 px-4 print:hidden">
          <h1 class="text-3xl font-extrabold text-slate-900 tracking-tight mb-1">Welcome back, Super Admin!</h1>
          <p class="text-sm text-slate-400 font-semibold mb-8">System is in all in your hand</p>

          <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-x-8 gap-y-6 max-w-6xl">
            <div class="bg-[#F4F9FA] border border-[#E0F7FA] rounded-2xl overflow-hidden flex flex-col justify-between min-h-[185px] shadow-sm transition-shadow hover:shadow-md">
              <div class="p-6 flex items-center gap-5 bg-[#E2F8FA]/40 border-b border-slate-100/40">
                <span class="text-4xl">👤</span>
                <div>
                  <h3 class="font-black text-slate-800 text-base tracking-wide uppercase">Student Management</h3>
                  <p class="text-xs text-slate-400 mt-0.5 font-medium">Add/Edit / Upload Students</p>
                </div>
              </div>
              <div class="p-4 text-center bg-white">
                <button @click="switchTab('students')" class="bg-[#6BC6D1] hover:bg-cyan-500 text-white font-extrabold text-xs px-12 py-2.5 rounded-xl shadow-sm transition-all tracking-wide outline-none">Manage Students</button>
              </div>
            </div>

            <div class="bg-[#F4F9FA] border border-[#E0F7FA] rounded-2xl overflow-hidden flex flex-col justify-between min-h-[185px] shadow-sm transition-shadow hover:shadow-md">
              <div class="p-6 flex items-center gap-5 bg-[#E2F8FA]/40 border-b border-slate-100/40">
                <span class="text-4xl">🏫</span>
                <div>
                  <h3 class="font-black text-slate-800 text-base tracking-wide uppercase">Exam Hall Management</h3>
                  <p class="text-xs text-slate-400 mt-0.5 font-medium">Add Hall & Seat Capacity</p>
                </div>
              </div>
              <div class="p-4 text-center bg-white">
                <button @click="switchTab('halls')" class="bg-[#6BC6D1] hover:bg-cyan-500 text-white font-extrabold text-xs px-12 py-2.5 rounded-xl shadow-sm transition-all tracking-wide outline-none">Manage Halls</button>
              </div>
            </div>

            <div class="bg-[#F4F9FA] border border-[#E0F7FA] rounded-2xl overflow-hidden flex flex-col justify-between min-h-[185px] shadow-sm transition-shadow hover:shadow-md">
              <div class="p-6 flex items-center gap-5 bg-[#E2F8FA]/40 border-b border-slate-100/40">
                <span class="text-4xl">🎲</span>
                <div>
                  <h3 class="font-black text-slate-800 text-base tracking-wide uppercase">Generate Seating Plan</h3>
                  <p class="text-xs text-slate-400 mt-0.5 font-medium">Random Allocation & Spacing Rules</p>
                </div>
              </div>
              <div class="p-4 text-center bg-white">
                <button @click="switchTab('generate')" class="bg-[#6BC6D1] hover:bg-cyan-500 text-white font-extrabold text-xs px-12 py-2.5 rounded-xl shadow-sm transition-all tracking-wide outline-none">Generate Plan</button>
              </div>
            </div>

            <div class="bg-[#F4F9FA] border border-[#E0F7FA] rounded-2xl overflow-hidden flex flex-col justify-between min-h-[185px] shadow-sm transition-shadow hover:shadow-md">
              <div class="p-6 flex items-center gap-5 bg-[#E2F8FA]/40 border-b border-slate-100/40">
                <span class="text-4xl">🖨️</span>
                <div>
                  <h3 class="font-black text-slate-800 text-base tracking-wide uppercase">View/ Print Seating Plan</h3>
                  <p class="text-xs text-slate-400 mt-0.5 font-medium">Export PDF / Print Layout</p>
                </div>
              </div>
              <div class="p-4 text-center bg-white">
                <button @click="switchTab('seating')" class="bg-[#6BC6D1] hover:bg-cyan-500 text-white font-extrabold text-xs px-12 py-2.5 rounded-xl shadow-sm transition-all tracking-wide outline-none">View / Print</button>
              </div>
            </div>

            <div class="bg-[#F4F9FA] border border-[#E0F7FA] rounded-2xl overflow-hidden flex flex-col justify-between min-h-[185px] shadow-sm transition-shadow hover:shadow-md">
              <div class="p-6 flex items-center gap-5 bg-[#E2F8FA]/40 border-b border-slate-100/40">
                <span class="text-4xl">🔍</span>
                <div>
                  <h3 class="font-black text-slate-800 text-base tracking-wide uppercase">View Audit Logs</h3>
                  <p class="text-xs text-slate-400 mt-0.5 font-medium">Track User's Activities</p>
                </div>
              </div>
              <div class="p-4 text-center bg-white">
                <button @click="switchTab('audit')" class="bg-[#6BC6D1] hover:bg-cyan-500 text-white font-extrabold text-xs px-12 py-2.5 rounded-xl shadow-sm transition-all tracking-wide outline-none">Track Activities</button>
              </div>
            </div>

            <div class="bg-[#F4F9FA] border border-[#E0F7FA] rounded-2xl overflow-hidden flex flex-col justify-between min-h-[185px] shadow-sm transition-shadow hover:shadow-md">
              <div class="p-6 flex items-center gap-5 bg-[#E2F8FA]/40 border-b border-slate-100/40">
                <span class="text-4xl">👥</span>
                <div>
                  <h3 class="font-black text-slate-800 text-base tracking-wide uppercase">Manage User Accounts</h3>
                  <p class="text-xs text-slate-400 mt-0.5 font-medium">Create/ Update/ Delete User Account</p>
                </div>
              </div>
              <div class="p-4 text-center bg-white">
                <button @click="switchTab('account')" class="bg-[#6BC6D1] hover:bg-cyan-500 text-white font-extrabold text-xs px-12 py-2.5 rounded-xl shadow-sm transition-all tracking-wide outline-none">Manage Account</button>
              </div>
            </div>

            <div class="bg-[#F4F9FA] border border-[#E0F7FA] rounded-2xl overflow-hidden flex flex-col justify-between min-h-[185px] shadow-sm transition-shadow hover:shadow-md">
              <div class="p-6 flex items-center gap-5 bg-[#E2F8FA]/40 border-b border-slate-100/40">
                <span class="text-4xl">🖥️</span>
                <div>
                  <h3 class="font-black text-slate-800 text-base tracking-wide uppercase">Manage System Configuration</h3>
                  <p class="text-xs text-slate-400 mt-0.5 font-medium">Configure global settings and rules</p>
                </div>
              </div>
              <div class="p-4 text-center bg-white">
                <button @click="switchTab('config')" class="bg-[#6BC6D1] hover:bg-cyan-500 text-white font-extrabold text-xs px-12 py-2.5 rounded-xl shadow-sm transition-all tracking-wide outline-none">Configure</button>
              </div>
            </div>
          </div>
        </div>

        <div v-else-if="currentTab === 'students'" class="animate-fade text-left max-w-6xl mx-auto print:hidden">
          <div class="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4 mb-6">
            <h2 class="text-xl font-extrabold text-slate-800 tracking-tight">Student Lists</h2>
            <div class="flex items-center gap-3 w-full sm:w-auto">
              <button @click="openAddModal" class="flex items-center gap-1.5 bg-[#cdebf3] border border-[#b2e0ec] text-slate-800 font-bold text-xs px-4 py-2 rounded-xl shadow-sm transition-all outline-none">
                <span>＋</span> Add Student
              </button>
              <input ref="csvFileInput" type="file" accept=".csv" class="hidden" @change="handleFileSelected" />
              <button @click="triggerFileUpload" class="flex items-center gap-1.5 bg-white border border-slate-200 text-slate-700 font-bold text-xs px-4 py-2 rounded-xl shadow-sm transition-all outline-none">
                <span>📤</span> Upload Files
              </button>
            </div>
          </div>

          <div class="flex flex-wrap items-center gap-4 mb-6">
            <div class="relative w-full sm:max-w-xs shadow-sm rounded-xl overflow-hidden bg-white border border-slate-200">
              <span class="absolute left-4 top-2.5 text-slate-400 text-xs">🔍</span>
              <input v-model="searchQuery" type="text" placeholder="Search...." class="w-full bg-transparent pl-10 pr-4 py-2 text-xs outline-none font-medium text-slate-800 placeholder-slate-400" />
            </div>
          </div>

          <div class="bg-white rounded-2xl border border-slate-200 shadow-sm overflow-hidden">
            <table class="w-full text-left border-collapse text-xs">
              <thead>
                <tr class="bg-[#d7f3f9] border-b border-cyan-200 text-slate-800 font-bold">
                  <th class="p-3 border-r border-cyan-100 text-center w-32">Student ID</th>
                  <th class="p-3 border-r border-cyan-100">Name</th>
                  <th class="p-3 border-r border-cyan-100">Subject</th>
                  <th class="p-3 border-r border-cyan-100 text-center w-28">Class</th>
                  <th class="p-3 border-r border-cyan-100 text-center w-28">Current Seat</th>
                  <th class="p-3 text-center w-48">Actions</th>
                </tr>
              </thead>
              <tbody class="divide-y divide-slate-100 font-semibold text-slate-700 text-[11px]">
                <tr v-if="studentsApi.isLoading.value">
                  <td colspan="6" class="p-6 text-center text-slate-400">Loading students...</td>
                </tr>
                <tr v-else-if="studentsApi.students.value.length === 0">
                  <td colspan="6" class="p-6 text-center text-slate-400">No students found.</td>
                </tr>
                <tr v-for="(student, idx) in studentsApi.students.value" :key="student.id" :class="idx % 2 === 1 ? 'bg-[#e0f7fa]/10' : 'bg-white'">
                  <td class="p-3 border-r border-slate-100 text-center font-bold text-slate-600">{{ student.student_id }}</td>
                  <td class="p-3 border-r border-slate-100 font-bold text-slate-800">{{ student.name }}</td>
                  <td class="p-3 border-r border-slate-100 text-slate-600">{{ student.subject }}</td>
                  <td class="p-3 border-r border-slate-100 text-center text-slate-600 font-bold">{{ student.class_name }}</td>
                  <td class="p-3 border-r border-slate-100 text-center text-cyan-700 font-extrabold bg-cyan-50/10">
                    {{ student.seat ? String(student.seat).padStart(2, '0') : '--' }}
                  </td>
                  <td class="p-3 text-center">
                    <div class="flex items-center justify-center gap-1.5">
                      <button @click="openEditModal(student)" class="bg-slate-100 border border-slate-200 text-slate-700 font-bold px-2.5 py-1 rounded-lg hover:bg-slate-200 outline-none">📝 Edit</button>
                      <button @click="handleDeleteStudent(student.id)" class="bg-red-50 border border-red-200 text-red-600 p-1 rounded-lg hover:bg-red-100 outline-none">🗑️</button>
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

        <div v-else-if="currentTab === 'halls'" class="animate-fade text-left max-w-6xl mx-auto pt-2 print:hidden">
          <div class="flex justify-between items-center mb-6">
            <h2 class="text-2xl font-bold text-[#1F384C] tracking-tight">Exam Hall Management</h2>
            <button @click="openAddHallModal" class="flex items-center gap-1.5 bg-[#D5F1F5] border border-[#BDE0E6] text-[#24425A] font-bold text-xs px-5 py-2 rounded-xl shadow-sm transition-all hover:bg-[#c3e6ec] outline-none">
              <span class="text-sm">＋</span> Add Hall
            </button>
          </div>

          <div class="bg-white border border-slate-200/60 rounded-3xl p-8 shadow-sm">
            <h3 class="text-xl font-bold text-[#1F384C] mb-5 tracking-wide">Exam Hall</h3>

            <div class="border border-slate-200/60 rounded-2xl overflow-hidden">
              <table class="w-full text-left border-collapse text-xs">
                <thead>
                  <tr class="bg-[#D3F2F6] border-b border-cyan-200 text-[#1F384C] font-bold">
                    <th class="p-4 border-r border-cyan-100/60 w-1/4 tracking-wide text-sm">Hall Name</th>
                    <th class="p-4 border-r border-cyan-100/60 text-center w-1/5 tracking-wide text-sm">Total Seats</th>
                    <th class="p-4 border-r border-cyan-100/60 text-center w-1/5 tracking-wide text-sm">Rows</th>
                    <th class="p-4 border-r border-cyan-100/60 text-center w-1/5 tracking-wide text-sm">Columns</th>
                    <th class="p-4 text-center w-1/5 tracking-wide text-sm">Actions</th>
                  </tr>
                </thead>
                <tbody class="divide-y divide-slate-100 font-medium text-slate-700 text-sm">
                  <tr v-if="hallsApi.isLoading.value">
                    <td colspan="5" class="p-6 text-center text-slate-400">Loading halls...</td>
                  </tr>
                  <tr v-else-if="hallsApi.halls.value.length === 0">
                    <td colspan="5" class="p-6 text-center text-slate-400">No exam halls yet. Click "Add Hall" to create one.</td>
                  </tr>
                  <tr v-for="hall in paginatedHalls" :key="hall.id" class="bg-white hover:bg-slate-50/50 transition-colors">
                    <td class="p-4 border-r border-slate-100 font-bold text-[#24425A]">{{ hall.name }}</td>
                    <td class="p-4 border-r border-slate-100 text-center font-bold text-slate-600">{{ hall.total_capacity }}</td>
                    <td class="p-4 border-r border-slate-100 text-center text-slate-500">{{ hall.rows }}</td>
                    <td class="p-4 border-r border-slate-100 text-center text-slate-500">{{ hall.columns }}</td>
                    <td class="p-4 text-center">
                      <div class="flex items-center justify-center gap-2">
                        <button @click="openEditHallModal(hall)" class="flex items-center gap-1 bg-slate-100 border border-slate-200 text-slate-700 font-bold px-3 py-1.5 rounded-lg text-[11px] hover:bg-slate-200 transition-colors outline-none">📝 Edit</button>
                        <button @click="handleDeleteHall(hall)" class="bg-red-50 border border-red-200 text-red-600 p-1.5 rounded-lg hover:bg-red-100 transition-colors outline-none">🗑️</button>
                      </div>
                    </td>
                  </tr>
                </tbody>
              </table>

              <div class="bg-white border-t border-slate-100 px-6 py-4 flex items-center justify-between text-xs font-bold text-slate-400">
                <span>Showing {{ hallRangeStart }} to {{ hallRangeEnd }} of {{ hallsApi.halls.value.length }} entries</span>
                <div class="flex items-center gap-1.5">
                  <button @click="prevHallPage" :disabled="currentHallPage === 1" class="px-3 py-1.5 text-slate-500 bg-white border border-slate-200 rounded-lg hover:bg-slate-50 disabled:opacity-40 text-xs font-medium outline-none">Prev</button>
                  <button v-for="page in totalHallPages" :key="page" @click="setHallPage(page)" :class="['w-7 h-7 flex items-center justify-center rounded-lg border text-xs font-bold transition-all outline-none', currentHallPage === page ? 'border-[#79cbd4] bg-[#BDF0FF] text-slate-800 shadow-3xs' : 'border-slate-200 bg-white text-slate-500 hover:bg-slate-50']">{{ page }}</button>
                  <button @click="nextHallPage" :disabled="currentHallPage === totalHallPages" class="px-3 py-1.5 text-slate-500 bg-white border border-slate-200 rounded-lg hover:bg-slate-50 disabled:opacity-40 text-xs font-medium outline-none">Next ➔</button>
                </div>
              </div>
            </div>
          </div>
        </div>

        <div v-else-if="currentTab === 'generate'" class="animate-fade text-left max-w-6xl mx-auto pt-2 print:hidden">
          <div class="mb-6">
            <h2 class="text-2xl font-bold text-[#1F384C] tracking-tight">Generate Seating Plan</h2>
            <p class="text-xs text-slate-400 font-medium mt-0.5">Customize and generate a seating plan for your exam session</p>
          </div>

          <div class="bg-white border border-slate-200/60 rounded-3xl p-8 shadow-sm min-h-[380px] flex flex-col justify-between">
            <div class="space-y-6 max-w-3xl">
              <h3 class="text-xl font-bold text-[#1F384C] mb-4 tracking-wide">Generate Seating Plan</h3>

              <p v-if="generateErrorMessage" class="text-red-500 text-sm font-semibold">{{ generateErrorMessage }}</p>

              <div class="relative">
                <label class="block text-[#1F384C] font-bold text-sm mb-2">Exam Session (Subject):</label>
                <button @click="isSessionDropdownOpen = !isSessionDropdownOpen; isHallDropdownOpen = false" type="button" class="w-full flex items-center justify-between bg-white border border-slate-200 rounded-xl px-4 py-3 text-slate-700 font-medium text-xs shadow-2xs outline-none">
                  <span :class="{ 'text-slate-300 font-normal': !selectedSession }">{{ selectedSession || 'Select Subject' }}</span>
                  <span class="text-slate-400 text-[10px]">▼</span>
                </button>
                <div v-if="isSessionDropdownOpen" class="absolute z-40 mt-1.5 w-full bg-white border border-slate-200 rounded-xl shadow-xl divide-y divide-slate-100 text-xs overflow-hidden">
                  <div v-if="knownSubjects.length === 0" class="px-4 py-2.5 text-slate-400">No students added yet</div>
                  <div v-for="subj in knownSubjects" :key="subj" @click="selectedSession = subj; isSessionDropdownOpen = false" class="px-4 py-2.5 text-slate-600 font-medium hover:bg-cyan-50/50 cursor-pointer transition-colors">{{ subj }}</div>
                </div>
              </div>

              <div class="relative">
                <label class="block text-[#1F384C] font-bold text-sm mb-2">Select Hall:</label>
                <button @click="isHallDropdownOpen = !isHallDropdownOpen; isSessionDropdownOpen = false" type="button" class="w-full flex items-center justify-between bg-white border border-slate-300 rounded-xl px-4 py-3 text-slate-700 font-medium text-xs shadow-2xs outline-none">
                  <span :class="{ 'text-slate-300 font-normal': !selectedGenerateHallId }">{{ hallsApi.halls.value.find(h => h.id === selectedGenerateHallId)?.name || 'Select Hall' }}</span>
                  <span class="text-slate-400 text-[10px]">▼</span>
                </button>
                <div v-if="isHallDropdownOpen" class="absolute z-40 mt-1.5 w-full bg-white border border-slate-200 rounded-xl shadow-xl divide-y divide-slate-100 text-xs overflow-hidden">
                  <div v-if="hallsApi.halls.value.length === 0" class="px-4 py-2.5 text-slate-400">No halls created yet</div>
                  <div v-for="hall in hallsApi.halls.value" :key="hall.id" @click="selectedGenerateHallId = hall.id; isHallDropdownOpen = false" class="px-4 py-2.5 text-slate-600 font-medium hover:bg-cyan-50/50 cursor-pointer transition-colors">{{ hall.name }} ({{ hall.total_capacity }} seats)</div>
                </div>
              </div>
            </div>

            <div class="flex justify-end pt-4">
              <button @click="handleGenerateTrigger" type="button" class="bg-[#7BCBC3] text-white font-bold text-xs px-6 py-2.5 rounded-xl shadow-sm transition-all hover:bg-[#68b7af] outline-none">
                <span>📑</span> Generate
              </button>
            </div>
          </div>
        </div>

        <div v-else-if="currentTab === 'seating'" class="animate-fade text-left max-w-7xl mx-auto pt-2 px-2 print:block print:w-full print:p-0">

          <div class="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4 mb-4 print:hidden">
            <div>
              <h2 class="text-3xl font-extrabold text-[#1E384C] tracking-tight font-sans">Seating Plans</h2>
              <p class="text-xs font-bold text-slate-400 mt-1">Select dynamic viewing selectors to preview spatial map arrangements.</p>
            </div>
            <div class="flex items-center gap-2">
              <button @click="switchTab('generate')" class="flex items-center gap-1.5 bg-white border border-slate-200 text-slate-700 shadow-2xs font-bold text-xs px-4 py-2 rounded-xl hover:bg-slate-50 transition-all outline-none">
                <span class="text-cyan-600">🔄</span> Regenerate
              </button>
              <button @click="launchBrowserPrint" class="flex items-center gap-1.5 bg-white border border-slate-200 text-slate-700 shadow-2xs font-bold text-xs px-4 py-2 rounded-xl hover:bg-slate-50 transition-all outline-none">
                <span class="text-slate-500">🖨️</span> Print
              </button>
              <button @click="isExportModalOpen = true" class="flex items-center gap-1.5 bg-white border border-slate-200 text-slate-700 shadow-2xs font-bold text-xs px-4 py-2 rounded-xl hover:bg-slate-50 transition-all outline-none">
                <span class="text-slate-500">📥</span> Export
              </button>
            </div>
          </div>

          <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 mb-6 text-xs font-bold text-black print:hidden">
            <div class="bg-white border border-slate-200/80 rounded-2xl px-4 py-2.5 shadow-3xs flex flex-col justify-center">
              <span class="text-[10px] text-slate-400 uppercase font-bold">Target Room:</span>
              <select v-model="selectedHall" class="font-black bg-transparent border-none outline-none w-full text-slate-800 p-0 mt-0.5 cursor-pointer text-xs">
                <option v-if="availableHalls.length === 0" value="">No active plans yet</option>
                <option v-for="h in availableHalls" :key="h.hall_id" :value="h.hall_id">{{ h.hall_name }}</option>
              </select>
            </div>
            <div class="bg-white border border-slate-200/80 rounded-2xl px-4 py-2.5 shadow-3xs flex flex-col justify-center">
              <span class="text-[10px] text-slate-400 uppercase font-bold">Exam Session:</span>
              <select v-model="selectedSubject" class="font-black bg-transparent border-none outline-none w-full text-slate-800 p-0 mt-0.5 cursor-pointer text-xs">
                <option v-for="s in availableSubjectsForSelectedHall" :key="s" :value="s">{{ s }}</option>
              </select>
            </div>
            <div class="bg-white border border-slate-200/80 rounded-2xl px-5 py-4 shadow-3xs flex items-center justify-start gap-2">
              <span class="text-sm font-bold text-slate-400">Total Seats:</span>
              <span class="text-sm font-extrabold text-[#1E384C]">{{ activeHallMeta.total }}</span>
            </div>
            <div class="bg-white border border-slate-200/80 rounded-2xl px-5 py-4 shadow-3xs flex items-center justify-start gap-2">
              <span class="text-sm font-bold text-slate-400">Generated:</span>
              <span class="text-sm font-extrabold text-[#1E384C]">{{ seatingApi.generatedAt.value ? new Date(seatingApi.generatedAt.value).toLocaleDateString() : '—' }}</span>
            </div>
          </div>

          <div v-if="availableHalls.length === 0" class="text-center text-slate-400 font-bold text-sm py-10 print:hidden">
            No seating plans are currently active. Go to "Generate Seating" to create one.
          </div>

          <div v-else class="relative w-full">

            <div class="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start print:hidden">
              <div class="lg:col-span-9 bg-white border border-slate-200/60 rounded-3xl p-8 shadow-sm">
                <div class="w-64 bg-[#DBF7FA] border border-[#BBEBF0] text-[#1E384C] font-bold text-center text-xs py-2.5 rounded-xl mx-auto mb-10 tracking-wide">
                  Teacher Desk
                </div>

                <div class="grid gap-x-4 gap-y-6" :style="{ gridTemplateColumns: `repeat(${activeHallMeta.cols || 8}, minmax(0, 1fr))` }">
                  <div v-for="desk in seatingDesks" :key="desk.seatNum" class="bg-white border border-slate-200 rounded-xl p-2.5 text-center shadow-3xs flex flex-col justify-between items-center h-20 min-w-0">
                    <div class="text-[#1E384C] font-black text-xs leading-none mt-1">{{ desk.seatNum }}</div>
                    <div class="text-[10px] text-slate-800 font-extrabold w-full py-1 bg-slate-50 border border-slate-100 rounded-lg truncate">
                      {{ desk.studentId }}
                    </div>
                  </div>
                </div>
              </div>

              <div class="lg:col-span-3 bg-white border border-slate-200/60 rounded-2xl p-5 shadow-sm space-y-4">
                <h4 class="font-extrabold text-[#1E384C] text-sm border-b border-slate-100 pb-3 tracking-wide">Seating Plan Info</h4>
                <div class="space-y-4 text-xs font-bold text-slate-400">
                  <div class="flex justify-between items-center"><span>Hall:</span> <span class="text-[#1E384C] font-black text-sm">{{ seatingApi.hall.value ? seatingApi.hall.value.name : '—' }}</span></div>
                  <div class="flex justify-between items-center"><span>Subject:</span> <span class="text-[#1E384C] font-black text-sm">{{ seatingApi.subject.value || '—' }}</span></div>
                  <div class="flex justify-between items-center"><span>Rows:</span> <span class="text-[#1E384C] font-black text-sm">{{ activeHallMeta.rows }}</span></div>
                  <div class="flex justify-between items-center"><span>Columns:</span> <span class="text-[#1E384C] font-black text-sm">{{ activeHallMeta.cols }}</span></div>
                  <div class="flex justify-between items-center pt-3 border-t border-slate-100"><span>Total Seats:</span> <span class="text-[#1E384C] font-black text-sm">{{ activeHallMeta.total }}</span></div>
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

              <div class="grid gap-y-6 gap-x-2 w-full mx-auto" :style="{ gridTemplateColumns: `repeat(${activeHallMeta.cols || 8}, minmax(0, 1fr))` }">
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

        <div v-else-if="currentTab === 'audit'" class="animate-fade text-left max-w-6xl mx-auto pt-2 print:hidden">
          <div class="mb-6 flex justify-between items-center">
            <div>
              <h2 class="text-3xl font-extrabold text-[#1F384C] tracking-tight">System Logs</h2>
              <p class="text-xs text-slate-400 font-bold mt-0.5">Track User's Activities</p>
            </div>
            <button @click="handleDownloadAuditLogs" class="flex items-center gap-1.5 bg-[#A4E3EB] border border-[#89d5de] text-[#1F384C] font-black text-xs px-5 py-2.5 rounded-xl shadow-xs transition-all hover:opacity-90 outline-none">
              <span>📥</span> Download CSV
            </button>
          </div>

          <div class="bg-white border border-slate-200/60 rounded-3xl p-8 shadow-sm">

            <div class="relative max-w-xs mb-6 shadow-3xs rounded-xl overflow-hidden bg-white border border-slate-200">
              <span class="absolute left-4 top-3 text-slate-400 text-sm">🔍</span>
              <input v-model="auditSearchQuery" type="text" placeholder="Search by username...." class="w-full bg-transparent pl-11 pr-4 py-2.5 text-xs outline-none font-semibold text-slate-800 placeholder-slate-300" />
            </div>

            <div class="border border-slate-200/60 rounded-2xl overflow-hidden shadow-2xs">
              <table class="w-full text-left border-collapse text-xs">
                <thead>
                  <tr class="bg-[#D3F2F6] border-b border-cyan-200 text-[#1F384C] font-black text-sm tracking-wide h-12">
                    <th class="p-4 border-r border-cyan-200/60 w-1/5">User</th>
                    <th class="p-4 border-r border-cyan-200/60 w-1/5">Action</th>
                    <th class="p-4 border-r border-cyan-200/60 w-2/5">Details</th>
                    <th class="p-4">Timestamp</th>
                  </tr>
                </thead>
                <tbody class="divide-y divide-slate-100 text-sm font-semibold text-slate-700">
                  <tr v-if="auditApi.isLoading.value">
                    <td colspan="4" class="p-6 text-center text-slate-400">Loading logs...</td>
                  </tr>
                  <tr v-else-if="auditApi.logs.value.length === 0">
                    <td colspan="4" class="p-6 text-center text-slate-400">No activity recorded yet.</td>
                  </tr>
                  <tr v-for="log in auditApi.logs.value" :key="log.id" class="bg-white hover:bg-slate-50/40 transition-all h-16">
                    <td class="p-4 border-r border-slate-100 font-black text-[#24425A]">{{ log.user }}</td>
                    <td class="p-4 border-r border-slate-100 font-bold text-slate-700 text-xs">{{ log.action }}</td>
                    <td class="p-4 border-r border-slate-100 text-slate-600 text-xs">{{ log.details }}</td>
                    <td class="p-4 font-bold text-slate-800 text-xs">{{ new Date(log.timestamp).toLocaleString() }}</td>
                  </tr>
                </tbody>
              </table>

              <div class="bg-white border-t border-slate-100 px-6 py-4 flex items-center justify-between text-xs font-bold text-[#8FA4B5]">
                <span>Showing {{ auditApi.logs.value.length }} of {{ auditApi.totalCount.value }} entries</span>
                <div class="flex items-center gap-1">
                  <button @click="setAuditPage(currentAuditPage - 1)" :disabled="currentAuditPage === 1" class="px-3 py-1.5 text-slate-400 bg-white border border-slate-200 rounded-lg text-xs font-medium outline-none disabled:opacity-50">Prev</button>
                  <button v-for="page in auditApi.totalPages.value" :key="page" @click="setAuditPage(page)" :class="['w-7 h-7 flex items-center justify-center rounded-lg border text-xs font-bold outline-none transition-all', currentAuditPage === page ? 'border-[#79cbd4] bg-[#BDF0FF] text-slate-800 shadow-3xs' : 'border-slate-200 bg-white text-slate-500 hover:bg-slate-50']">{{ page }}</button>
                  <button @click="setAuditPage(currentAuditPage + 1)" :disabled="currentAuditPage === auditApi.totalPages.value" class="px-3 py-1.5 text-slate-400 bg-white border border-slate-200 rounded-lg flex items-center gap-1 text-xs font-medium outline-none disabled:opacity-50">
                    Next <span class="text-[10px] font-black">➔</span>
                  </button>
                </div>
              </div>

            </div>
          </div>
        </div>

        <div v-else-if="currentTab === 'account'" class="animate-fade text-left max-w-6xl mx-auto pt-2 print:hidden">
          <div class="flex justify-between items-center mb-6">
            <h2 class="text-3xl font-extrabold text-[#1F384C] tracking-tight font-sans">Manage User Accounts</h2>
            <button @click="openAddAccountModal" class="flex items-center gap-1.5 bg-[#A4E3EB] border border-[#89d5de] text-[#1F384C] font-black text-xs px-5 py-2.5 rounded-xl shadow-xs transition-all hover:opacity-90 outline-none">
              <span class="text-sm">＋</span> Add New User
            </button>
          </div>

          <div class="bg-white border border-slate-200/60 rounded-3xl p-8 shadow-sm">
            <div class="relative max-w-xs mb-6 shadow-3xs rounded-xl overflow-hidden bg-white border border-slate-200">
              <span class="absolute left-4 top-3 text-slate-400 text-sm">🔍</span>
              <input v-model="accountSearchQuery" type="text" placeholder="Search...." class="w-full bg-transparent pl-11 pr-4 py-2.5 text-xs outline-none font-semibold text-slate-800 placeholder-slate-300" />
            </div>

            <div class="border border-slate-200/60 rounded-2xl overflow-hidden shadow-2xs">
              <table class="w-full text-left border-collapse text-xs table-fixed">
                <thead>
                  <tr class="bg-[#D3F2F6] border-b border-cyan-200 text-[#1F384C] font-black text-sm tracking-wide h-14">
                    <th class="p-4 border-r border-cyan-200/60 w-[22%] text-left pl-6">Username</th>
                    <th class="p-4 border-r border-cyan-200/60 w-[16%] text-left">Role</th>
                    <th class="p-4 border-r border-cyan-200/60 w-[27%] text-left">Email</th>
                    <th class="p-4 border-r border-cyan-200/60 w-[15%] text-center">Status</th>
                    <th class="p-4 border-r border-cyan-200/60 w-[20%] text-center">Joined</th>
                    <th class="p-4 text-center w-[15%]">Actions</th>
                  </tr>
                </thead>
                <tbody class="divide-y divide-slate-100 text-sm font-semibold text-slate-700">
                  <tr v-if="accountsApi.isLoading.value">
                    <td colspan="6" class="p-6 text-center text-slate-400">Loading accounts...</td>
                  </tr>
                  <tr v-else-if="accountsApi.accounts.value.length === 0">
                    <td colspan="6" class="p-6 text-center text-slate-400">No accounts found.</td>
                  </tr>
                  <tr v-for="user in accountsApi.accounts.value" :key="user.id" class="bg-white transition-all h-20 hover:bg-slate-50/40">
                    <td class="p-4 border-r border-slate-100 flex items-center gap-3 h-20 pl-6">
                      <div class="w-8 h-8 bg-slate-900 rounded-full flex items-center justify-center text-white shrink-0 overflow-hidden shadow-sm">
                        <svg class="w-5 h-5" fill="currentColor" viewBox="0 0 24 24"><path d="M12 12c2.21 0 4-1.79 4-4s-1.79-4-4-4-4 1.79-4 4 1.79 4 4 4zm0 2c-2.67 0-8 1.34-8 4v2h16v-2c0-2.66-5.33-4-8-4z" /></svg>
                      </div>
                      <span class="text-[#1F384C] font-extrabold text-sm tracking-wide truncate">{{ user.username }}</span>
                    </td>
                    <td class="p-4 border-r border-slate-100 text-slate-700 font-bold text-xs capitalize">{{ user.role ? user.role.replace('_', ' ') : '—' }}</td>
                    <td class="p-4 border-r border-slate-100 font-medium text-slate-600 text-xs break-all truncate max-w-xs">{{ user.email }}</td>
                    <td class="p-4 border-r border-slate-100 text-center">
                      <button @click="toggleAccountActive(user)" type="button" :class="['inline-block text-xs font-black px-4 py-1.5 rounded-2xl w-24 text-center transition-all shadow-3xs border outline-none', user.is_active ? 'bg-[#D1FAE5] text-[#065F46] border-emerald-200 hover:bg-emerald-200' : 'bg-[#E5E7EB] text-[#374151] border-gray-300 hover:bg-gray-200']">
                        {{ user.is_active ? 'Active' : 'Inactive' }}
                      </button>
                    </td>
                    <td class="p-4 border-r border-slate-100 text-center font-bold text-slate-500 text-xs tracking-tight">{{ new Date(user.date_joined).toLocaleDateString() }}</td>
                    <td class="p-4 text-center">
                      <div class="flex items-center justify-center gap-1.5">
                        <button @click="openEditAccountModal(user)" class="bg-white border border-slate-200 text-slate-700 font-bold px-3 py-1.5 rounded-xl hover:bg-slate-100 flex items-center gap-1 text-xs shadow-3xs outline-none">📝 Edit</button>
                        <button @click="handleDeleteAccount(user)" class="bg-red-50 border border-red-200 text-red-600 p-2 rounded-xl hover:bg-red-100 shadow-3xs outline-none">🗑️</button>
                      </div>
                    </td>
                  </tr>
                </tbody>
              </table>

              <div class="bg-white border-t border-slate-100 px-6 py-4 flex items-center justify-between text-xs font-bold">
                <span class="text-slate-400">Showing {{ accountsApi.accounts.value.length }} of {{ accountsApi.totalCount.value }} entries</span>
                <div class="flex items-center gap-1">
                  <button @click="setAccountPage(currentAccountPage - 1)" :disabled="currentAccountPage === 1" class="px-2.5 h-7 bg-white border border-slate-200 rounded-lg text-slate-500 disabled:opacity-40 outline-none">Prev</button>
                  <button v-for="page in accountsApi.totalPages.value" :key="page" @click="setAccountPage(page)" :class="['w-7 h-7 flex items-center justify-center border text-xs font-bold outline-none transition-all rounded-lg', currentAccountPage === page ? 'bg-[#A8E6ED] text-slate-900 border-cyan-300' : 'border-slate-200 bg-white text-slate-500 hover:bg-slate-50']">{{ page }}</button>
                  <button @click="setAccountPage(currentAccountPage + 1)" :disabled="currentAccountPage === accountsApi.totalPages.value" class="px-2.5 h-7 bg-white border border-slate-200 rounded-lg text-slate-500 disabled:opacity-40 outline-none">Next</button>
                </div>
              </div>

            </div>
          </div>
        </div>

        <div v-else-if="currentTab === 'config'" class="animate-fade text-left max-w-4xl mx-auto pt-2 print:hidden">
          <div class="mb-6">
            <h2 class="text-3xl font-extrabold text-[#1F384C] tracking-tight font-sans">System Configuration</h2>
            <p class="text-xs font-bold text-slate-400 mt-1">Manage system configuration and settings</p>
          </div>

          <div class="bg-white border border-slate-200/60 rounded-2xl p-6 shadow-sm">
            <div class="flex items-center gap-2 font-bold text-base text-[#1F384C] mb-5 pb-2 border-b border-slate-100">
              <span class="text-lg">⚙️</span> Seating &amp; Access Settings
            </div>

            <p v-if="configSaveMessage" class="text-emerald-500 text-xs font-semibold mb-4">{{ configSaveMessage }}</p>

            <div class="space-y-6 max-w-2xl text-sm font-semibold text-slate-700">
              <div class="flex items-center justify-between">
                <div>
                  <span class="text-[#1F384C] block">Enforce Spacing Rules</span>
                  <span class="text-[11px] text-slate-400 font-normal">Avoid seating same-class students next to each other when generating</span>
                </div>
                <label class="relative inline-flex items-center cursor-pointer select-none shrink-0 ml-4">
                  <input type="checkbox" v-model="configApi.config.value.enforce_spacing_rules" class="sr-only peer" />
                  <div class="w-11 h-6 bg-slate-200 peer-focus:outline-none rounded-full peer peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:left-[2px] after:bg-white after:border-slate-300 after:border after:rounded-full after:h-5 after:w-5 after:transition-all peer-checked:bg-cyan-500"></div>
                </label>
              </div>

              <div class="flex items-center justify-between">
                <div>
                  <span class="text-[#1F384C] block">Allow Self-Registration</span>
                  <span class="text-[11px] text-slate-400 font-normal">If off, the public Sign Up page is disabled - you create all accounts manually</span>
                </div>
                <label class="relative inline-flex items-center cursor-pointer select-none shrink-0 ml-4">
                  <input type="checkbox" v-model="configApi.config.value.allow_self_registration" class="sr-only peer" />
                  <div class="w-11 h-6 bg-slate-200 peer-focus:outline-none rounded-full peer peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:left-[2px] after:bg-white after:border-slate-300 after:border after:rounded-full after:h-5 after:w-5 after:transition-all peer-checked:bg-cyan-500"></div>
                </label>
              </div>

              <div class="grid grid-cols-1 md:grid-cols-3 items-center gap-4">
                <label class="md:col-span-1 text-[#1F384C]">Plan Visibility Window (days):</label>
                <div class="md:col-span-2">
                  <input v-model.number="configApi.config.value.seating_plan_active_days" type="number" min="1" class="w-24 bg-white border border-slate-200 rounded-lg px-3 py-2 text-slate-800 font-medium text-xs outline-none focus:border-cyan-400 transition-colors" />
                  <span class="text-[11px] text-slate-400 ml-2">How long a generated plan stays visible before it's hidden (data stays in the database either way)</span>
                </div>
              </div>

              <div class="grid grid-cols-1 md:grid-cols-3 items-start gap-4">
                <label class="md:col-span-1 text-[#1F384C]">Site Announcement:</label>
                <div class="md:col-span-2">
                  <input v-model="configApi.config.value.site_announcement" type="text" placeholder="e.g. Exams start Monday" class="w-full bg-white border border-slate-200 rounded-lg px-4 py-2 text-slate-800 font-medium text-xs outline-none focus:border-cyan-400 transition-colors" />
                  <span class="text-[11px] text-slate-400 block mt-1">Optional banner shown to all users. Leave blank to show nothing.</span>
                </div>
              </div>

              <div class="flex justify-end pt-2">
                <button @click="handleSaveConfig" class="bg-[#86D5DD] hover:bg-cyan-500 text-white font-extrabold text-xs px-6 py-2 rounded-xl transition-all tracking-wide outline-none shadow-3xs">Save Configuration</button>
              </div>
            </div>
          </div>
        </div>

        <div v-else-if="currentTab === 'report'" class="animate-fade text-left max-w-7xl mx-auto pt-2 print:hidden">
          <div class="flex justify-between items-center border-b border-slate-200 pb-4 mb-8">
            <h2 class="text-3xl font-black text-slate-800 tracking-tight">Reports</h2>
            <button @click="handleExportReport" :disabled="!reportApi.report.value" class="flex items-center gap-2 bg-[#89DCE2] border border-cyan-200 text-slate-800 font-extrabold text-xs px-5 py-2 rounded-xl shadow-xs hover:bg-[#7bcad0] transition-all outline-none disabled:opacity-50">
              <span>📄</span> Export Report
            </button>
          </div>

          <div v-if="reportApi.isLoading.value" class="text-center text-slate-400 font-bold py-10">Loading report...</div>

          <template v-else-if="reportApi.report.value">
            <div class="grid grid-cols-1 md:grid-cols-4 gap-6 mb-10">
              <div class="bg-[#E4F8FA] border border-cyan-100 rounded-2xl p-6 shadow-xs flex items-center gap-6">
                <span class="text-4xl">🎓</span>
                <div>
                  <div class="text-xs font-bold text-slate-700 uppercase tracking-wider">Total Students</div>
                  <div class="text-3xl font-black text-slate-800 mt-1">{{ reportApi.report.value.total_students }}</div>
                </div>
              </div>
              <div class="bg-[#E4F8FA] border border-cyan-100 rounded-2xl p-6 shadow-xs flex items-center gap-6">
                <span class="text-4xl">🏫</span>
                <div>
                  <div class="text-xs font-bold text-slate-700 uppercase tracking-wider">Total Halls</div>
                  <div class="text-3xl font-black text-slate-800 mt-1">{{ reportApi.report.value.total_halls }}</div>
                </div>
              </div>
              <div class="bg-[#E4F8FA] border border-cyan-100 rounded-2xl p-6 shadow-xs flex items-center gap-6">
                <span class="text-4xl">📅</span>
                <div>
                  <div class="text-xs font-bold text-slate-700 uppercase tracking-wider">Currently Active Plans</div>
                  <div class="text-3xl font-black text-slate-800 mt-1">{{ reportApi.report.value.currently_active_plans }}</div>
                </div>
              </div>
              <div class="bg-[#E4F8FA] border border-cyan-100 rounded-2xl p-6 shadow-xs flex items-center gap-6">
                <span class="text-4xl">📥</span>
                <div>
                  <div class="text-xs font-bold text-slate-700 uppercase tracking-wider">Plans Ever Generated</div>
                  <div class="text-3xl font-black text-slate-800 mt-1">{{ reportApi.report.value.total_seating_plans_ever_generated }}</div>
                </div>
              </div>
            </div>

            <div class="bg-white border border-slate-200/70 rounded-3xl p-8 shadow-xs">
              <h3 class="text-xl font-bold text-slate-800 tracking-wide mb-6">Halls Overview (Currently Active Plans)</h3>

              <div class="border border-slate-200/60 rounded-2xl overflow-hidden shadow-3xs">
                <table class="w-full text-left border-collapse text-xs">
                  <thead>
                    <tr class="bg-[#D3F2F6] border-b border-cyan-200 text-slate-800 font-extrabold text-sm h-14">
                      <th class="p-4 border-r border-cyan-100 w-1/4 pl-6">Hall</th>
                      <th class="p-4 border-r border-cyan-100 w-1/4">Total Capacity</th>
                      <th class="p-4 border-r border-cyan-100 w-1/4">Active Plans</th>
                      <th class="p-4 w-1/4">Occupied Seats</th>
                    </tr>
                  </thead>
                  <tbody class="divide-y divide-slate-100 text-sm font-semibold text-slate-700">
                    <tr v-if="reportApi.report.value.halls.length === 0">
                      <td colspan="4" class="p-8 text-center text-slate-400 font-medium">No exam halls yet.</td>
                    </tr>
                    <tr v-for="row in reportApi.report.value.halls" :key="row.hall_name" class="h-16 hover:bg-cyan-50/10 transition-colors">
                      <td class="p-4 border-r border-slate-100 font-bold text-slate-800 pl-6">{{ row.hall_name }}</td>
                      <td class="p-4 border-r border-slate-100 text-slate-600">{{ row.total_capacity }}</td>
                      <td class="p-4 border-r border-slate-100 text-slate-600">{{ row.active_plans }}</td>
                      <td class="p-4 text-cyan-800 font-medium">{{ row.occupied_seats }}</td>
                    </tr>
                  </tbody>
                </table>
              </div>
            </div>
          </template>
        </div>

        <div v-else-if="currentTab === 'settings'" class="animate-fade text-left max-w-5xl mx-auto pt-2 print:hidden">

          <div class="flex justify-between items-center border-b border-slate-200 pb-4 mb-8">
            <h2 class="text-3xl font-black text-slate-800 tracking-tight font-sans">Settings</h2>
            <button @click="handleLogout" class="flex items-center gap-2 bg-[#85DBE1] border border-cyan-200 text-slate-900 font-extrabold text-xs px-5 py-2 rounded-xl shadow-xs hover:opacity-90 transition-all outline-none">
              <span>🚪</span> Log out
            </button>
          </div>

          <div class="space-y-8">
            <div class="bg-white border border-slate-200/70 rounded-3xl overflow-hidden shadow-sm">
              <div class="bg-[#E4F9FC] border-b border-cyan-100/70 px-6 py-3.5 flex items-center gap-2.5">
                <span class="text-sm">👤</span>
                <h3 class="font-extrabold text-slate-800 text-base tracking-wide">Profile Settings</h3>
              </div>

              <div class="p-8 grid grid-cols-1 md:grid-cols-12 gap-8 items-center">
                <div class="md:col-span-7 space-y-5 text-sm font-bold text-slate-700">
                  <p v-if="profileAlertMessage" :class="profileAlertType === 'success' ? 'text-emerald-500' : 'text-red-500'" class="text-[12px] font-semibold">{{ profileAlertMessage }}</p>
                  <div class="grid grid-cols-1 sm:grid-cols-4 items-center gap-4">
                    <label class="sm:col-span-1 text-left text-slate-800 text-sm">First Name</label>
                    <input v-model="profile.first_name" type="text" class="sm:col-span-3 w-full bg-white border border-slate-300 rounded-lg px-4 py-2 text-slate-800 font-medium text-xs outline-none focus:border-cyan-400 shadow-3xs transition-all" />
                  </div>
                  <div class="grid grid-cols-1 sm:grid-cols-4 items-center gap-4">
                    <label class="sm:col-span-1 text-left text-slate-800 text-sm">Last Name</label>
                    <input v-model="profile.last_name" type="text" class="sm:col-span-3 w-full bg-white border border-slate-300 rounded-lg px-4 py-2 text-slate-800 font-medium text-xs outline-none focus:border-cyan-400 shadow-3xs transition-all" />
                  </div>
                  <div class="grid grid-cols-1 sm:grid-cols-4 items-center gap-4">
                    <label class="sm:col-span-1 text-left text-slate-800 text-sm">Username</label>
                    <input :value="profile.username" disabled type="text" class="sm:col-span-3 w-full bg-slate-100 border border-slate-300 rounded-lg px-4 py-2 text-slate-400 font-medium text-xs outline-none cursor-not-allowed" />
                  </div>
                  <div class="grid grid-cols-1 sm:grid-cols-4 items-center gap-4">
                    <label class="sm:col-span-1 text-left text-slate-800 text-sm">Email</label>
                    <input v-model="profile.email" type="email" class="sm:col-span-3 w-full bg-white border border-slate-300 rounded-lg px-4 py-2 text-slate-800 font-medium text-xs outline-none focus:border-cyan-400 shadow-3xs transition-all" />
                  </div>
                </div>

                <div class="md:col-span-5 flex flex-col items-center justify-center border-l-0 md:border-l border-slate-100 pl-0 md:pl-8 py-2">
                  <span class="text-xs font-extrabold text-slate-700 uppercase tracking-wider mb-3">Profile Picture</span>
                  <div class="w-24 h-24 bg-slate-900 rounded-full flex items-center justify-center text-white shadow-md overflow-hidden mb-4">
                    <svg class="w-14 h-14" fill="currentColor" viewBox="0 0 24 24"><path d="M12 12c2.21 0 4-1.79 4-4s-1.79-4-4-4-4 1.79-4 4 1.79 4 4 4zm0 2c-2.67 0-8 1.34-8 4v2h16v-2c0-2.66-5.33-4-8-4z" /></svg>
                  </div>
                  <button @click="handleUpdateProfile" class="bg-[#82DCE2] border border-cyan-100 text-slate-800 font-black text-xs px-5 py-2 rounded-xl shadow-xs hover:bg-[#72cbd0] transition-all outline-none">
                    Save Profile
                  </button>
                </div>
              </div>
            </div>

            <div class="bg-white border border-slate-200/70 rounded-3xl overflow-hidden shadow-sm">
              <div class="bg-[#E4F9FC] border-b border-cyan-100/70 px-6 py-3.5 flex items-center gap-2.5">
                <span class="text-sm">🛡️</span>
                <h3 class="font-extrabold text-slate-800 text-base tracking-wide">Manage Password</h3>
              </div>

              <div class="p-8 space-y-5 max-w-4xl text-sm font-bold text-slate-700">
                <p v-if="passwordAlertMessage" :class="passwordAlertType === 'success' ? 'text-emerald-500' : 'text-red-500'" class="text-[12px] font-semibold">{{ passwordAlertMessage }}</p>
                <div class="grid grid-cols-1 sm:grid-cols-4 items-center gap-4">
                  <label class="sm:col-span-1 text-left text-slate-800 text-sm">Current Password</label>
                  <input v-model="passwordForm.current" type="password" class="sm:col-span-2 w-full bg-white border border-slate-300 rounded-lg px-4 py-2 text-slate-800 font-medium text-xs outline-none focus:border-cyan-400 shadow-3xs transition-all" />
                </div>
                <div class="grid grid-cols-1 sm:grid-cols-4 items-center gap-4">
                  <label class="sm:col-span-1 text-left text-slate-800 text-sm">New Password</label>
                  <input v-model="passwordForm.new" type="password" class="sm:col-span-2 w-full bg-white border border-slate-300 rounded-lg px-4 py-2 text-slate-800 font-medium text-xs outline-none focus:border-cyan-400 shadow-3xs transition-all" />
                </div>
                <div class="grid grid-cols-1 sm:grid-cols-4 items-center gap-4">
                  <label class="sm:col-span-1 text-left text-slate-800 text-sm">Confirm Password</label>
                  <div class="sm:col-span-3 flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4 w-full">
                    <input v-model="passwordForm.confirm" type="password" class="w-full sm:w-2/3 bg-white border border-slate-300 rounded-lg px-4 py-2 text-slate-800 font-medium text-xs outline-none focus:border-cyan-400 shadow-3xs transition-all" />
                    <button @click="handleUpdatePassword" class="bg-[#82DCE2] border border-cyan-100 text-slate-800 font-black text-xs px-6 py-2 rounded-xl shadow-xs hover:bg-[#72cbd0] transition-all outline-none shrink-0">
                      Update Password
                    </button>
                  </div>
                </div>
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

    <div v-if="isAddModalOpen" class="fixed inset-0 z-50 bg-slate-900/30 backdrop-blur-sm flex items-center justify-center p-4">
      <div class="bg-white rounded-2xl w-full max-w-sm shadow-2xl p-5 border border-slate-100 text-left animate-fade">
        <h3 class="font-extrabold text-slate-800 text-sm border-b pb-2 mb-3">＋ Add Student Record</h3>
        <p v-if="modalErrorMessage" class="text-red-500 text-xs font-semibold mb-2">{{ modalErrorMessage }}</p>
        <div class="space-y-3 text-xs font-bold text-slate-600">
          <div><label class="block mb-0.5">Student ID</label><input v-model="studentForm.id" type="text" placeholder="e.g. 202543" class="w-full bg-white border border-slate-200 rounded-lg px-2.5 py-1.5 outline-none text-slate-800 font-medium" /></div>
          <div><label class="block mb-0.5">Full Name</label><input v-model="studentForm.name" type="text" placeholder="e.g. Long Oudom" class="w-full bg-white border border-slate-200 rounded-lg px-2.5 py-1.5 outline-none text-slate-800 font-medium" /></div>
          <div class="grid grid-cols-2 gap-2">
            <div><label class="block mb-0.5">Subject</label><input v-model="studentForm.subject" type="text" class="w-full bg-white border border-slate-200 rounded-lg px-2.5 py-1.5 outline-none text-slate-800 font-medium" /></div>
            <div><label class="block mb-0.5">Class</label><input v-model="studentForm.class" type="text" class="w-full bg-white border border-slate-200 rounded-lg px-2.5 py-1.5 outline-none text-slate-800 font-medium" /></div>
          </div>
        </div>
        <div class="flex justify-end gap-2 mt-4 pt-2 border-t">
          <button @click="isAddModalOpen = false" class="px-3 py-1.5 border rounded-xl text-xs text-slate-600 outline-none">Cancel</button>
          <button @click="handleAddStudent" class="px-3 py-1.5 bg-[#79cbd4] text-white font-bold text-xs rounded-xl shadow-sm outline-none">Save Student</button>
        </div>
      </div>
    </div>

    <div v-if="isEditModalOpen" class="fixed inset-0 z-50 bg-slate-900/30 backdrop-blur-sm flex items-center justify-center p-4">
      <div class="bg-white rounded-2xl w-full max-w-sm shadow-2xl p-5 border border-slate-100 text-left animate-fade">
        <h3 class="font-extrabold text-slate-800 text-sm border-b pb-2 mb-3">📝 Edit Student Record</h3>
        <p v-if="modalErrorMessage" class="text-red-500 text-xs font-semibold mb-2">{{ modalErrorMessage }}</p>
        <div class="space-y-3 text-xs font-bold text-slate-600">
          <div><label class="block mb-0.5">Student ID</label><input v-model="studentForm.id" type="text" class="w-full bg-white border border-slate-200 rounded-lg px-2.5 py-1.5 outline-none text-slate-800 font-medium" /></div>
          <div><label class="block mb-0.5">Full Name</label><input v-model="studentForm.name" type="text" class="w-full bg-white border border-slate-200 rounded-lg px-2.5 py-1.5 outline-none text-slate-800 font-medium" /></div>
          <div class="grid grid-cols-2 gap-2">
            <div><label class="block mb-0.5">Subject</label><input v-model="studentForm.subject" type="text" class="w-full bg-white border border-slate-200 rounded-lg px-2.5 py-1.5 outline-none text-slate-800 font-medium" /></div>
            <div><label class="block mb-0.5">Class</label><input v-model="studentForm.class" type="text" class="w-full bg-white border border-slate-200 rounded-lg px-2.5 py-1.5 outline-none text-slate-800 font-medium" /></div>
          </div>
        </div>
        <div class="flex justify-end gap-2 mt-4 pt-2 border-t">
          <button @click="isEditModalOpen = false" class="px-3 py-1.5 border rounded-xl text-xs text-slate-600 outline-none">Cancel</button>
          <button @click="handleEditStudent" class="px-3 py-1.5 bg-[#79cbd4] text-white font-bold text-xs rounded-xl shadow-sm outline-none">Update Changes</button>
        </div>
      </div>
    </div>

    <div v-if="isAddHallModalOpen" class="fixed inset-0 z-50 bg-slate-900/30 backdrop-blur-sm flex items-center justify-center p-4">
      <div class="bg-white rounded-2xl w-full max-w-sm shadow-2xl p-5 border border-slate-100 text-left animate-fade">
        <h3 class="font-extrabold text-slate-800 text-sm border-b pb-2 mb-3">{{ hallForm.id ? '📝 Edit Exam Hall' : '＋ Add Exam Hall Configuration' }}</h3>
        <p v-if="modalErrorMessage" class="text-red-500 text-xs font-semibold mb-2">{{ modalErrorMessage }}</p>
        <div class="space-y-3 text-xs font-bold text-slate-600">
          <div><label class="block mb-0.5">Hall Name</label><input v-model="hallForm.name" type="text" placeholder="e.g. Hall D" class="w-full bg-white border border-slate-200 rounded-lg px-2.5 py-1.5 outline-none text-slate-800 font-medium" /></div>
          <div class="grid grid-cols-2 gap-2">
            <div><label class="block mb-0.5">Rows</label><input v-model="hallForm.rows" type="number" placeholder="e.g. 6" class="w-full bg-white border border-slate-200 rounded-lg px-2.5 py-1.5 outline-none text-slate-800 font-medium" /></div>
            <div><label class="block mb-0.5">Columns</label><input v-model="hallForm.cols" type="number" placeholder="e.g. 10" class="w-full bg-white border border-slate-200 rounded-lg px-2.5 py-1.5 outline-none text-slate-800 font-medium" /></div>
          </div>
        </div>
        <div class="flex justify-end gap-2 mt-4 pt-2 border-t">
          <button @click="isAddHallModalOpen = false" class="px-3 py-1.5 border rounded-xl text-xs text-slate-600 outline-none">Cancel</button>
          <button @click="handleAddHall" class="px-3 py-1.5 bg-[#79cbd4] text-white font-bold text-xs rounded-xl shadow-sm outline-none">Save Room Matrix</button>
        </div>
      </div>
    </div>

    <div v-if="isAddAccountModalOpen" class="fixed inset-0 z-50 bg-slate-900/30 backdrop-blur-sm flex items-center justify-center p-4">
      <div class="bg-white rounded-2xl w-full max-w-sm shadow-2xl p-5 border border-slate-100 text-left animate-fade">
        <h3 class="font-extrabold text-slate-800 text-sm border-b pb-2 mb-3">＋ Add New User Account</h3>
        <p v-if="accountModalError" class="text-red-500 text-xs font-semibold mb-2">{{ accountModalError }}</p>
        <div class="space-y-3 text-xs font-bold text-slate-600">
          <div><label class="block mb-0.5">Username</label><input v-model="accountForm.username" type="text" placeholder="e.g. janedoe" class="w-full bg-white border border-slate-200 rounded-lg px-2.5 py-1.5 outline-none text-slate-800 font-medium" /></div>
          <div><label class="block mb-0.5">Email Address</label><input v-model="accountForm.email" type="email" placeholder="e.g. jane@example.com" class="w-full bg-white border border-slate-200 rounded-lg px-2.5 py-1.5 outline-none text-slate-800 font-medium" /></div>
          <div><label class="block mb-0.5">Password</label><input v-model="accountForm.password" type="password" placeholder="At least 8 characters" class="w-full bg-white border border-slate-200 rounded-lg px-2.5 py-1.5 outline-none text-slate-800 font-medium" /></div>
          <div>
            <label class="block mb-0.5">Role</label>
            <select v-model="accountForm.role" class="w-full bg-white border border-slate-200 rounded-lg px-2.5 py-1.5 outline-none text-slate-800 font-medium">
              <option value="teacher">Teacher</option>
              <option value="officer">Examination Officer</option>
              <option value="super_admin">Super Admin</option>
            </select>
          </div>
        </div>
        <div class="flex justify-end gap-2 mt-4 pt-2 border-t">
          <button @click="isAddAccountModalOpen = false" class="px-3 py-1.5 border rounded-xl text-xs text-slate-600 outline-none">Cancel</button>
          <button @click="handleAddAccount" class="px-3 py-1.5 bg-[#79cbd4] text-white font-bold text-xs rounded-xl shadow-sm outline-none">Save User</button>
        </div>
      </div>
    </div>

    <div v-if="isEditAccountModalOpen" class="fixed inset-0 z-50 bg-slate-900/30 backdrop-blur-sm flex items-center justify-center p-4">
      <div class="bg-white rounded-2xl w-full max-w-sm shadow-2xl p-5 border border-slate-100 text-left animate-fade">
        <h3 class="font-extrabold text-slate-800 text-sm border-b pb-2 mb-3">📝 Edit User Account</h3>
        <p v-if="accountModalError" class="text-red-500 text-xs font-semibold mb-2">{{ accountModalError }}</p>
        <div class="space-y-3 text-xs font-bold text-slate-600">
          <div><label class="block mb-0.5">Username</label><input :value="accountForm.username" disabled type="text" class="w-full bg-slate-100 border border-slate-200 rounded-lg px-2.5 py-1.5 outline-none text-slate-400 cursor-not-allowed font-medium" /></div>
          <div><label class="block mb-0.5">Email Address</label><input v-model="accountForm.email" type="email" class="w-full bg-white border border-slate-200 rounded-lg px-2.5 py-1.5 outline-none text-slate-800 font-medium" /></div>
          <div><label class="block mb-0.5">New Password (leave blank to keep current)</label><input v-model="accountForm.password" type="password" placeholder="••••••••" class="w-full bg-white border border-slate-200 rounded-lg px-2.5 py-1.5 outline-none text-slate-800 font-medium" /></div>
          <div>
            <label class="block mb-0.5">Role</label>
            <select v-model="accountForm.role" class="w-full bg-white border border-slate-200 rounded-lg px-2.5 py-1.5 outline-none text-slate-800 font-medium">
              <option value="teacher">Teacher</option>
              <option value="officer">Examination Officer</option>
              <option value="super_admin">Super Admin</option>
            </select>
          </div>
        </div>
        <div class="flex justify-end gap-2 mt-4 pt-2 border-t">
          <button @click="isEditAccountModalOpen = false" class="px-3 py-1.5 border rounded-xl text-xs text-slate-600 outline-none">Cancel</button>
          <button @click="handleEditAccount" class="px-3 py-1.5 bg-[#79cbd4] text-white font-bold text-xs rounded-xl shadow-sm outline-none">Update Changes</button>
        </div>
      </div>
    </div>

  </div>
</template>

<style scoped>
.animate-fade { animation: fadeIn 0.25s ease-out forwards; }
@keyframes fadeIn { from { opacity: 0; transform: translateY(4px); } to { opacity: 1; transform: translateY(0); } }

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
