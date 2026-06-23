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
  {
    path: '/',
    component: Welcome,
  },

  {
    path: '/auth-options',
    component: AuthOptions,
  },

  {
    path: '/login',
    component: Login,
  },

  {
    path: '/signup',
    component: SignUp,
  },

  {
    path: '/forgot-password',
    component: ForgotPassword,
  },

  {
    path: '/reset-password/:uid/:token',
    component: ResetPassword,
  },

  // requiresRole tells the navigation guard below which backend role
  // (Profile.role) is allowed to view this page. This is the real
  // access control - it replaces the old behavior where any URL typed
  // into the address bar would just work with no checks at all.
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
  const requiredRole = to.meta.requiresRole
  if (!requiredRole) {
    return true // public page (Welcome, Login, SignUp, etc.) - no check needed
  }

  const authStore = useAuthStore()

  // On a hard refresh, Pinia's in-memory state is gone, so ask the
  // backend "who am I" once before deciding whether to let this through.
  if (!authStore.checkedSession) {
    await authStore.checkSession()
  }

  if (!authStore.isAuthenticated) {
    return '/login'
  }

  if (authStore.role !== requiredRole) {
    // Logged in, but as the wrong role - send them to their OWN
    // dashboard rather than the one they tried to access.
    return ROLE_TO_ROUTE[authStore.role] || '/login'
  }

  return true
})

export default router
