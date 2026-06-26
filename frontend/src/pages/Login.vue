<script setup>
import { ref } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { useAuthStore, ROLE_TO_ROUTE } from '../stores/auth'

const router = useRouter()
const route = useRoute()
const authStore = useAuthStore()

const username = ref('')
const password = ref('')
const errorMessage = ref('')
const isSubmitting = ref(false)

const handleLoginSubmit = async () => {
  errorMessage.value = ''
  if (!username.value || !password.value) {
    errorMessage.value = 'Please enter your username and password.'
    return
  }

  isSubmitting.value = true

  try {
    const result = await authStore.login(username.value, password.value)

    if (result.success) {
      // 1. Check if there is a saved redirect URL in the address bar
      const redirectPath = route.query.redirect

      // 2. If there is, go there! Otherwise, go to their normal role dashboard.
      if (redirectPath) {
        router.push(redirectPath)
      } else {
        router.push(ROLE_TO_ROUTE[result.role] || '/login')
      }
    } else {
      errorMessage.value = result.message
    }
  } catch (error) {
    console.error("Login completely failed:", error)
    errorMessage.value = "Could not connect to the server. Please try again."
  } finally {
    isSubmitting.value = false
  }
}

const goToSignUp = () => {
  router.push('/signup')
}

const goToForgotPassword = () => {
  router.push('/forgot-password')
}
</script>

<template>
  <div class="relative w-full min-h-screen bg-gradient-to-br from-slate-100 to-slate-300 flex items-center justify-center overflow-hidden">
    <div class="absolute w-[500px] h-[500px] bg-orange-300 opacity-20 rounded-full blur-3xl top-[-100px] left-[-100px]"></div>
    <div class="absolute w-[400px] h-[400px] bg-cyan-300 opacity-20 rounded-full blur-3xl bottom-[-100px] right-[-100px]"></div>

    <div class="relative bg-white/80 backdrop-blur-xl shadow-2xl rounded-3xl px-16 py-14 w-[520px] border border-white/40 animate-page-enter">
      <h2 class="text-4xl font-black text-slate-800 text-center tracking-tight mb-12">
        Login
      </h2>

      <form @submit.prevent="handleLoginSubmit" class="space-y-6 max-w-sm mx-auto text-left">
        <p v-if="errorMessage" class="text-red-500 text-sm font-medium text-center -mt-2 mb-2">
          {{ errorMessage }}
        </p>

        <div>
          <label class="block text-slate-600 font-semibold text-sm mb-1.5 pl-1">Username</label>
          <div class="relative flex items-center">
            <input
              v-model="username"
              type="text"
              required
              class="w-full bg-transparent border-b border-slate-300 focus:border-cyan-400 py-2.5 pr-10 text-slate-800 placeholder-slate-300 outline-none transition-colors duration-200"
            />
          </div>
        </div>

        <div>
          <label class="block text-slate-600 font-semibold text-sm mb-1.5 pl-1">Password</label>
          <div class="relative flex items-center">
            <input
              v-model="password"
              type="password"
              required
              class="w-full bg-transparent border-b border-slate-300 focus:border-cyan-400 py-2.5 pr-10 text-slate-800 placeholder-slate-300 outline-none transition-colors duration-200"
            />
          </div>
        </div>

        <div class="pt-6 text-center">
          <button
            type="submit"
            :disabled="isSubmitting"
            class="w-full bg-gradient-to-r from-orange-400 to-cyan-400 hover:scale-105 active:scale-95 transition-all duration-300 text-white font-semibold py-3.5 rounded-full shadow-lg disabled:opacity-60 disabled:cursor-not-allowed disabled:hover:scale-100"
          >
            {{ isSubmitting ? 'Logging in...' : 'Login' }}
          </button>
        </div>

        <div class="flex justify-between items-center text-xs font-semibold pt-4 text-slate-600">
          <button @click="goToSignUp" type="button" class="underline hover:text-orange-400 transition-colors">
            Create an account
          </button>
          <button @click="goToForgotPassword" type="button" class="underline hover:text-cyan-500 transition-colors">
            Forgot Password ?
          </button>
        </div>
      </form>
    </div>
  </div>
</template>

<style scoped>
.animate-page-enter {
  animation: pageEnter 0.45s cubic-bezier(0.25, 1, 0.5, 1) forwards;
}

@keyframes pageEnter {
  from {
    opacity: 0;
    transform: translateX(16px) scale(1.02);
  }
  to {
    opacity: 1;
    transform: translateX(0) scale(1);
  }
}
</style>
