<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'

const router = useRouter()

// --- STATE VARIABLES ---
const email = ref('')
const code = ref('')
const newPassword = ref('')
const confirmPassword = ref('')

// --- UI TOGGLES ---
const isCodeSent = ref(false)
const isLoading = ref(false)
const errorMessage = ref('')
const successMessage = ref('')

// --- API BASE URL ---
// Make sure this matches your Railway production URL!
const API_URL = 'https://examseatingsystem-production.up.railway.app'

const goToLogin = () => {
  router.push('/login')
}

// --- FUNCTION 1: Send the Email ---
const sendCode = async () => {
  errorMessage.value = ''
  if (!email.value) {
    errorMessage.value = 'Please enter your email address.'
    return
  }

  isLoading.value = true

  try {
    const response = await fetch(`${API_URL}/api/reset-password/`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ email: email.value })
    })

    const data = await response.json()

    if (response.ok) {
      isCodeSent.value = true
    } else {
      errorMessage.value = data.message || "Failed to send code. Is the email registered?"
    }
  } catch {
    errorMessage.value = "Could not connect to the server. Please try again."
  } finally {
    isLoading.value = false
  }
}

// --- FUNCTION 2: Verify Code and Save Password ---
const submitNewPassword = async () => {
  errorMessage.value = ''

  if (!code.value || !newPassword.value || !confirmPassword.value) {
    errorMessage.value = "Please fill out all fields."
    return
  }
  if (newPassword.value !== confirmPassword.value) {
    errorMessage.value = "Passwords do not match!"
    return
  }

  isLoading.value = true

  try {
    const response = await fetch(`${API_URL}/api/reset-password/confirm-code/`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        email: email.value,
        code: code.value,
        new_password: newPassword.value
      })
    })

    const data = await response.json()

    if (response.ok) {
      errorMessage.value = ''
      successMessage.value = "Password successfully changed! Redirecting..."

      setTimeout(() => {
        router.push('/login')
      }, 2000)
    } else {
      errorMessage.value = data.message || "Invalid or expired code."
    }
  } catch {
    errorMessage.value = "Could not connect to the server. Please try again."
  } finally {
    isLoading.value = false
  }
}
</script>

<template>
  <div class="relative w-full min-h-screen bg-gradient-to-br from-slate-100 to-slate-300 flex items-center justify-center overflow-hidden">
    <div class="absolute w-[500px] h-[500px] bg-orange-300 opacity-20 rounded-full blur-3xl top-[-100px] left-[-100px]"></div>
    <div class="absolute w-[400px] h-[400px] bg-cyan-300 opacity-20 rounded-full blur-3xl bottom-[-100px] right-[-100px]"></div>

    <div class="relative bg-white/80 backdrop-blur-xl shadow-2xl rounded-3xl px-16 py-14 w-[520px] border border-white/40 animate-page-enter">

      <transition name="fade" mode="out-in">

        <div v-if="!isCodeSent" key="step1">
          <h2 class="text-4xl font-black text-slate-800 text-center tracking-tight mb-4">
            Reset Password
          </h2>
          <p class="text-center text-slate-500 font-medium mb-8 text-sm">
            Enter your email to receive a 6-digit code.
          </p>

          <form @submit.prevent="sendCode" class="space-y-6 max-w-sm mx-auto text-left">
            <p v-if="errorMessage" class="text-red-500 text-sm font-medium text-center -mt-2 mb-2 transition-all">
              {{ errorMessage }}
            </p>

            <div>
              <label class="block text-slate-600 font-semibold text-sm mb-1.5 pl-1">Email Address</label>
              <div class="relative flex items-center">
                <input
                  v-model="email"
                  type="email"
                  required
                  placeholder="student@example.com"
                  :disabled="isLoading"
                  class="w-full bg-transparent border-b border-slate-300 focus:border-cyan-400 py-2.5 text-slate-800 placeholder-slate-300 outline-none transition-colors duration-200"
                />
              </div>
            </div>

            <div class="pt-6 text-center">
              <button
                type="submit"
                :disabled="isLoading"
                class="w-full bg-gradient-to-r from-orange-400 to-cyan-400 hover:scale-105 active:scale-95 transition-all duration-300 text-white font-semibold py-3.5 rounded-full shadow-lg disabled:opacity-60 disabled:cursor-not-allowed disabled:hover:scale-100"
              >
                {{ isLoading ? 'Sending...' : 'Send Reset Code' }}
              </button>
            </div>

            <div class="flex justify-center items-center text-xs font-semibold pt-4 text-slate-600">
              <button @click="goToLogin" type="button" class="underline hover:text-orange-400 transition-colors">
                Back to Login
              </button>
            </div>
          </form>
        </div>

        <div v-else key="step2">
          <h2 class="text-3xl font-black text-slate-800 text-center tracking-tight mb-2">
            Create Password
          </h2>
          <p class="text-center text-slate-500 font-medium mb-8 text-sm">
            Code sent to <span class="font-bold text-slate-700">{{ email }}</span>
          </p>

          <form @submit.prevent="submitNewPassword" class="space-y-5 max-w-sm mx-auto text-left">
            <p v-if="errorMessage" class="text-red-500 text-sm font-medium text-center -mt-2 mb-2 transition-all">
              {{ errorMessage }}
            </p>
            <p v-if="successMessage" class="text-green-500 text-sm font-medium text-center -mt-2 mb-2 transition-all">
              {{ successMessage }}
            </p>

            <div>
              <label class="block text-slate-600 font-semibold text-sm mb-1 pl-1">6-Digit Code</label>
              <input
                v-model="code"
                type="text"
                required
                maxlength="6"
                placeholder="123456"
                :disabled="isLoading"
                class="w-full bg-transparent border-b border-slate-300 focus:border-cyan-400 py-2 text-slate-800 placeholder-slate-300 outline-none transition-colors duration-200 tracking-widest font-mono"
              />
            </div>

            <div>
              <label class="block text-slate-600 font-semibold text-sm mb-1 pl-1">New Password</label>
              <input
                v-model="newPassword"
                type="password"
                required
                placeholder="••••••••"
                :disabled="isLoading"
                class="w-full bg-transparent border-b border-slate-300 focus:border-cyan-400 py-2 text-slate-800 placeholder-slate-300 outline-none transition-colors duration-200"
              />
            </div>

            <div>
              <label class="block text-slate-600 font-semibold text-sm mb-1 pl-1">Confirm Password</label>
              <input
                v-model="confirmPassword"
                type="password"
                required
                placeholder="••••••••"
                :disabled="isLoading"
                class="w-full bg-transparent border-b border-slate-300 focus:border-cyan-400 py-2 text-slate-800 placeholder-slate-300 outline-none transition-colors duration-200"
              />
            </div>

            <div class="pt-4 text-center">
              <button
                type="submit"
                :disabled="isLoading"
                class="w-full bg-gradient-to-r from-orange-400 to-cyan-400 hover:scale-105 active:scale-95 transition-all duration-300 text-white font-semibold py-3.5 rounded-full shadow-lg disabled:opacity-60 disabled:cursor-not-allowed disabled:hover:scale-100"
              >
                {{ isLoading ? 'Saving...' : 'Save Password' }}
              </button>
            </div>
          </form>
        </div>

      </transition>
    </div>
  </div>
</template>

<style scoped>
/* Page Entrance Animation (From your Login file) */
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

/* Vue Transition Classes for the Form Swap */
.fade-enter-active,
.fade-leave-active {
  transition: opacity 0.3s ease, transform 0.3s ease;
}

.fade-enter-from {
  opacity: 0;
  transform: translateY(10px); /* Slides up slightly as it fades in */
}

.fade-leave-to {
  opacity: 0;
  transform: translateY(-10px); /* Slides up slightly as it fades out */
}
</style>
