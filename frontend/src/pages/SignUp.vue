<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '../stores/auth'

const router = useRouter()
const authStore = useAuthStore()

// --- Form Input Reactive States ---
const username = ref('')
const email = ref('')
const password = ref('')
const confirmPassword = ref('')

const errorMessage = ref('')
const successMessage = ref('')
const isSubmitting = ref(false)

// --- Form Submission Logic ---
const handleSignUpSubmit = async () => {
  errorMessage.value = ''
  successMessage.value = ''

  if (password.value !== confirmPassword.value) {
    errorMessage.value = 'Passwords do not match!'
    return
  }
  if (password.value.length < 8) {
    errorMessage.value = 'Password must be at least 8 characters.'
    return
  }

  isSubmitting.value = true
  const result = await authStore.register({
    username: username.value,
    email: email.value,
    password: password.value,
  })
  isSubmitting.value = false

  if (result.success) {
    // New accounts always start as 'Teacher' - a Super Admin can change
    // this later under Manage Account. There's no role picker here
    // because self-registration can't grant Officer/Super Admin access.
    successMessage.value = 'Account created! Redirecting to login...'
    setTimeout(() => router.push('/login'), 1200)
  } else {
    errorMessage.value = result.message
  }
}

// --- Navigation Link Methods ---
const goToLogin = () => {
  router.push('/login') // Links directly back to login layout page
}
</script>

<template>
  <div
    class="min-h-screen bg-gradient-to-br from-slate-100 to-slate-300 flex items-center justify-center overflow-hidden"
  >
    <div
      class="absolute w-[500px] h-[500px] bg-orange-300 opacity-20 rounded-full blur-3xl top-[-100px] left-[-100px]"
    ></div>
    <div
      class="absolute w-[400px] h-[400px] bg-cyan-300 opacity-20 rounded-full blur-3xl bottom-[-100px] right-[-100px]"
    ></div>

    <div
      class="relative bg-white/80 backdrop-blur-xl shadow-2xl rounded-3xl px-16 py-12 w-[520px] border border-white/40 animate-fade-in"
    >
      <h2 class="text-4xl font-black text-slate-800 text-center tracking-tight mb-10">
        Sign up
      </h2>

      <form @submit.prevent="handleSignUpSubmit" class="space-y-5 max-w-sm mx-auto text-left">

        <p v-if="errorMessage" class="text-red-500 text-sm font-medium text-center">
          {{ errorMessage }}
        </p>
        <p v-if="successMessage" class="text-emerald-500 text-sm font-medium text-center">
          {{ successMessage }}
        </p>

        <div>
          <label class="block text-slate-600 font-semibold text-sm mb-1 pl-1">Username</label>
          <div class="relative flex items-center">
            <input
              v-model="username"
              type="text"
              required
              class="w-full bg-transparent border-b border-slate-300 focus:border-cyan-400 py-2 pr-10 text-slate-800 placeholder-slate-300 outline-none transition-colors duration-200"
            />
            <svg class="w-5 h-5 text-slate-400 absolute right-2" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke-width="1.5" stroke="currentColor">
              <path stroke-linecap="round" stroke-linejoin="round" d="M15.75 6a3.75 3.75 0 1 1-7.5 0 3.75 3.75 0 0 1 7.5 0ZM4.501 20.118a7.5 7.5 0 0 1 14.998 0A17.933 17.933 0 0 1 12 21.75c-2.676 0-5.216-.584-7.499-1.632Z" />
            </svg>
          </div>
        </div>

        <div>
          <label class="block text-slate-600 font-semibold text-sm mb-1 pl-1">Email</label>
          <div class="relative flex items-center">
            <input
              v-model="email"
              type="email"
              required
              class="w-full bg-transparent border-b border-slate-300 focus:border-cyan-400 py-2 pr-10 text-slate-800 placeholder-slate-300 outline-none transition-colors duration-200"
            />
            <svg class="w-5 h-5 text-slate-400 absolute right-2" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke-width="1.5" stroke="currentColor">
              <path stroke-linecap="round" stroke-linejoin="round" d="M21.75 6.75v10.5a2.25 2.25 0 0 1-2.25 2.25H4.5A2.25 2.25 0 0 1 2.25 17.25V6.75m19.5 0A2.25 2.25 0 0 0 19.5 4.5H4.5a2.25 2.25 0 0 0-2.25 2.25m19.5 0v.243a2.25 2.25 0 0 1-1.07 1.916l-7.5 4.615a2.25 2.25 0 0 1-2.36 0L3.32 8.91a2.25 2.25 0 0 1-1.07-1.916V6.75" />
            </svg>
          </div>
        </div>

        <div>
          <label class="block text-slate-600 font-semibold text-sm mb-1 pl-1">Password</label>
          <div class="relative flex items-center">
            <input
              v-model="password"
              type="password"
              required
              class="w-full bg-transparent border-b border-slate-300 focus:border-cyan-400 py-2 pr-10 text-slate-800 placeholder-slate-300 outline-none transition-colors duration-200"
            />
            <svg class="w-5 h-5 text-slate-400 absolute right-2" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke-width="1.5" stroke="currentColor">
              <path stroke-linecap="round" stroke-linejoin="round" d="M16.5 10.5V6.75a4.5 4.5 0 1 0-9 0v3.75m-.75 11.25h10.5a2.25 2.25 0 0 0 2.25-2.25v-6.75a2.25 2.25 0 0 0-2.25-2.25H6.75a2.25 2.25 0 0 0-2.25 2.25v6.75a2.25 2.25 0 0 0 2.25 2.25Z" />
            </svg>
          </div>
        </div>

        <div>
          <label class="block text-slate-600 font-semibold text-sm mb-1 pl-1">Confirm your password</label>
          <div class="relative flex items-center">
            <input
              v-model="confirmPassword"
              type="password"
              required
              class="w-full bg-transparent border-b border-slate-300 focus:border-cyan-400 py-2 pr-10 text-slate-800 placeholder-slate-300 outline-none transition-colors duration-200"
            />
            <svg class="w-5 h-5 text-slate-400 absolute right-2" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke-width="1.5" stroke="currentColor">
              <path stroke-linecap="round" stroke-linejoin="round" d="M9 12.75 11.25 15 15 9.75M21 12a9 9 0 1 1-18 0 9 9 0 0 1 18 0Z" />
            </svg>
          </div>
        </div>

        <div class="pt-4 text-center">
          <button
            type="submit"
            :disabled="isSubmitting"
            class="w-full bg-gradient-to-r from-orange-400 to-cyan-400 hover:scale-105 active:scale-95 transition-all duration-300 text-white font-semibold py-3.5 rounded-full shadow-lg disabled:opacity-60 disabled:cursor-not-allowed disabled:hover:scale-100"
          >
            {{ isSubmitting ? 'Creating account...' : 'Sign up' }}
          </button>
        </div>

        <div class="flex justify-center items-center text-xs font-semibold pt-3 text-slate-600">
          <button @click="goToLogin" type="button" class="underline hover:text-orange-400 transition-colors">
            Already Have an account?
          </button>
        </div>

      </form>
    </div>
  </div>
</template>

<style scoped>
.animate-fade-in {
  animation: fadeIn 0.4s ease-out forwards;
}
@keyframes fadeIn {
  from { opacity: 0; transform: translateY(10px); }
  to { opacity: 1; transform: translateY(0); }
}
</style>