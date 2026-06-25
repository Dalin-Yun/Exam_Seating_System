<template>
  <div class="page-wrapper">
    <div class="auth-card">

      <div v-if="!isCodeSent" class="step-container">
        <h2 class="title">Forgot Password</h2>
        <p class="subtitle">Enter your Email address</p>

        <p v-if="errorMessage" class="error-message">{{ errorMessage }}</p>

        <div class="input-group">
          <label>Enter email address</label>
          <div class="input-wrapper">
            <input
              type="email"
              v-model="email"
              placeholder="student@example.com"
              @keyup.enter="sendCode"
              :disabled="isLoading"
            />
            </div>
        </div>

        <button class="gradient-btn" @click="sendCode" :disabled="isLoading">
          {{ isLoading ? 'Sending...' : 'Send reset link' }}
        </button>
      </div>

      <div v-else class="step-container">
        <h2 class="title">Create New Password</h2>
        <p class="subtitle">A 6-digit code was sent to <strong>{{ email }}</strong></p>

        <p v-if="errorMessage" class="error-message">{{ errorMessage }}</p>
        <p v-if="successMessage" class="success-message">{{ successMessage }}</p>

        <div class="input-group">
          <label>6-Digit Reset Code</label>
          <input
            type="text"
            v-model="code"
            placeholder="123456"
            maxlength="6"
            :disabled="isLoading"
          />
        </div>

        <div class="input-group">
          <label>New Password</label>
          <input
            type="password"
            v-model="newPassword"
            placeholder="Enter new password"
            :disabled="isLoading"
          />
        </div>

        <div class="input-group">
          <label>Confirm Password</label>
          <input
            type="password"
            v-model="confirmPassword"
            placeholder="Confirm new password"
            @keyup.enter="submitNewPassword"
            :disabled="isLoading"
          />
        </div>

        <button class="gradient-btn" @click="submitNewPassword" :disabled="isLoading">
          {{ isLoading ? 'Saving Password...' : 'Save Password' }}
        </button>
      </div>

    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue';
import { useRouter } from 'vue-router';

const router = useRouter();

// --- STATE VARIABLES ---
const email = ref('');
const code = ref('');
const newPassword = ref('');
const confirmPassword = ref('');

// --- UI TOGGLES ---
const isCodeSent = ref(false);
const isLoading = ref(false);
const errorMessage = ref('');
const successMessage = ref('');

// --- API BASE URL ---
// Make sure this matches your Railway production URL!
const API_URL = 'https://examseatingsystem-production.up.railway.app';

// --- FUNCTION 1: Send the Email via Brevo ---
const sendCode = async () => {
  if (!email.value) {
    errorMessage.value = "Please enter an email address.";
    return;
  }

  isLoading.value = true;
  errorMessage.value = '';

  try {
    const response = await fetch(`${API_URL}/api/reset-password/`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ email: email.value })
    });

    const data = await response.json();

    if (response.ok) {
      // Success! Swap the screen to Step 2
      isCodeSent.value = true;
    } else {
      errorMessage.value = data.message || "Failed to send code. Is the email registered?";
    }
  } catch {
    errorMessage.value = "Could not reach the server. Is the Django backend running?";
  } finally {
    isLoading.value = false;
  }
};

// --- FUNCTION 2: Verify Code and Save New Password ---
const submitNewPassword = async () => {
  errorMessage.value = '';

  // Basic Frontend Validation
  if (!code.value || !newPassword.value || !confirmPassword.value) {
    errorMessage.value = "Please fill out all fields.";
    return;
  }
  if (newPassword.value !== confirmPassword.value) {
    errorMessage.value = "Passwords do not match!";
    return;
  }

  isLoading.value = true;

  try {
    const response = await fetch(`${API_URL}/api/reset-password/confirm-code/`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        email: email.value,
        code: code.value,
        new_password: newPassword.value
      })
    });

    const data = await response.json();

    if (response.ok) {
      errorMessage.value = '';
      successMessage.value = "Password successfully changed! Redirecting to login...";

      // Wait 2 seconds so the user can read the success message, then redirect
      setTimeout(() => {
        router.push('/login');
      }, 2000);

    } else {
      errorMessage.value = data.message || "Invalid or expired code. Please try again.";
    }
  } catch {
    errorMessage.value = "Could not reach the server. Please try again.";
  } finally {
    isLoading.value = false;
  }
};
</script>

<style scoped>
/* --- PAGE BACKGROUND --- */
.page-wrapper {
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  /* Adjust this gradient to match your exact Vercel background */
  background: linear-gradient(135deg, #f5f7fa 0%, #e4e8eb 100%);
  padding: 20px;
}

/* --- THE WHITE CARD --- */
.auth-card {
  background: white;
  width: 100%;
  max-width: 450px;
  padding: 40px;
  border-radius: 20px;
  box-shadow: 0 10px 30px rgba(0, 0, 0, 0.05);
  text-align: center;
}

.title {
  color: #1a1a1a;
  font-size: 24px;
  font-weight: 700;
  margin-bottom: 8px;
}

.subtitle {
  color: #666;
  font-size: 14px;
  margin-bottom: 30px;
}

/* --- INPUTS --- */
.input-group {
  text-align: left;
  margin-bottom: 20px;
}

.input-group label {
  display: block;
  font-size: 13px;
  color: #4a4a4a;
  margin-bottom: 8px;
  font-weight: 500;
}

.input-wrapper {
  position: relative;
}

input {
  width: 100%;
  padding: 12px 15px;
  border: 1px solid #e1e1e1;
  border-radius: 8px;
  font-size: 14px;
  transition: all 0.3s ease;
  box-sizing: border-box;
}

input:focus {
  outline: none;
  border-color: #06b6d4;
  box-shadow: 0 0 0 3px rgba(6, 182, 212, 0.1);
}

input:disabled {
  background-color: #f5f5f5;
  cursor: not-allowed;
}

/* --- THE GRADIENT BUTTON --- */
.gradient-btn {
  width: 100%;
  padding: 14px;
  border: none;
  border-radius: 25px; /* Pill shape */
  background: linear-gradient(to right, #f97316, #06b6d4); /* Orange to Teal */
  color: white;
  font-size: 16px;
  font-weight: 600;
  cursor: pointer;
  transition: opacity 0.3s ease, transform 0.1s ease;
  margin-top: 10px;
}

.gradient-btn:hover:not(:disabled) {
  opacity: 0.9;
}

.gradient-btn:active:not(:disabled) {
  transform: scale(0.98);
}

.gradient-btn:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

/* --- MESSAGES --- */
.error-message {
  color: #dc2626;
  font-size: 13px;
  margin-bottom: 20px;
  padding: 10px;
  background-color: #fef2f2;
  border-radius: 6px;
  border: 1px solid #fecaca;
}

.success-message {
  color: #16a34a;
  font-size: 13px;
  margin-bottom: 20px;
  padding: 10px;
  background-color: #f0fdf4;
  border-radius: 6px;
  border: 1px solid #bbf7d0;
}
</style>
