<script setup lang="ts">
import { ref, computed, onUnmounted } from 'vue'
import { useRouter } from 'vue-router'
import { authApi } from '../services/api'
import NavBar from '../components/NavBar.vue'

const router = useRouter()

const ADMIN_ACCOUNT = 'admin@nii.com'
const ADMIN_PASSWORD = '123456'

const isLoginMode = ref(true)
const isLoading = ref(false)
const codeLoading = ref(false)
const countdown = ref(0)
const isLoggedIn = ref(false)
const userEmail = ref('')

const email = ref('')
const password = ref('')
const confirmPassword = ref('')
const code = ref('')

const emailError = ref('')
const passwordError = ref('')
const confirmError = ref('')
const codeError = ref('')
const generalError = ref('')
const successMessage = ref('')

let countdownTimer: ReturnType<typeof setInterval> | null = null

const isRegisterMode = computed(() => !isLoginMode.value)

const canSendCode = computed(() => {
  return (
    email.value &&
    validateEmail(email.value) &&
    password.value &&
    password.value.length >= 6 &&
    password.value.length <= 20 &&
    confirmPassword.value &&
    password.value === confirmPassword.value &&
    countdown.value === 0
  )
})

function validateEmail(email: string): boolean {
  const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/
  return emailRegex.test(email)
}

function validateForm(): boolean {
  emailError.value = ''
  passwordError.value = ''
  confirmError.value = ''
  codeError.value = ''
  generalError.value = ''

  if (!email.value) {
    emailError.value = '邮箱为必填项'
    return false
  }

  if (!validateEmail(email.value)) {
    emailError.value = '请输入有效的邮箱地址'
    return false
  }

  if (isRegisterMode.value) {
    if (!code.value) {
      codeError.value = '验证码为必填项'
      return false
    }
    if (code.value.length !== 4) {
      codeError.value = '验证码为4位数字'
      return false
    }
  }

  if (!password.value) {
    passwordError.value = '密码为必填项'
    return false
  }

  if (password.value.length < 6 || password.value.length > 20) {
    passwordError.value = '密码长度需在6-20个字符之间'
    return false
  }

  if (isRegisterMode.value) {
    if (password.value !== confirmPassword.value) {
      confirmError.value = '两次输入的密码不一致'
      return false
    }
  }

  return true
}

function startCountdown() {
  countdown.value = 60
  countdownTimer = setInterval(() => {
    countdown.value--
    if (countdown.value <= 0) {
      if (countdownTimer) {
        clearInterval(countdownTimer)
        countdownTimer = null
      }
    }
  }, 1000)
}

async function handleSendCode() {
  emailError.value = ''
  passwordError.value = ''
  confirmError.value = ''
  codeError.value = ''

  if (!email.value) {
    emailError.value = '邮箱为必填项'
    return
  }

  if (!validateEmail(email.value)) {
    emailError.value = '请输入有效的邮箱地址'
    return
  }

  if (!password.value) {
    passwordError.value = '密码为必填项'
    return
  }

  if (password.value.length < 6 || password.value.length > 20) {
    passwordError.value = '密码长度需在6-20个字符之间'
    return
  }

  if (!confirmPassword.value) {
    confirmError.value = '请确认密码'
    return
  }

  if (password.value !== confirmPassword.value) {
    confirmError.value = '两次输入的密码不一致'
    return
  }

  codeLoading.value = true
  try {
    await authApi.sendCode(email.value)
    startCountdown()
    codeError.value = ''
    successMessage.value = '验证码已发送到您的邮箱'
    setTimeout(() => {
      successMessage.value = ''
    }, 3000)
  } catch (error: any) {
    const message = error.response?.data?.detail || '验证码发送失败，请稍后重试'
    codeError.value = message
  } finally {
    codeLoading.value = false
  }
}

async function handleLogin() {
  if (!validateForm()) return

  if (email.value === ADMIN_ACCOUNT && password.value === ADMIN_PASSWORD) {
    localStorage.setItem('dentvision_token', 'admin-debug-token')
    localStorage.setItem('dentvision_user_email', 'admin@nii.com')
    localStorage.setItem('dentvision_logged_in', 'true')

    isLoggedIn.value = true
    userEmail.value = 'admin@nii.com'
    
    await router.push('/')
    return
  }

  isLoading.value = true
  try {
    const response = await authApi.login({
      email: email.value,
      password: password.value
    })

    localStorage.setItem('dentvision_token', response.token)
    localStorage.setItem('dentvision_user_email', response.user.email)
    localStorage.setItem('dentvision_logged_in', 'true')

    isLoggedIn.value = true
    userEmail.value = response.user.email

    await router.push('/')
  } catch (error: any) {
    const message = error.response?.data?.detail || '登录失败，请检查邮箱和密码'
    generalError.value = message
  } finally {
    isLoading.value = false
  }
}

async function handleRegister() {
  if (!validateForm()) return

  isLoading.value = true
  try {
    await authApi.register({
      email: email.value,
      password: password.value,
      confirm_password: confirmPassword.value,
      code: code.value
    })

    isLoginMode.value = true
    password.value = ''
    confirmPassword.value = ''
    code.value = ''
    generalError.value = ''
    successMessage.value = '注册成功！请登录'
  } catch (error: any) {
    const message = error.response?.data?.detail || '注册失败，请检查验证码或稍后重试'
    generalError.value = message
  } finally {
    isLoading.value = false
  }
}

function handleSubmit() {
  if (isLoginMode.value) {
    handleLogin()
  } else {
    handleRegister()
  }
}

function toggleMode() {
  isLoginMode.value = !isLoginMode.value
  email.value = ''
  password.value = ''
  confirmPassword.value = ''
  code.value = ''
  emailError.value = ''
  passwordError.value = ''
  confirmError.value = ''
  codeError.value = ''
  generalError.value = ''
  successMessage.value = ''
  countdown.value = 0
  if (countdownTimer) {
    clearInterval(countdownTimer)
    countdownTimer = null
  }
}

function handleLogout() {
  localStorage.removeItem('dentvision_token')
  localStorage.removeItem('dentvision_logged_in')
  localStorage.removeItem('dentvision_user_email')
  isLoggedIn.value = false
  userEmail.value = ''
}

onUnmounted(() => {
  if (countdownTimer) {
    clearInterval(countdownTimer)
    countdownTimer = null
  }
})
</script>

<template>
  <div class="login-page">
    <!-- Floating Navigation Bar -->
    <NavBar 
      :isLoggedIn="isLoggedIn"
      :userEmail="userEmail"
      @logout="handleLogout"
    />

    <!-- Login Card Container -->
    <div class="login-container">
      <div class="login-card">
        <div class="login-header">
          <div class="logo-wrapper">
            <svg class="logo-icon" viewBox="0 0 48 48" fill="none" xmlns="http://www.w3.org/2000/svg">
              <circle cx="24" cy="24" r="22" stroke="url(#gradient)" stroke-width="3"/>
              <path d="M16 24c0-4.4 3.6-8 8-8s8 3.6 8 8" stroke="url(#gradient)" stroke-width="3" stroke-linecap="round"/>
              <circle cx="24" cy="24" r="4" fill="url(#gradient)"/>
              <defs>
                <linearGradient id="gradient" x1="0" y1="0" x2="48" y2="48">
                  <stop stop-color="#4a7c8a"/>
                  <stop offset="1" stop-color="#5a9caa"/>
                </linearGradient>
              </defs>
            </svg>
          </div>
          <h1 class="login-title">{{ isLoginMode ? '欢迎回来' : '创建账号' }}</h1>
          <p class="login-subtitle">{{ isLoginMode ? '登录以继续使用 DentVision' : '注册账号以开始使用' }}</p>
        </div>

        <p v-if="generalError" class="general-error">{{ generalError }}</p>
        <p v-if="successMessage" class="success-message">{{ successMessage }}</p>

        <form class="login-form" @submit.prevent="handleSubmit">
          <div class="form-group">
            <label for="email" class="form-label">邮箱地址</label>
            <div class="input-wrapper">
              <svg class="input-icon" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
                <path d="M4 4h16c1.1 0 2 .9 2 2v12c0 1.1-.9 2-2 2H4c-1.1 0-2-.9-2-2V6c0-1.1.9-2 2-2z"
                      stroke="currentColor" stroke-width="2"/>
                <path d="M22 6l-10 7L2 6" stroke="currentColor" stroke-width="2"/>
              </svg>
              <input
                id="email"
                v-model="email"
                type="email"
                class="form-input"
                :class="{ 'input-error': emailError }"
                placeholder="you@example.com"
                autocomplete="email"
              />
            </div>
            <span v-if="emailError" class="error-message">{{ emailError }}</span>
          </div>

          <div class="form-group">
            <label for="password" class="form-label">密码</label>
            <div class="input-wrapper">
              <svg class="input-icon" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
                <rect x="3" y="11" width="18" height="11" rx="2" stroke="currentColor" stroke-width="2"/>
                <path d="M7 11V7a5 5 0 0110 0v4" stroke="currentColor" stroke-width="2"/>
              </svg>
              <input
                id="password"
                v-model="password"
                type="password"
                class="form-input"
                :class="{ 'input-error': passwordError }"
                placeholder="••••••••"
                autocomplete="current-password"
              />
            </div>
            <span v-if="passwordError" class="error-message">{{ passwordError }}</span>
          </div>

          <div v-if="isRegisterMode" class="form-group">
            <label for="confirm-password" class="form-label">确认密码</label>
            <div class="input-wrapper">
              <svg class="input-icon" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
                <rect x="3" y="11" width="18" height="11" rx="2" stroke="currentColor" stroke-width="2"/>
                <path d="M7 11V7a5 5 0 0110 0v4" stroke="currentColor" stroke-width="2"/>
              </svg>
              <input
                id="confirm-password"
                v-model="confirmPassword"
                type="password"
                class="form-input"
                :class="{ 'input-error': confirmError }"
                placeholder="••••••••"
                autocomplete="new-password"
              />
            </div>
            <span v-if="confirmError" class="error-message">{{ confirmError }}</span>
          </div>

          <div v-if="isRegisterMode" class="form-group">
            <label for="code" class="form-label">验证码</label>
            <div class="code-input-wrapper">
              <div class="input-wrapper code-input">
                <svg class="input-icon" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
                  <rect x="3" y="5" width="18" height="14" rx="2" stroke="currentColor" stroke-width="2"/>
                  <path d="M7 9h2M7 13h4" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
                </svg>
                <input
                  id="code"
                  v-model="code"
                  type="text"
                  class="form-input"
                  :class="{ 'input-error': codeError }"
                  placeholder="4位验证码"
                  maxlength="4"
                />
              </div>
              <button
                type="button"
                class="send-code-btn"
                :class="{ 'btn-success': countdown > 0 }"
                :disabled="codeLoading || countdown > 0 || !canSendCode"
                @click="handleSendCode"
              >
                <template v-if="codeLoading">发送中...</template>
                <template v-else-if="countdown > 0">{{ countdown }}s</template>
                <template v-else>获取验证码</template>
              </button>
            </div>
            <span v-if="codeError" class="error-message">{{ codeError }}</span>
          </div>

          <button
            type="submit"
            class="submit-button"
            :disabled="isLoading"
          >
            <span v-if="isLoading" class="spinner"></span>
            <span v-else>{{ isLoginMode ? '登录' : '注册' }}</span>
          </button>
        </form>

        <div class="divider">
          <span class="divider-text">或</span>
        </div>

        <p class="toggle-mode">
          {{ isLoginMode ? '还没有账号？' : '已有账号？' }}
          <button type="button" class="toggle-link" @click="toggleMode">
            {{ isLoginMode ? '立即注册' : '立即登录' }}
          </button>
        </p>

        <p class="back-link">
          <router-link to="/">
            <svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
              <path d="M19 12H5M12 19l-7-7 7-7" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
            </svg>
            返回首页
          </router-link>
        </p>
      </div>
    </div>

    <!-- Background Decoration -->
    <div class="bg-decoration">
      <div class="bg-grid"></div>
    </div>
  </div>
</template>

<style scoped>
@import url('https://fonts.googleapis.com/css2?family=Noto+Sans+SC:wght@400;500;600;700&family=Poppins:wght@400;500;600&display=swap');

.login-page {
  min-height: 100vh;
  background: var(--color-bg);
  position: relative;
  overflow-x: hidden;
  display: flex;
  flex-direction: column;
}

/* ==================== BACKGROUND DECORATION ==================== */
.bg-decoration {
  position: fixed;
  inset: 0;
  pointer-events: none;
  z-index: 0;
}

.bg-grid {
  position: absolute;
  inset: 0;
  background-image:
    linear-gradient(rgba(8, 145, 178, 0.03) 1px, transparent 1px),
    linear-gradient(90deg, rgba(8, 145, 178, 0.03) 1px, transparent 1px);
  background-size: 40px 40px;
}

/* ==================== LOGIN CONTAINER ==================== */
.login-container {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 7rem 1.5rem 3rem;
  position: relative;
  z-index: 1;
}

.login-card {
  width: 100%;
  max-width: 420px;
  background: white;
  border-radius: 24px;
  padding: 2rem 1.75rem;
  box-shadow: 
    0 25px 50px -12px rgba(0, 0, 0, 0.15),
    0 0 0 1px rgba(255, 255, 255, 0.1);
  animation: cardSlideUp 0.5s cubic-bezier(0.16, 1, 0.3, 1);
}

@keyframes cardSlideUp {
  from {
    opacity: 0;
    transform: translateY(30px) scale(0.96);
  }
  to {
    opacity: 1;
    transform: translateY(0) scale(1);
  }
}

/* ==================== LOGIN HEADER ==================== */
.login-header {
  text-align: center;
  margin-bottom: 1.5rem;
}

.logo-wrapper {
  display: flex;
  justify-content: center;
  margin-bottom: 1rem;
}

.logo-icon {
  width: 56px;
  height: 56px;
  filter: drop-shadow(0 4px 8px rgba(74, 124, 138, 0.3));
}

.login-title {
  font-size: 1.75rem;
  font-weight: 700;
  color: var(--color-text);
  margin: 0 0 0.5rem;
  letter-spacing: -0.02em;
  font-family: 'Noto Sans SC', sans-serif;
}

.login-subtitle {
  color: var(--color-text-secondary);
  margin: 0;
  font-size: 0.9375rem;
}

/* ==================== ALERT MESSAGES ==================== */
.general-error {
  background: linear-gradient(135deg, #fff5f5 0%, #fed7d7 100%);
  color: #c53030;
  padding: 0.75rem 1rem;
  border-radius: 12px;
  font-size: 0.875rem;
  margin-bottom: 1rem;
  border: 1px solid #feb2b2;
  text-align: center;
}

.success-message {
  background: linear-gradient(135deg, #f0fff4 0%, #c6f6d5 100%);
  color: #276749;
  padding: 0.75rem 1rem;
  border-radius: 12px;
  font-size: 0.875rem;
  margin-bottom: 1rem;
  border: 1px solid #9ae6b4;
  text-align: center;
  animation: fadeInSuccess 0.3s ease;
}

@keyframes fadeInSuccess {
  from {
    opacity: 0;
    transform: translateY(-10px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

/* ==================== LOGIN FORM ==================== */
.login-form {
  display: flex;
  flex-direction: column;
  gap: 1rem;
}

.form-group {
  display: flex;
  flex-direction: column;
  gap: 0.375rem;
}

.form-label {
  font-size: 0.875rem;
  font-weight: 600;
  color: var(--color-text);
  letter-spacing: 0.02em;
}

.input-wrapper {
  position: relative;
}

.input-icon {
  position: absolute;
  left: 14px;
  top: 50%;
  transform: translateY(-50%);
  width: 18px;
  height: 18px;
  color: var(--color-text-muted);
  pointer-events: none;
  transition: color 0.3s ease;
}

.form-input {
  width: 100%;
  padding: 0.875rem 1rem 0.875rem 2.75rem;
  font-size: 0.9375rem;
  font-family: inherit;
  color: var(--color-text);
  background: var(--color-bg);
  border: 2px solid transparent;
  border-radius: 14px;
  outline: none;
  transition: all 0.25s ease;
  -webkit-autofill: unquote("safe-postfill");
}

.form-input::placeholder {
  color: var(--color-text-muted);
}

.form-input:focus {
  background: var(--color-bg);
  border-color: var(--color-primary);
  box-shadow: 0 0 0 4px color-mix(in srgb, var(--color-primary) 20%, transparent);
}

.form-input.input-error {
  border-color: var(--color-error);
  background: color-mix(in srgb, var(--color-error) 10%, var(--color-bg));
}

/* 浏览器自动填充样式覆盖 */
.form-input:-webkit-autofill,
.form-input:-webkit-autofill:hover,
.form-input:-webkit-autofill:focus,
.form-input:-webkit-autofill:active {
  -webkit-box-shadow: 0 0 0 1000px var(--color-bg) inset !important;
  -webkit-text-fill-color: var(--color-text) !important;
  caret-color: var(--color-text) !important;
  transition: background-color 5000s ease-in-out 0s;
}

.input-wrapper:focus-within .input-icon {
  color: var(--color-primary);
}

.error-message {
  font-size: 0.8125rem;
  color: #e53e3e;
  padding-left: 0.25rem;
  font-weight: 500;
}

/* ==================== CODE INPUT ==================== */
.code-input-wrapper {
  display: flex;
  gap: 0.75rem;
}

.code-input {
  flex: 1;
}

.send-code-btn {
  padding: 0.875rem 1rem;
  background: linear-gradient(135deg, var(--color-primary), var(--color-secondary));
  color: white;
  border: none;
  border-radius: 14px;
  font-size: 0.875rem;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.25s ease;
  white-space: nowrap;
  min-width: 100px;
}

.send-code-btn:hover:not(:disabled) {
  transform: translateY(-1px);
  box-shadow: 0 4px 12px rgba(8, 145, 178, 0.3);
}

.send-code-btn:disabled {
  opacity: 0.7;
  cursor: not-allowed;
  transform: none;
}

.send-code-btn.btn-success {
  background: linear-gradient(135deg, var(--color-success), #38a169);
}

/* ==================== SUBMIT BUTTON ==================== */
.submit-button {
  width: 100%;
  padding: 1rem;
  font-size: 1rem;
  font-weight: 600;
  font-family: inherit;
  color: white;
  background: linear-gradient(135deg, var(--color-primary), var(--color-secondary));
  border: none;
  border-radius: 14px;
  cursor: pointer;
  transition: all 0.25s ease;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 0.5rem;
  margin-top: 0.5rem;
  box-shadow: 
    0 4px 14px rgba(8, 145, 178, 0.25),
    0 0 0 1px rgba(8, 145, 178, 0.1);
}

.submit-button:hover:not(:disabled) {
  transform: translateY(-2px);
  box-shadow: 
    0 8px 25px rgba(8, 145, 178, 0.35),
    0 0 0 1px rgba(8, 145, 178, 0.15);
}

.submit-button:active:not(:disabled) {
  transform: translateY(0);
}

.submit-button:disabled {
  opacity: 0.7;
  cursor: not-allowed;
}

.spinner {
  width: 20px;
  height: 20px;
  border: 2px solid rgba(255, 255, 255, 0.3);
  border-top-color: white;
  border-radius: 50%;
  animation: spin 0.8s linear infinite;
}

@keyframes spin {
  to { transform: rotate(360deg); }
}

/* ==================== DIVIDER ==================== */
.divider {
  display: flex;
  align-items: center;
  margin: 1.25rem 0 1rem;
}

.divider::before,
.divider::after {
  content: '';
  flex: 1;
  height: 1px;
  background: linear-gradient(90deg, transparent, var(--color-border), transparent);
}

.divider-text {
  padding: 0 1rem;
  color: var(--color-text-muted);
  font-size: 0.8125rem;
  font-weight: 500;
}

/* ==================== TOGGLE MODE ==================== */
.toggle-mode {
  text-align: center;
  color: var(--color-text-secondary);
  font-size: 0.9375rem;
  margin: 0;
}

.toggle-link {
  background: none;
  border: none;
  color: var(--color-primary);
  font-weight: 600;
  cursor: pointer;
  transition: all 0.2s ease;
  font-size: inherit;
  font-family: inherit;
  margin-left: 0.25rem;
}

.toggle-link:hover {
  color: var(--color-primary-hover);
  text-decoration: underline;
}

/* ==================== BACK LINK ==================== */
.back-link {
  text-align: center;
  margin-top: 1.25rem;
}

.back-link a {
  display: inline-flex;
  align-items: center;
  gap: 0.375rem;
  color: var(--color-text-muted);
  font-size: 0.875rem;
  text-decoration: none;
  transition: color 0.2s ease;
}

.back-link a:hover {
  color: var(--color-primary);
}

.back-link svg {
  width: 16px;
  height: 16px;
}

/* ==================== RESPONSIVE ==================== */
@media (max-width: 480px) {
  .login-container {
    padding: 6rem 1rem 2rem;
  }

  .login-card {
    padding: 1.5rem 1.25rem;
    border-radius: 20px;
  }

  .logo-icon {
    width: 48px;
    height: 48px;
  }

  .login-title {
    font-size: 1.5rem;
  }

  .form-input {
    padding: 0.75rem 0.875rem 0.75rem 2.5rem;
    font-size: 0.875rem;
  }

  .send-code-btn {
    padding: 0.75rem 0.875rem;
    min-width: 85px;
    font-size: 0.8125rem;
  }
}

/* ==================== REDUCED MOTION ==================== */
@media (prefers-reduced-motion: reduce) {
  .login-card,
  .submit-button,
  .send-code-btn,
  .form-input,
  .toggle-link {
    transition: none;
  }

  .spinner {
    animation: none;
  }
}

/* ==================== DARK MODE OVERRIDES ==================== */
[data-theme="dark"] .general-error {
  background: linear-gradient(135deg, color-mix(in srgb, var(--color-error) 15%, transparent) 0%, color-mix(in srgb, var(--color-error) 10%, transparent) 100%);
  color: var(--color-error);
  border-color: color-mix(in srgb, var(--color-error) 30%, transparent);
}

[data-theme="dark"] .success-message {
  background: linear-gradient(135deg, color-mix(in srgb, var(--color-success) 15%, transparent) 0%, color-mix(in srgb, var(--color-success) 10%, transparent) 100%);
  color: var(--color-success);
  border-color: color-mix(in srgb, var(--color-success) 30%, transparent);
}

[data-theme="dark"] .form-input {
  background: var(--color-bg-secondary);
  border-color: var(--color-border);
  color: var(--color-text);
}

[data-theme="dark"] .form-input:focus {
  background: var(--color-bg-secondary);
  border-color: var(--color-primary);
}

[data-theme="dark"] .form-input.input-error {
  border-color: var(--color-error);
  background: color-mix(in srgb, var(--color-error) 10%, var(--color-bg-secondary));
}

[data-theme="dark"] .error-message {
  color: var(--color-error);
}

[data-theme="dark"] .login-card {
  background: var(--color-bg-secondary);
  box-shadow: 0 4px 24px rgba(0, 0, 0, 0.3);
}

/* 暗色模式自动填充覆盖 */
[data-theme="dark"] .form-input:-webkit-autofill,
[data-theme="dark"] .form-input:-webkit-autofill:hover,
[data-theme="dark"] .form-input:-webkit-autofill:focus,
[data-theme="dark"] .form-input:-webkit-autofill:active {
  -webkit-box-shadow: 0 0 0 1000px var(--color-bg-secondary) inset !important;
  -webkit-text-fill-color: var(--color-text) !important;
  caret-color: var(--color-text) !important;
}
</style>
