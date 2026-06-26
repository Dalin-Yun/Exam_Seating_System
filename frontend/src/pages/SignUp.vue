<script setup>
import { ref } from 'vue';
import { useRouter } from 'vue-router';
// Make sure your imports match exactly what you use in your project!
import api, { refreshCsrfToken } from '../services/api';

const router = useRouter();

const username = ref('');
const email = ref('');
const password = ref('');
const confirmPassword = ref('');
const errorMessage = ref('');
const isSubmitting = ref(false);

const handleSignup = async () => {
  // Clear previous errors
  errorMessage.value = '';

  // --- LOGIC 1: Frontend Pre-Validation ---
  if (password.value !== confirmPassword.value) {
    errorMessage.value = "Passwords do not match!";
    return; // Stop right here, don't ask the server
  }

  if (password.value.length < 8) {
    errorMessage.value = "Password must be at least 8 characters.";
    return;
  }

  // --- LOGIC 1.5: Frontend Email Check ---
  const emailRegex = /^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$/;
  if (!emailRegex.test(email.value)) {
    errorMessage.value = "Please enter a complete email address (e.g., name@gmail.com).";
    return; // Block it instantly!
  }

  // Lock the button
  isSubmitting.value = true;

  try {
    await refreshCsrfToken();

    // Send data to your Django backend
    await api.post('/register/', {
      username: username.value,
      email: email.value,
      password: password.value
    });

    // --- LOGIC 2: Success Routing ---
    router.push({ path: '/login', query: { success: 'true' } });

  } catch (error) {
    // --- LOGIC 3: Deep Error Extraction ---
    console.error("Signup Error:", error);

    if (error.response && error.response.data) {
      const data = error.response.data;

      if (data.message) {
        errorMessage.value = data.message;
      } else if (data.email) {
        errorMessage.value = data.email[0];
      } else if (data.username) {
        errorMessage.value = data.username[0];
      } else {
        errorMessage.value = "Registration failed. Please check your details.";
      }
    } else {
      errorMessage.value = "Network error. Cannot connect to server.";
    }

  } finally {
    // --- LOGIC 4: The Safety Net ---
    isSubmitting.value = false;
  }
};
</script>

<template>
  <div class="relative w-full min-h-screen bg-gradient-to-br from-slate-100 to-slate-300 flex items-center justify-center overflow-hidden">
    <!-- Background blur effects -->
    <div class="absolute w-[500px] h-[500px] bg-orange-300 opacity-20 rounded-full blur-3xl top-[-100px] left-[-100px]"></div>
    <div class="absolute w-[400px] h-[400px] bg-cyan-300 opacity-20 rounded-full blur-3xl bottom-[-100px] right-[-100px]"></div>

    <div class="relative bg-white/80 backdrop-blur-xl shadow-2xl rounded-3xl px-16 py-14 w-[520px] text-center border border-white/40">

      <h2 class="text-4xl font-black text-slate-800 tracking-tight mb-8">
        Sign up
      </h2>

      <form @submit.prevent="handleSignup" class="space-y-6 max-w-sm mx-auto text-left">

        <!-- ========================================== -->
        <!-- THE ERROR MESSAGE IS RIGHT HERE AT THE TOP -->
        <!-- ========================================== -->
        <div v-if="errorMessage" class="mb-2 p-3 bg-red-50 border border-red-200 rounded-lg animate-fade-in">
          <p class="text-red-600 text-sm font-semibold text-center">
            {{ errorMessage }}
          </p>
        </div>
        <!-- ========================================== -->

        <!-- Username Field -->
        <div>
          <label class="block text-slate-600 font-semibold text-sm mb-1.5 pl-1">Username</label>
          <div class="relative flex items-center">
            <input
              v-model="username"
              type="text"
              required
              class="w-full bg-transparent border-b border-slate-300 focus:border-cyan-400 py-2 pr-10 text-slate-800 outline-none transition-colors duration-200"
            />
          </div>
        </div>

        <!-- Email Field -->
        <div>
          <label class="block text-slate-600 font-semibold text-sm mb-1.5 pl-1">Email</label>
          <div class="relative flex items-center">
            <input
              v-model="email"
              type="email"
              required
              class="w-full bg-transparent border-b border-slate-300 focus:border-cyan-400 py-2 pr-10 text-slate-800 outline-none transition-colors duration-200"
            />
          </div>
        </div>

        <!-- Password Field -->
        <div>
          <label class="block text-slate-600 font-semibold text-sm mb-1.5 pl-1">Password</label>
          <div class="relative flex items-center">
            <input
              v-model="password"
              type="password"
              required
              class="w-full bg-transparent border-b border-slate-300 focus:border-cyan-400 py-2 pr-10 text-slate-800 outline-none transition-colors duration-200"
            />
          </div>
        </div>

        <!-- Confirm Password Field -->
        <div>
          <label class="block text-slate-600 font-semibold text-sm mb-1.5 pl-1">Confirm your password</label>
          <div class="relative flex items-center">
            <input
              v-model="confirmPassword"
              type="password"
              required
              class="w-full bg-transparent border-b border-slate-300 focus:border-cyan-400 py-2 pr-10 text-slate-800 outline-none transition-colors duration-200"
            />
          </div>
        </div>

        <!-- Submit Button -->
        <div class="pt-4 text-center">
          <button
            type="submit"
            :disabled="isSubmitting"
            class="w-full bg-gradient-to-r from-orange-400 to-cyan-400 hover:scale-105 active:scale-95 transition-all duration-300 text-white font-semibold py-3.5 rounded-full shadow-lg disabled:opacity-60"
          >
            {{ isSubmitting ? 'Creating account...' : 'Sign up' }}
          </button>
        </div>

        <!-- Login Link -->
        <div class="text-center mt-4">
          <button @click="router.push('/login')" type="button" class="text-xs text-slate-500 font-semibold hover:text-cyan-500 underline transition-colors">
            Already Have an account?
          </button>
        </div>

      </form>
    </div>
  </div>
</template>

<style scoped>
.animate-fade-in {
  animation: fadeIn 0.3s ease-out forwards;
}
@keyframes fadeIn {
  from { opacity: 0; transform: translateY(-5px); }
  to { opacity: 1; transform: translateY(0); }
}
</style>
