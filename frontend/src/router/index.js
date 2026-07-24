import { createRouter, createWebHistory } from 'vue-router'
import { useAuthStore, ROLE_TO_ROUTE } from '../stores/auth'

import Welcome from '../pages/Welcome.vue'
import AuthOptions from '../pages/AuthOptions.vue'
import Login from '../pages/Login.vue'
import SignUp from '../pages/SignUp.vue'
import ForgotPassword from '../pages/ForgotPassword.vue'
import ResetPassword from '../pages/ResetPassword.vue'

import TeacherDashboard from '../pages/TeacherDashboard.vue'
import ExamOfficerDashboard from '../pages/ExamOfficerDashboard.vue'
import SuperAdminDashboard from '../pages/SuperAdminDashboard.vue'

const routes = [
  { path: '/', component: Welcome },
  { path: '/auth-options', component: AuthOptions },
  { path: '/login', component: Login },
  { path: '/signup', component: SignUp },
  { path: '/forgot-password', component: ForgotPassword },
  { path: '/reset-password/:uid/:token', component: ResetPassword },
  {
    path: '/dashboard/teacher',
    component: TeacherDashboard,
    meta: { requiresRole: 'teacher' },
  },
  {
    path: '/dashboard/exam-officer',
    component: ExamOfficerDashboard,
    meta: { requiresRole: 'officer' },
  },
  {
    path: '/dashboard/super-admin',
    component: SuperAdminDashboard,
    meta: { requiresRole: 'super_admin' },
  },
  {
    path: '/:pathMatch(.*)*',
    redirect: '/',
  },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

router.beforeEach(async (to) => {
  const authStore = useAuthStore()

  // 1. ALWAYS check the session first before making ANY routing decisions
  if (!authStore.checkedSession) {
    await authStore.checkSession()
  }

  // 2. THE GUEST GUARD: Pages that logged-in users should NEVER see
  const guestOnlyPages = ['/login', '/signup', '/forgot-password', '/auth-options', '/']

  // If they are already logged in and try to go to the login screen (like hitting the back button),
  // instantly bounce them back to their secure dashboard!
  if (authStore.isAuthenticated && guestOnlyPages.includes(to.path)) {
    return ROLE_TO_ROUTE[authStore.role] || '/dashboard/teacher'
  }

  // 3. Check if the page requires a specific role
  const requiredRole = to.meta.requiresRole

  // If it doesn't require a role (and wasn't caught by the guest guard above), let them in
  if (!requiredRole) {
    return true
  }

  // 4. If they are not logged in and try to access a protected page, kick to login with memory
  if (!authStore.isAuthenticated) {
    return {
      path: '/login',
      query: { redirect: to.fullPath }
    }
  }

  // 5. If they are logged in but as the WRONG role, send them to their correct dashboard
  if (authStore.role !== requiredRole) {
    return ROLE_TO_ROUTE[authStore.role] || '/login'
  }

  // 6. Everything is fine, allow access
  return true
})

export default router
