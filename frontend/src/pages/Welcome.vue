<script setup>
import logo from '../assets/logo.jpg'
import { useRouter } from 'vue-router'

const router = useRouter()

const goToAuthOptions = () => {
  router.push('/auth-options')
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

    <div
      class="relative bg-white/80 backdrop-blur-xl shadow-2xl rounded-3xl px-16 py-14 w-[520px] text-center border border-white/40"
    >
      <img :src="logo" alt="Logo" class="w-72 mx-auto mb-10 drop-shadow-lg" />

      <div>
        <h1 class="text-5xl font-extrabold text-slate-800 tracking-tight mb-3">Welcome!</h1>
        <div
          class="w-40 h-1 bg-gradient-to-r from-orange-400 to-cyan-400 mx-auto rounded-full mb-6"
        ></div>
        <p class="text-slate-500 text-base leading-relaxed px-4 mb-10">
          Exam Hall Seating Arrangement Generator System
        </p>

        <button
          @click="goToAuthOptions"
          class="bg-gradient-to-r from-orange-400 to-cyan-400 hover:scale-105 active:scale-95 transition-all duration-300 text-white font-semibold px-12 py-3.5 rounded-full shadow-lg"
        >
          Continue
        </button>
      </div>
    </div>
  </div>
</template>
