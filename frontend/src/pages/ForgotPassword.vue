<script setup>
import axios from 'axios';
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import api, { asForm, refreshCsrfToken, apiErrorMessage } from '../services/api'

const router = useRouter()

// currentStep = 1 -> Enter Email address form
// currentStep = 2 -> "Check your email" confirmation
const currentStep = ref(1)

const email = ref('')
const errorMessage = ref('')
const isSubmitting = ref(false)

const handleEmailSubmit = async () => {
  errorMessage.value = ''
  if (!email.value) return

  isSubmitting.value = true
  try {
    await refreshCsrfToken()

    // --- THIS IS THE UPGRADED LINE ---
    await api.post('/api/reset-password/', { email: email.value })
    // ---------------------------------

    // NOTE: the backend always reports success here, even if the email
    // isn't registered - this is intentional (prevents leaking which
    // emails have accounts), so we can't tell the user whether it
    // actually matched anything.
    currentStep.value = 2
  } catch (err) {
    errorMessage.value = apiErrorMessage(err)
  } finally {
    isSubmitting.value = false
  }
}

const goToLogin = () => {
  router.push('/login')
}
</script>

<template>
  <div
    class="min-h-screen bg-gradient-to-br from-slate-100 to-slate-300 flex items-center justify-center overflow-hidden"
  >
    <div class="absolute w-[500px] h-[500px] bg-orange-300 opacity-20 rounded-full blur-3xl top-[-100px] left-[-100px]"></div>
    <div class="absolute w-[400px] h-[400px] bg-cyan-300 opacity-20 rounded-full blur-3xl bottom-[-100px] right-[-100px]"></div>

    <div
      class="relative bg-white/80 backdrop-blur-xl shadow-2xl rounded-3xl px-16 py-14 w-[520px] text-center border border-white/40"
    >

      <div v-if="currentStep === 1" class="animate-fade-in">
        <h2 class="text-4xl font-black text-slate-800 tracking-tight mb-2">
          Forgot Password
        </h2>
        <p class="text-slate-500 text-sm font-medium mb-10">
          Enter your Email address
        </p>

        <form @submit.prevent="handleEmailSubmit" class="space-y-8 max-w-sm mx-auto text-left">
          <p v-if="errorMessage" class="text-red-500 text-sm font-medium text-center">
            {{ errorMessage }}
          </p>

          <div>
            <label class="block text-slate-600 font-semibold text-sm mb-1.5 pl-1">Enter email address</label>
            <div class="relative flex items-center">
              <input
                v-model="email"
                type="email"
                required
                class="w-full bg-transparent border-b border-slate-300 focus:border-cyan-400 py-2.5 pr-10 text-slate-800 placeholder-slate-300 outline-none transition-colors duration-200"
              />
              <svg class="w-5 h-5 text-slate-400 absolute right-2" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke-width="1.5" stroke="currentColor">
                <path stroke-linecap="round" stroke-linejoin="round" d="M21.75 6.75v10.5a2.25 2.25 0 0 1-2.25 2.25H4.5A2.25 2.25 0 0 1 2.25 17.25V6.75m19.5 0A2.25 2.25 0 0 0 19.5 4.5H4.5a2.25 2.25 0 0 0-2.25 2.25m19.5 0v.243a2.25 2.25 0 0 1-1.07 1.916l-7.5 4.615a2.25 2.25 0 0 1-2.36 0L3.32 8.91a2.25 2.25 0 0 1-1.07-1.916V6.75" />
              </svg>
            </div>
          </div>

          <div class="text-center pt-4">
            <button
              type="submit"
              :disabled="isSubmitting"
              class="w-full bg-gradient-to-r from-orange-400 to-cyan-400 hover:scale-105 active:scale-95 transition-all duration-300 text-white font-semibold py-3.5 rounded-full shadow-lg disabled:opacity-60"
            >
              {{ isSubmitting ? 'Sending...' : 'Send reset link' }}
            </button>
          </div>
        </form>
      </div>

      <div v-if="currentStep === 2" class="animate-fade-in py-4">
        <h2 class="text-4xl font-black text-slate-800 tracking-tight mb-4">
          Check your email
        </h2>
        <p class="text-slate-500 text-sm font-medium leading-relaxed max-w-xs mx-auto mb-10">
          If that email is registered, we've sent a password reset link to
          <strong>{{ email }}</strong>. Click the link in the email to set a new password.
        </p>

        <div class="max-w-sm mx-auto">
          <button
            @click="goToLogin"
            type="button"
            class="w-full bg-gradient-to-r from-orange-400 to-cyan-400 hover:scale-105 active:scale-95 transition-all duration-300 text-white font-semibold py-3.5 rounded-full shadow-lg"
          >
            Return to log in
          </button>
        </div>
      </div>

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
