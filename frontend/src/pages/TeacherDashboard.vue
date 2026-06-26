<script setup>
import { ref, computed, onMounted, watch } from 'vue'
import { useRouter, useRoute } from 'vue-router' // <-- 1. Added useRoute
import logo from '../assets/logo.jpg'
import { useAuthStore } from '../stores/auth'
import { useStudents } from '../composables/useStudents'
import { useSeatingPlans } from '../composables/useSeatingPlans'
import { useProfile } from '../composables/useProfile'

const router = useRouter()
const route = useRoute() // <-- 2. Initialized route
const authStore = useAuthStore()
const studentsApi = useStudents()
const seatingApi = useSeatingPlans()
const profileApi = useProfile()

// --- Tab Navigation State ---
const currentTab = ref('dashboard')

// --- Profile Dropdown Menu State ---
const isProfileDropdownOpen = ref(false)
const toggleProfileDropdown = () => { isProfileDropdownOpen.value = !isProfileDropdownOpen.value }
const handleLogout = async () => {
  await authStore.logout()
  router.push('/login')
}

// --- Settings Interaction States ---
const profileAlertMessage = ref('')
const profileAlertType = ref('success')
const passwordAlertMessage = ref('')
const passwordAlertType = ref('success')

const clearAlerts = () => {
  profileAlertMessage.value = ''
  passwordAlertMessage.value = ''
}

// 🛑 3. URL SYNC: switchTab strictly defines `isFromUrl`
const switchTab = (tabName, isFromUrl = false) => {
  currentTab.value = tabName
  isProfileDropdownOpen.value = false
  clearAlerts()

  if (tabName === 'students') studentsApi.fetchStudents(searchQuery.value, currentPage.value)
  if (tabName === 'seating') seatingApi.fetchActivePlans()
  if (tabName === 'settings') profileApi.fetchProfile()

  // Tell the browser to save this tab click in its history!
  if (!isFromUrl) {
    router.push({ query: { tab: tabName } })
  }
}

// 🛑 4. URL SYNC: Watch for Back/Forward arrows
watch(() => route.query.tab, (newTab) => {
  const targetTab = newTab || 'dashboard'
  if (currentTab.value !== targetTab) {
    switchTab(targetTab, true)
  }
})

// --- Seating Plans tab: hall/subject dropdowns populated from currently active plans ---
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

const hallMeta = computed(() => ({
  total: seatingApi.hall.value ? seatingApi.hall.value.total_capacity : 0,
  rows: seatingApi.hall.value ? seatingApi.hall.value.rows : 0,
  cols: seatingApi.hall.value ? seatingApi.hall.value.columns : 0,
}))

// --- Student List Data ---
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
const nextPage = () => setPage(currentPage.value + 1)

// --- Print & Export Modal State Controllers ---
const isPrintPreviewOpen = ref(false)
const isExportModalOpen = ref(false)
const selectedExportFormat = ref('PDF')

const launchBrowserPrint = () => { window.print() }

const processExportAction = async () => {
  if (!selectedHall.value || !selectedSubject.value) return
  if (selectedExportFormat.value === 'CSV') {
    await seatingApi.downloadExport('csv', selectedHall.value, selectedSubject.value, {
      inc_numbers: 'true', inc_ids: 'true', inc_details: 'true',
    })
    isExportModalOpen.value = false
  } else {
    await seatingApi.downloadExport('pdf', selectedHall.value, selectedSubject.value)
    isExportModalOpen.value = false
  }
}

// --- Profile & Password Forms ---
const profile = computed(() => profileApi.profile.value)
const passwordForm = ref({ current: '', new: '', confirm: '' })

const handleUpdateProfile = async () => {
  const result = await profileApi.updateProfile({
    first_name: profile.value.first_name,
    last_name: profile.value.last_name,
    email: profile.value.email,
  })
  profileAlertType.value = result.success ? 'success' : 'error'
  profileAlertMessage.value = result.success ? 'Your profile details have been updated successfully!' : result.message
  setTimeout(() => { profileAlertMessage.value = '' }, 4000)
}

const handleUpdatePassword = async () => {
  if (!passwordForm.value.current || !passwordForm.value.new || !passwordForm.value.confirm) {
    passwordAlertType.value = 'error'
    passwordAlertMessage.value = 'Please complete all password input fields.'
    return
  }
  if (passwordForm.value.new.length < 8) {
    passwordAlertType.value = 'error'
    passwordAlertMessage.value = 'New password must be at least 8 characters long.'
    return
  }
  if (passwordForm.value.new !== passwordForm.value.confirm) {
    passwordAlertType.value = 'error'
    passwordAlertMessage.value = 'New password and confirmation fields do not match.'
    return
  }
  const result = await profileApi.changePassword({
    current_password: passwordForm.value.current,
    new_password: passwordForm.value.new,
  })
  passwordAlertType.value = result.success ? 'success' : 'error'
  passwordAlertMessage.value = result.success ? 'Your password has been changed successfully! Please log in again next time.' : result.message
  if (result.success) {
    passwordForm.value = { current: '', new: '', confirm: '' }
  }
  setTimeout(() => { passwordAlertMessage.value = '' }, 4000)
}

// 🛑 5. URL SYNC: Load the correct tab when hitting the page directly or back button
onMounted(() => {
  studentsApi.fetchStudents()
  const initialTab = route.query.tab || 'dashboard'
  switchTab(initialTab, true)
})
</script>

<template>
  <div class="h-screen w-screen bg-[#F4F9FB] flex font-sans text-[#1E293B] antialiased select-none overflow-hidden">

    <aside class="w-[260px] bg-[#E1F6F9] border-r border-[#CCEBF0] flex flex-col items-center py-6 shrink-0 h-full sticky top-0 print:hidden">
      <div class="flex items-center gap-3 px-6 mb-10 w-full justify-start">
        <img :src="logo" alt="Exam Hall Logo" class="w-10 h-10 rounded-xl object-contain bg-white p-1 shadow-sm" />
        <span class="font-extrabold text-[13px] text-[#0F172A] tracking-wide uppercase leading-tight">
          Exam Hall<br><span class="text-[#475569] font-semibold lowercase">generator</span>
        </span>
      </div>
      <nav class="w-full flex-1 px-3 space-y-1">
        <button @click="switchTab('dashboard')" :class="['w-full flex items-center gap-3.5 px-4 py-3 rounded-xl font-bold text-[14px] transition-all duration-200 outline-none text-left tracking-wide', currentTab === 'dashboard' ? 'bg-[#BCEBF5] text-[#0F172A]' : 'text-[#475569] hover:bg-[#D5F0F5]']"><span>📊</span> Dashboard</button>
        <button @click="switchTab('students')" :class="['w-full flex items-center gap-3.5 px-4 py-3 rounded-xl font-bold text-[14px] transition-all duration-200 outline-none text-left tracking-wide', currentTab === 'students' ? 'bg-[#BCEBF5] text-[#0F172A]' : 'text-[#475569] hover:bg-[#D5F0F5]']"><span>👤</span> Student Lists</button>
        <button @click="switchTab('seating')" :class="['w-full flex items-center gap-3.5 px-4 py-3 rounded-xl font-bold text-[14px] transition-all duration-200 outline-none text-left tracking-wide', currentTab === 'seating' ? 'bg-[#BCEBF5] text-[#0F172A]' : 'text-[#475569] hover:bg-[#D5F0F5]']"><span>📅</span> Seating Plans</button>
        <button @click="switchTab('settings')" :class="['w-full flex items-center gap-3.5 px-4 py-3 rounded-xl font-bold text-[14px] transition-all duration-200 outline-none text-left tracking-wide', currentTab === 'settings' ? 'bg-[#BCEBF5] text-[#0F172A]' : 'text-[#475569] hover:bg-[#D5F0F5]']"><span>⚙️</span> Settings</button>
      </nav>
    </aside>

    <div class="flex-1 flex flex-col min-w-0 h-full overflow-hidden relative print:p-0">

      <header class="bg-[#BCEBF5] h-[65px] px-8 flex items-center justify-between border-b border-[#A2DDEB] shrink-0 relative z-30 print:hidden">
        <div class="flex items-center gap-3">
          <span class="text-[#0F172A] font-extrabold text-[15px] tracking-wide">
            {{ currentTab === 'seating' ? '📋 Seating Plans Layout' : '📋 Dashboard Overview' }}
          </span>
        </div>
        <div class="relative">
          <button @click="toggleProfileDropdown" class="flex items-center gap-2.5 text-[#0F172A] font-bold text-[14px] transition-opacity hover:opacity-90">
            <span>Welcome, {{ authStore.username || 'Teacher' }}</span>
            <div class="w-[34px] h-[34px] bg-[#0F172A] rounded-full flex items-center justify-center border-2 border-white shadow-sm overflow-hidden text-white">
              <svg class="w-5 h-5" fill="currentColor" viewBox="0 0 24 24"><path d="M12 12c2.21 0 4-1.79 4-4s-1.79-4-4-4-4 1.79-4 4 1.79 4 4 4zm0 2c-2.67 0-8 1.34-8 4v2h16v-2c0-2.66-5.33-4-8-4z" /></svg>
            </div>
          </button>
          <div v-if="isProfileDropdownOpen" class="absolute right-0 mt-2 w-64 bg-white border border-[#CCEBF0] rounded-xl shadow-xl p-4 animate-fade">
            <div class="flex items-center gap-3 pb-3 border-b border-[#E2E8F0]">
              <div class="w-9 h-9 bg-[#0F172A] text-white rounded-full flex items-center justify-center">
                <svg class="w-5 h-5" fill="currentColor" viewBox="0 0 24 24"><path d="M12 12c2.21 0 4-1.79 4-4s-1.79-4-4-4-4 1.79-4 4 1.79 4 4 4zm0 2c-2.67 0-8 1.34-8 4v2h16v-2c0-2.66-5.33-4-8-4z" /></svg>
              </div>
              <div class="text-left">
                <h4 class="font-bold text-[13px] text-[#0F172A]">{{ profile.first_name || profile.username || 'Teacher' }}</h4>
                <p class="text-[11px] text-[#64748B]">@{{ authStore.username }}</p>
              </div>
            </div>
            <button @click="handleLogout" class="w-full text-left mt-2.5 font-bold text-[12px] text-[#475569] flex items-center gap-2 hover:text-red-500 transition-colors">🚪 Log out</button>
          </div>
        </div>
      </header>

      <div class="bg-[#F1FAFC] border-b border-[#E2E8F0] px-8 py-3 text-[12px] font-bold text-[#64748B] text-left shrink-0 print:hidden">
        Dashboard / <span class="text-[#0F172A] font-extrabold capitalize">{{ currentTab === 'seating' ? 'Seating Plans Layout' : currentTab }}</span>
      </div>

      <main class="flex-1 p-10 overflow-y-auto bg-[#F4F9FB] print:p-0 print:overflow-visible">

        <div v-if="currentTab === 'dashboard'" class="animate-fade text-left max-w-5xl mx-auto print:hidden">
          <h1 class="text-[28px] font-extrabold text-[#0F172A] mb-1 tracking-tight">Welcome back, Teacher!</h1>
          <p class="text-[14px] text-[#64748B] mb-8 font-medium">Manage your exam seating efficiently.</p>
          <div class="grid grid-cols-1 md:grid-cols-2 gap-6 max-w-4xl">
            <div class="bg-white border border-[#E2E8F0] rounded-xl shadow-sm overflow-hidden flex flex-col justify-between transition-all hover:shadow-md">
              <div class="p-6 flex items-start gap-4 bg-[#EBF9FC]">
                <span class="text-[32px]">👤</span>
                <div>
                  <h3 class="font-extrabold text-[#0F172A] text-[15px] tracking-wide uppercase">Student Lists</h3>
                  <p class="text-[12px] text-[#64748B] mt-0.5">View student roster (read-only)</p>
                </div>
              </div>
              <div class="p-5 bg-white text-center border-t border-[#F1F5F9]">
                <button @click="switchTab('students')" class="bg-[#66C3D0] hover:bg-[#52B2BF] text-white font-extrabold text-[12px] px-8 py-2.5 rounded-lg shadow-sm transition-all tracking-wider uppercase">View Students</button>
              </div>
            </div>
            <div class="bg-white border border-[#E2E8F0] rounded-xl shadow-sm overflow-hidden flex flex-col justify-between transition-all hover:shadow-md">
              <div class="p-6 flex items-start gap-4 bg-[#EBF9FC]">
                <span class="text-[32px]">🖨️</span>
                <div>
                  <h3 class="font-extrabold text-[#0F172A] text-[15px] tracking-wide uppercase">View/ Print Seating Plan</h3>
                  <p class="text-[12px] text-[#64748B] mt-0.5">Export PDF / Print Layout</p>
                </div>
              </div>
              <div class="p-5 bg-white text-center border-t border-[#F1F5F9]">
                <button @click="switchTab('seating')" class="bg-[#66C3D0] hover:bg-[#52B2BF] text-white font-extrabold text-[12px] px-8 py-2.5 rounded-lg shadow-sm transition-all tracking-wider uppercase">View / Print</button>
              </div>
            </div>
          </div>
        </div>

        <div v-if="currentTab === 'students'" class="animate-fade text-left max-w-5xl mx-auto print:hidden">
          <div class="mb-6">
            <h2 class="text-[22px] font-extrabold text-[#0F172A] tracking-tight">Student Lists</h2>
            <p class="text-[12px] text-[#64748B] font-medium mt-1">Read-only - contact an Exam Officer to add or edit students.</p>
          </div>

          <div class="flex flex-wrap items-center gap-4 mb-6">
            <div class="relative w-full sm:max-w-xs shadow-sm rounded-lg overflow-hidden bg-white border border-[#CBD5E1]">
              <input v-model="searchQuery" type="text" placeholder="Search by ID, name, subject, or class...." class="w-full bg-transparent px-4 py-2 text-[13px] outline-none font-medium text-[#1E293B] placeholder-[#94A3B8]" />
            </div>
          </div>

          <div class="bg-white rounded-xl border border-[#E2E8F0] shadow-sm overflow-hidden">
            <table class="w-full text-left border-collapse text-[13px]">
              <thead>
                <tr class="bg-[#EBF9FC] border-b border-[#CCEBF0] text-[#0F172A] font-bold">
                  <th class="p-4">Student ID</th>
                  <th class="p-4">Name</th>
                  <th class="p-4">Subject</th>
                  <th class="p-4 text-center">Class</th>
                  <th class="p-4 text-center">Current Seat</th>
                </tr>
              </thead>
              <tbody class="divide-y divide-[#F1F5F9] font-medium text-[#334155]">
                <tr v-if="studentsApi.isLoading.value">
                  <td colspan="5" class="p-6 text-center text-[#94A3B8]">Loading students...</td>
                </tr>
                <tr v-else-if="studentsApi.students.value.length === 0">
                  <td colspan="5" class="p-6 text-center text-[#94A3B8]">No students found.</td>
                </tr>
                <tr v-for="(student, idx) in studentsApi.students.value" :key="student.id" :class="idx % 2 === 1 ? 'bg-[#F8FAFC]' : 'bg-white'">
                  <td class="p-4 text-[#0F172A] font-bold">{{ student.student_id }}</td>
                  <td class="p-4 text-[#0F172A] font-bold">{{ student.name }}</td>
                  <td class="p-4 text-[#475569]">{{ student.subject }}</td>
                  <td class="p-4 text-center text-[#475569] font-bold">{{ student.class_name }}</td>
                  <td class="p-4 text-center text-[#0284C7] font-extrabold bg-[#F0F9FF]">{{ student.seat ?? '—' }}</td>
                </tr>
              </tbody>
            </table>
            <div class="bg-[#F8FAFC] border-t border-[#E2E8F0] px-6 py-4 flex items-center justify-between text-[12px] font-bold text-[#64748B]">
              <span>Showing {{ studentsApi.students.value.length }} of {{ studentsApi.totalCount.value }} entries</span>
              <div class="flex items-center gap-1">
                <button
                  v-for="p in studentsApi.totalPages.value"
                  :key="p"
                  @click="setPage(p)"
                  :class="['w-8 h-8 flex items-center justify-center rounded-lg border font-extrabold transition-all', currentPage === p ? 'bg-[#66C3D0] border-[#66C3D0] text-white' : 'bg-white border-[#CBD5E1] text-[#334155] hover:bg-[#F1F5F9]']"
                >{{ p }}</button>
                <button @click="nextPage" :disabled="currentPage === studentsApi.totalPages.value" class="px-3 py-2 text-[11px] rounded-lg bg-white border border-[#CBD5E1] text-[#334155] transition-colors hover:bg-[#F1F5F9] disabled:opacity-40">Next ➔</button>
              </div>
            </div>
          </div>
        </div>

        <div v-if="currentTab === 'seating'" class="animate-fade text-left max-w-7xl mx-auto">

          <div class="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4 mb-3 print:hidden">
            <div>
              <h2 class="text-[32px] font-black text-[#1E293B] tracking-tight font-sans">Seating Plans</h2>
              <p class="text-[13px] font-bold text-[#64748B] mt-0.5">Select customizable criteria filters to toggle active visual layouts maps.</p>
            </div>
            <div class="flex items-center gap-2.5">
              <button @click="isPrintPreviewOpen = true" type="button" class="flex items-center gap-1.5 bg-white border border-[#CBD5E1] text-[#1E293B] font-bold text-[12px] px-4 py-2 rounded-lg hover:bg-[#F8FAFC] shadow-sm transition-all">
                <span>🖨️</span> Print
              </button>
              <button @click="isExportModalOpen = true" type="button" class="flex items-center gap-1.5 bg-white border border-[#CBD5E1] text-[#1E293B] font-bold text-[12px] px-4 py-2 rounded-lg hover:bg-[#F8FAFC] shadow-sm transition-all">
                <span>📥</span> Export
              </button>
            </div>
          </div>

          <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 mb-6 text-[13px] font-bold text-[#1E293B] print:hidden">
            <div class="bg-white border border-[#CBD5E1] rounded-2xl px-4 py-3 shadow-sm flex flex-col justify-center">
              <span class="text-[10px] text-[#94A3B8] uppercase font-black tracking-wide">Target Room:</span>
              <select v-model="selectedHall" class="font-extrabold bg-transparent border-none outline-none w-full text-[#1E293B] p-0 mt-1 cursor-pointer text-[14px]">
                <option v-if="availableHalls.length === 0" value="">No active plans yet</option>
                <option v-for="h in availableHalls" :key="h.hall_id" :value="h.hall_id">{{ h.hall_name }}</option>
              </select>
            </div>
            <div class="bg-white border border-[#CBD5E1] rounded-2xl px-4 py-3 shadow-sm flex flex-col justify-center">
              <span class="text-[10px] text-[#94A3B8] uppercase font-black tracking-wide">Exam Session:</span>
              <select v-model="selectedSubject" class="font-extrabold bg-transparent border-none outline-none w-full text-[#1E293B] p-0 mt-1 cursor-pointer text-[14px]">
                <option v-for="s in availableSubjectsForSelectedHall" :key="s" :value="s">{{ s }}</option>
              </select>
            </div>
            <div class="bg-white border border-[#CBD5E1] rounded-2xl px-5 py-4 shadow-sm flex items-center justify-start gap-1">
              <span class="text-[14px] font-bold text-[#1E293B]">Total Seats:</span>
              <span class="text-[14px] font-extrabold text-[#0F172A]">{{ hallMeta.total }}</span>
            </div>
            <div class="bg-white border border-[#CBD5E1] rounded-2xl px-5 py-4 shadow-sm flex items-center justify-start gap-1">
              <span class="text-[14px] font-bold text-[#1E293B]">Generated:</span>
              <span class="text-[14px] font-extrabold text-[#0F172A]">{{ seatingApi.generatedAt.value ? new Date(seatingApi.generatedAt.value).toLocaleDateString() : '—' }}</span>
            </div>
          </div>

          <div v-if="availableHalls.length === 0" class="text-center text-[#94A3B8] font-bold text-[13px] py-10 print:hidden">
            No seating plans are currently active. Ask an Exam Officer to generate one.
          </div>

          <div v-else class="relative w-full">

            <!-- 🖥️ 1. WHAT YOU SEE ON SCREEN -->
            <div class="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start print:hidden">
              <div class="lg:col-span-9 bg-white border border-[#E2E8F0] rounded-[24px] p-8 shadow-sm w-full">
                <div class="w-[240px] bg-[#E1F6F9] border border-[#CCEBF0] text-[#0F172A] font-bold text-center text-[13px] py-2 rounded-2xl mx-auto mb-10 tracking-wide">
                  Teacher Desk
                </div>

                <div class="grid gap-x-4 gap-y-6" :style="{ gridTemplateColumns: `repeat(${hallMeta.cols || 8}, minmax(0, 1fr))` }">
                  <div v-for="desk in seatingDesks" :key="desk.seatNum" class="bg-white border border-[#E2E8F0] rounded-[16px] p-3 text-center shadow-[0_2px_8px_rgba(0,0,0,0.04)] flex flex-col justify-between items-center h-[90px] min-w-0 hover:border-[#66C3D0] transition-colors">
                    <div class="text-[#0F172A] font-black text-[14px] leading-tight">{{ desk.seatNum }}</div>
                    <div class="text-[11px] sm:text-[12px] text-[#475569] font-extrabold tracking-tighter w-full py-1.5 bg-[#F8FAFC] border border-[#E2E8F0] rounded-xl text-center px-0.5 truncate">
                      {{ desk.studentId }}
                    </div>
                  </div>
                </div>
              </div>

              <div class="lg:col-span-3 bg-[#E1F6F9]/30 border border-[#CCEBF0] rounded-[20px] p-6 space-y-4">
                <h4 class="font-extrabold text-[#0F172A] text-[15px] border-b border-[#CCEBF0] pb-2.5 tracking-wide">Seating Plan Info</h4>
                <div class="space-y-4 text-[13px] font-bold text-[#475569]">
                  <p class="flex justify-between items-center"><span>Hall:</span> <span class="text-[#0F172A] font-black">{{ seatingApi.hall.value ? seatingApi.hall.value.name : '—' }}</span></p>
                  <p class="flex justify-between items-center"><span>Subject:</span> <span class="text-[#0F172A] font-black">{{ seatingApi.subject.value || '—' }}</span></p>
                  <p class="flex justify-between items-center"><span>Rows:</span> <span class="text-[#0F172A] font-black">{{ hallMeta.rows }}</span></p>
                  <p class="flex justify-between items-center"><span>Columns:</span> <span class="text-[#0F172A] font-black">{{ hallMeta.cols }}</span></p>
                  <p class="flex justify-between items-center pt-3 border-t border-[#CCEBF0]"><span>Total Seats:</span> <span class="text-[#0F172A] font-black">{{ hallMeta.total }}</span></p>
                  <p class="text-[11px] text-[#94A3B8] font-medium pt-2">Plans stay visible for {{ seatingApi.activeDaysWindow ? seatingApi.activeDaysWindow.value : '7' }} days after generation.</p>
                </div>
              </div>
            </div>

            <!-- 🖨️ 2. WHAT THE PRINTER SEES -->
            <div class="hidden print:block w-full bg-white text-black font-sans absolute top-0 left-0 m-0 p-0">
              <div class="text-center border-b-2 border-black pb-3 mb-6">
                <h1 class="text-2xl font-bold text-black mb-2">
                  Seating Plan - {{ seatingApi.hall.value ? seatingApi.hall.value.name : '' }} ({{ seatingApi.subject.value || 'N/A' }})
                </h1>
                <p class="text-sm font-medium text-gray-700">
                  Total Seats: {{ hallMeta.total }} | Rows: {{ hallMeta.rows }} | Columns: {{ hallMeta.cols }} | Generated: {{ seatingApi.generatedAt.value ? new Date(seatingApi.generatedAt.value).toLocaleString('en-CA', { year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', hour12: false }).replace(',', '') : new Date().toLocaleString('en-CA', { year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', hour12: false }).replace(',', '') }}
                </p>
              </div>

              <div class="grid gap-y-6 gap-x-2 w-full mx-auto" :style="{ gridTemplateColumns: `repeat(${hallMeta.cols || 8}, minmax(0, 1fr))` }">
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

        <div v-if="currentTab === 'settings'" class="max-w-4xl mx-auto animate-fade text-left print:hidden space-y-6">
          <div class="flex justify-between items-center pb-2">
            <h1 class="text-[22px] font-extrabold text-[#0F172A] tracking-tight">Settings</h1>
            <button @click="handleLogout" class="bg-[#66C3D0] hover:bg-[#52B2BF] text-white font-bold text-[12px] px-5 py-2 rounded-lg shadow-sm transition-all">Log out</button>
          </div>

          <div class="bg-white border border-[#E2E8F0] rounded-xl shadow-sm overflow-hidden">
            <div class="bg-[#EBF9FC] border-b border-[#CCEBF0] px-5 py-3 flex items-center gap-2">
              <span>👤</span>
              <h3 class="font-bold text-[#0F172A] text-[12px] uppercase tracking-wider">Profile Settings</h3>
            </div>

            <div class="p-6 grid grid-cols-1 md:grid-cols-12 gap-8 items-start">
              <div class="md:col-span-7 space-y-4 text-[13px] font-bold text-[#475569]">
                <p v-if="profileAlertMessage" :class="profileAlertType === 'success' ? 'text-emerald-500' : 'text-red-500'" class="text-[12px] font-semibold">{{ profileAlertMessage }}</p>
                <div class="flex items-center gap-4"><label class="w-24 shrink-0 font-semibold text-[#64748B]">First Name</label><input v-model="profile.first_name" type="text" class="w-full bg-white border border-[#CBD5E1] rounded-lg px-3 py-1.5 outline-none text-[#1E293B]" /></div>
                <div class="flex items-center gap-4"><label class="w-24 shrink-0 font-semibold text-[#64748B]">Last Name</label><input v-model="profile.last_name" type="text" class="w-full bg-white border border-[#CBD5E1] rounded-lg px-3 py-1.5 outline-none text-[#1E293B]" /></div>
                <div class="flex items-center gap-4"><label class="w-24 shrink-0 font-semibold text-[#64748B]">Username</label><input :value="profile.username" disabled type="text" class="w-full bg-[#F1F5F9] border border-[#CBD5E1] rounded-lg px-3 py-1.5 outline-none text-[#94A3B8] cursor-not-allowed" /></div>
                <div class="flex items-center gap-4"><label class="w-24 shrink-0 font-semibold text-[#64748B]">Email</label><input v-model="profile.email" type="email" class="w-full bg-white border border-[#CBD5E1] rounded-lg px-3 py-1.5 outline-none text-[#1E293B]" /></div>
              </div>
              <div class="md:col-span-5 flex flex-col items-center justify-center text-center border-l border-dashed border-[#E2E8F0] pl-4">
                <span class="text-[12px] font-bold text-[#64748B] mb-3">Profile Picture</span>
                <div class="w-20 h-20 bg-[#0F172A] rounded-full flex items-center justify-center text-white mb-4"><svg class="w-10 h-10" fill="currentColor" viewBox="0 0 24 24"><path d="M12 12c2.21 0 4-1.79 4-4s-1.79-4-4-4-4 1.79-4 4 1.79 4 4 4zm0 2c-2.67 0-8 1.34-8 4v2h16v-2c0-2.66-5.33-4-8-4z" /></svg></div>
                <button @click="handleUpdateProfile" type="button" class="bg-[#66C3D0] text-white text-[11px] font-extrabold tracking-wide px-4 py-1.5 rounded-lg shadow-sm hover:bg-[#52B2BF]">Save Profile</button>
              </div>
            </div>
          </div>

          <div class="bg-white border border-[#E2E8F0] rounded-xl shadow-sm overflow-hidden">
            <div class="bg-[#EBF9FC] border-b border-[#CCEBF0] px-5 py-3 flex items-center gap-2">
              <span>🔒</span>
              <h3 class="font-bold text-[#0F172A] text-[12px] uppercase tracking-wider">Manage Password</h3>
            </div>

            <div class="p-6 space-y-4 max-w-2xl text-[13px] font-bold text-[#475569]">
              <p v-if="passwordAlertMessage" :class="passwordAlertType === 'success' ? 'text-emerald-500' : 'text-red-500'" class="text-[12px] font-semibold">{{ passwordAlertMessage }}</p>
              <div class="flex items-center gap-4"><label class="w-36 shrink-0 font-semibold text-[#64748B]">Current Password</label><input v-model="passwordForm.current" type="password" class="w-full md:w-80 bg-white border border-[#CBD5E1] rounded-lg px-3 py-1.5 outline-none" /></div>
              <div class="flex items-center gap-4"><label class="w-36 shrink-0 font-semibold text-[#64748B]">New Password</label><input v-model="passwordForm.new" type="password" class="w-full md:w-80 bg-white border border-[#CBD5E1] rounded-lg px-3 py-1.5 outline-none" /></div>
              <div class="flex items-center gap-4"><label class="w-36 shrink-0 font-semibold text-[#64748B]">Confirm Password</label><input v-model="passwordForm.confirm" type="password" class="w-full md:w-80 bg-white border border-[#CBD5E1] rounded-lg px-3 py-1.5 outline-none" /></div>
              <div class="pt-2 pl-40">
                <button @click="handleUpdatePassword" type="button" class="bg-[#66C3D0] text-white text-[12px] font-bold px-5 py-1.5 rounded-lg shadow-sm hover:bg-[#52B2BF]">Update Password</button>
              </div>
            </div>
          </div>
        </div>

      </main>
    </div>

    <!-- Print Preview Modal (Will vanish on physical print) -->
    <div v-if="isPrintPreviewOpen" class="fixed inset-0 z-50 bg-slate-900/40 backdrop-blur-sm flex items-center justify-center p-4 print:hidden">
      <div class="bg-white rounded-xl w-full max-w-3xl shadow-2xl overflow-hidden border border-[#E2E8F0]">
        <div class="flex justify-between items-center px-6 py-4 border-b border-[#E2E8F0]">
          <h3 class="font-extrabold text-[#0F172A] text-[16px]">Print Preview</h3>
          <button @click="isPrintPreviewOpen = false" class="text-slate-400 hover:text-slate-600 text-xl font-bold">×</button>
        </div>

        <div class="p-6">
          <div class="grid grid-cols-2 sm:grid-cols-4 gap-3 mb-6 text-[12px] font-bold text-[#1E293B]">
            <div class="border border-[#CBD5E1] rounded-lg p-2 bg-white">Exam: <span class="font-extrabold pl-1">{{ seatingApi.subject.value || '—' }}</span></div>
            <div class="border border-[#CBD5E1] rounded-lg p-2 bg-white">Hall: <span class="font-extrabold pl-1">{{ seatingApi.hall.value ? seatingApi.hall.value.name : '—' }}</span></div>
            <div class="border border-[#CBD5E1] rounded-lg p-2 bg-white">Total Seats: <span class="font-extrabold pl-1">{{ hallMeta.total }}</span></div>
            <div class="border border-[#CBD5E1] rounded-lg p-2 bg-white">Date: <span class="font-extrabold pl-1">{{ seatingApi.generatedAt.value ? new Date(seatingApi.generatedAt.value).toLocaleDateString() : new Date().toLocaleDateString() }}</span></div>
          </div>

          <div class="border border-[#CBD5E1] rounded-lg p-6 bg-white max-h-[360px] overflow-y-scroll custom-scrollbar">
            <div class="w-44 bg-[#EBF9FC] border border-[#CCEBF0] text-[#0F172A] font-extrabold text-center text-[12px] py-1.5 rounded-lg mx-auto mb-6">Teacher Desk</div>
            <div class="grid gap-2.5" :style="{ gridTemplateColumns: `repeat(${hallMeta.cols || 8}, minmax(0, 1fr))` }">
              <div v-for="desk in seatingDesks" :key="desk.seatNum" class="bg-white border border-[#E2E8F0] rounded-xl p-2 text-center shadow-sm">
                <div class="text-[#64748B] font-bold text-[10px] mb-0.5">{{ desk.seatNum }}</div>
                <div class="text-[11px] text-[#0F172A] font-extrabold bg-[#F8FAFC] p-1 border border-[#E2E8F0] rounded-lg text-center tracking-tighter truncate">
                  {{ desk.studentId }}
                </div>
              </div>
            </div>
          </div>

          <div class="flex justify-end gap-2 mt-6 pt-4 border-t border-[#E2E8F0]">
            <button @click="isPrintPreviewOpen = false" type="button" class="px-5 py-2 border border-[#CBD5E1] rounded-lg font-bold text-[12px] text-[#334155] hover:bg-[#F8FAFC]">Cancel</button>
            <button @click="launchBrowserPrint" type="button" class="px-5 py-2 bg-[#66C3D0] hover:bg-[#52B2BF] text-white font-bold text-[12px] rounded-lg shadow-sm flex items-center gap-1.5">🖨️ Print</button>
          </div>
        </div>
      </div>
    </div>

    <!-- Export Modal -->
    <div v-if="isExportModalOpen" class="fixed inset-0 z-50 bg-slate-900/40 backdrop-blur-sm flex items-center justify-center p-4 print:hidden">
      <div class="bg-white rounded-xl w-full max-w-lg shadow-2xl p-6 border border-[#E2E8F0] text-left">
        <div class="flex justify-between items-center border-b border-[#E2E8F0] pb-3 mb-5">
          <h3 class="font-extrabold text-[#0F172A] text-[15px] flex items-center gap-2">💾 Export Seating Plan</h3>
          <button @click="isExportModalOpen = false" class="text-slate-400 hover:text-slate-600 font-bold text-lg">×</button>
        </div>
        <div class="space-y-4 text-[13px] font-bold text-[#334155]">
          <div class="flex items-center">
            <span class="w-28 text-[#64748B]">Select Format:</span>
            <div class="flex gap-2">
              <button @click="selectedExportFormat = 'PDF'" type="button" :class="['px-4 py-1.5 rounded-lg border font-bold text-[12px] transition-all', selectedExportFormat === 'PDF' ? 'bg-[#BCEBF5] border-[#66C3D0] text-[#0F172A]' : 'bg-white border-[#CBD5E1] text-[#475569]']">📁 PDF</button>
              <button @click="selectedExportFormat = 'CSV'" type="button" :class="['px-4 py-1.5 rounded-lg border font-bold text-[12px] transition-all', selectedExportFormat === 'CSV' ? 'bg-[#BCEBF5] border-[#66C3D0] text-[#0F172A]' : 'bg-white border-[#CBD5E1] text-[#475569]']">📊 CSV</button>
            </div>
          </div>
          <div class="flex items-center"><span class="w-28 text-[#64748B]">File Name:</span><input type="text" readonly :value="`Seating_Plan_${seatingApi.hall.value ? seatingApi.hall.value.name : ''}_${seatingApi.subject.value || ''}`" class="flex-1 bg-[#F8FAFC] border border-[#E2E8F0] rounded-lg px-3 py-1.5 font-medium text-[#334155]" /></div>
        </div>
        <div class="flex justify-end gap-2 mt-6 pt-4 border-t border-[#E2E8F0]">
          <button @click="isExportModalOpen = false" type="button" class="px-4 py-2 border border-[#CBD5E1] rounded-lg font-bold text-[12px] text-[#334155]">Cancel</button>
          <button @click="processExportAction" type="button" class="px-5 py-2 bg-[#66C3D0] text-white font-bold text-[12px] rounded-lg shadow-sm hover:bg-[#52B2BF]">📥 {{ selectedExportFormat === 'CSV' ? 'Export CSV' : 'Print PDF' }}</button>
        </div>
      </div>
    </div>

  </div>
</template>

<style scoped>
.animate-fade { animation: fadeIn 0.25s ease-out forwards; }
@keyframes fadeIn { from { opacity: 0; transform: translateY(4px); } to { opacity: 1; transform: translateY(0); } }

.custom-scrollbar::-webkit-scrollbar { width: 8px; }
.custom-scrollbar::-webkit-scrollbar-track { background: #f1f5f9; border-radius: 8px; }
.custom-scrollbar::-webkit-scrollbar-thumb { background: #cbd5e1; border-radius: 8px; }
.custom-scrollbar::-webkit-scrollbar-thumb:hover { background: #94a3b8; }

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
  .print\:p-0 { padding: 0 !important; }
  .print\:border-none { border-style: none !important; }
  .print\:w-full { width: 100% !important; }
  .print\:block { display: block !important; }
}
</style>
