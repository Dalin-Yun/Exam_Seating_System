<script setup>
import { useRouter } from 'vue-router'
import logo from '../assets/logo.jpg'

const router = useRouter()

const goToLogin = () => {
  router.push('/login')
}

const goToSignUp = () => {
  router.push('/signup')
}
</script>

<template>
  <div
    class="relative w-full min-h-screen bg-gradient-to-br from-slate-100 to-slate-300 flex items-center justify-center overflow-hidden"
  >
    <div
      class="absolute w-[500px] h-[500px] bg-orange-300 opacity-20 rounded-full blur-3xl top-[-100px] left-[-100px]"
    ></div>

    <div
      class="absolute w-[400px] h-[400px] bg-cyan-300 opacity-20 rounded-full blur-3xl bottom-[-100px] right-[-100px]"
    ></div>

    <!-- Main Card (Updated class name to match custom animation properties) -->
    <div
      class="relative bg-white/80 backdrop-blur-xl shadow-2xl rounded-3xl px-16 py-14 w-[520px] text-center border border-white/40 animate-page-enter"
    >
      <img :src="logo" alt="Logo" class="w-72 mx-auto mb-8 drop-shadow-lg" />

      <p class="text-slate-700 font-medium text-lg leading-relaxed mb-12 max-w-sm mx-auto">
        Welcome to Exam Hall Seating Arrangement Generator!
      </p>

      <div class="flex flex-col gap-5 max-w-xs mx-auto">
        <button
          @click="goToLogin"
          class="w-full bg-gradient-to-r from-orange-400 to-cyan-400 hover:scale-105 active:scale-95 transition-all duration-300 text-white font-semibold py-4 rounded-full shadow-lg"
        >
          Login
        </button>

        <button
          @click="goToSignUp"
          class="w-full bg-gradient-to-r from-orange-400 to-cyan-400 hover:scale-105 active:scale-95 transition-all duration-300 text-white font-semibold py-4 rounded-full shadow-lg"
        >
          Sign Up
        </button>
      </div>
    </div>
  </div>
</template>

<style scoped>
/* Highly-polished page entry transition matching the welcome view timeline */
.animate-page-enter {
  animation: pageEnter 0.45s cubic-bezier(0.25, 1, 0.5, 1) forwards;
}

@keyframes pageEnter {
  from {
    opacity: 0;
    /* Glides elegantly from the right side and scales up slightly */
    transform: translateX(16px) scale(1.02);
  }
  to {
    opacity: 1;
    transform: translateX(0) scale(1);
  }
}
</style>
