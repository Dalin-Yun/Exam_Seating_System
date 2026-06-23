<script setup>
import { ref } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import api, { asForm, refreshCsrfToken, apiErrorMessage } from '../services/api'

const router = useRouter()
const route = useRoute()

// currentStep = 1 -> Enter New Password form
// currentStep = 2 -> Success screen
const currentStep = ref(1)

const newPassword = ref('')
const confirmPassword = ref('')
const errorMessage = ref('')
const isSubmitting = ref(false)

const handlePasswordChangeSubmit = async () => {
  errorMessage.value = ''

  if (newPassword.value !== confirmPassword.value) {
    errorMessage.value = 'Passwords do not match!'
    return
  }
  if (newPassword.value.length < 8) {
    errorMessage.value = 'Password must be at least 8 characters.'
    return
  }

  isSubmitting.value = true
  try {
    await refreshCsrfToken()
    await api.post('/api/reset-password/confirm/', asForm({
      uid: route.params.uid,
      token: route.params.token,
      new_password: newPassword.value,
    }))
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
          New Password
        </h2>
        <p class="text-slate-500 text-sm font-medium mb-10">
          Please create a new password
        </p>

        <form @submit.prevent="handlePasswordChangeSubmit" class="space-y-6 max-w-sm mx-auto text-left">
          <p v-if="errorMessage" class="text-red-500 text-sm font-medium text-center">
            {{ errorMessage }}
          </p>

          <div>
            <label class="block text-slate-600 font-semibold text-sm mb-1.5 pl-1">Create new password</label>
            <div class="relative flex items-center">
              <input
                v-model="newPassword"
                type="password"
                required
                class="w-full bg-transparent border-b border-slate-300 focus:border-cyan-400 py-2.5 pr-10 text-slate-800 placeholder-slate-300 outline-none transition-colors duration-200"
              />
              <svg class="w-5 h-5 text-slate-400 absolute right-2" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke-width="1.5" stroke="currentColor">
                <path stroke-linecap="round" stroke-linejoin="round" d="M16.5 10.5V6.75a4.5 4.5 0 1 0-9 0v3.75m-.75 11.25h10.5a2.25 2.25 0 0 0 2.25-2.25v-6.75a2.25 2.25 0 0 0-2.25-2.25H6.75a2.25 2.25 0 0 0-2.25 2.25v6.75a2.25 2.25 0 0 0 2.25 2.25Z" />
              </svg>
            </div>
          </div>

          <div>
            <label class="block text-slate-600 font-semibold text-sm mb-1.5 pl-1">Confirm your password</label>
            <div class="relative flex items-center">
              <input
                v-model="confirmPassword"
                type="password"
                required
                class="w-full bg-transparent border-b border-slate-300 focus:border-cyan-400 py-2.5 pr-10 text-slate-800 placeholder-slate-300 outline-none transition-colors duration-200"
              />
              <svg class="w-5 h-5 text-slate-400 absolute right-2" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke-width="1.5" stroke="currentColor">
                <path stroke-linecap="round" stroke-linejoin="round" d="M16.5 10.5V6.75a4.5 4.5 0 1 0-9 0v3.75m-.75 11.25h10.5a2.25 2.25 0 0 0 2.25-2.25v-6.75a2.25 2.25 0 0 0-2.25-2.25H6.75a2.25 2.25 0 0 0-2.25 2.25v6.75a2.25 2.25 0 0 0 2.25 2.25Z" />
              </svg>
            </div>
          </div>

          <div class="text-center pt-6">
            <button
              type="submit"
              :disabled="isSubmitting"
              class="w-full bg-gradient-to-r from-orange-400 to-cyan-400 hover:scale-105 active:scale-95 transition-all duration-300 text-white font-semibold py-3.5 rounded-full shadow-lg disabled:opacity-60"
            >
              {{ isSubmitting ? 'Changing...' : 'Change' }}
            </button>
          </div>
        </form>
      </div>

      <div v-if="currentStep === 2" class="animate-fade-in py-4">
        <h2 class="text-4xl font-black text-slate-800 tracking-tight mb-4">
          Password Changed!
        </h2>
        <p class="text-slate-500 text-sm font-medium leading-relaxed max-w-xs mx-auto mb-10">
          Your password has been successfully changed. Please return to the login page to sign in.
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
