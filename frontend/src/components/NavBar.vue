<script setup lang="ts">
import { ref, onMounted, onBeforeUnmount } from 'vue'
import { useRouter } from 'vue-router'
import { useTheme } from '@/composables/useTheme'

const props = defineProps<{
  isLoggedIn?: boolean
  userEmail?: string
}>()

const emit = defineEmits<{
  logout: []
}>()

const router = useRouter()
const { theme, toggleTheme } = useTheme()
const showUserMenu = ref(false)

function handleGlobalClick(e: MouseEvent) {
  const target = e.target as HTMLElement
  const userMenu = document.querySelector('.user-menu-container')
  if (userMenu && !userMenu.contains(target)) {
    showUserMenu.value = false
  }
}

function toggleUserMenu() {
  showUserMenu.value = !showUserMenu.value
}

function logout() {
  showUserMenu.value = false
  emit('logout')
}

function goToViewer() {
  if (props.isLoggedIn) {
    router.push('/viewer')
  }
}

onMounted(() => {
  document.addEventListener('click', handleGlobalClick)
})

onBeforeUnmount(() => {
  document.removeEventListener('click', handleGlobalClick)
})
</script>

<template>
  <header class="navbar">
    <div class="nav-container">
      <!-- Logo -->
      <div class="nav-logo" @click="router.push('/')">
        <svg class="logo-icon" viewBox="0 0 40 40" fill="none" xmlns="http://www.w3.org/2000/svg">
          <rect x="2" y="2" width="36" height="36" rx="8" stroke="currentColor" stroke-width="2"/>
          <circle cx="13" cy="13" r="3" fill="currentColor" opacity="0.6"/>
          <circle cx="27" cy="13" r="3" fill="currentColor" opacity="0.6"/>
          <circle cx="13" cy="27" r="3" fill="currentColor" opacity="0.6"/>
          <circle cx="27" cy="27" r="3" fill="currentColor" opacity="0.6"/>
          <path d="M17 20h6M20 17v6" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
        </svg>
        <span class="logo-text">DentVision</span>
      </div>

      <!-- Nav Actions -->
      <div class="nav-actions">
        <router-link to="/help" class="nav-link">
          <svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
            <circle cx="12" cy="12" r="10" stroke="currentColor" stroke-width="2"/>
            <path d="M12 16v-4M12 8h.01" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
          </svg>
          <span>帮助</span>
        </router-link>
        
        <!-- Theme Toggle Button -->
        <button class="theme-toggle-btn" type="button" @click="toggleTheme">
          <svg v-if="theme === 'dark'" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
            <path d="M21 12.79A9 9 0 1111.21 3 7 7 0 0021 12.79z" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
          </svg>
          <svg v-else viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
            <circle cx="12" cy="12" r="5" stroke="currentColor" stroke-width="2"/>
            <path d="M12 1v2M12 21v2M4.22 4.22l1.42 1.42M18.36 18.36l1.42 1.42M1 12h2M21 12h2M4.22 19.78l1.42-1.42M18.36 5.64l1.42-1.42" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
          </svg>
        </button>
        
        <a href="https://github.com/zhujie007/computer_competition" target="_blank" class="nav-link">
          <svg viewBox="0 0 24 24" fill="currentColor" xmlns="http://www.w3.org/2000/svg">
            <path d="M12 0c-6.626 0-12 5.373-12 12 0 5.302 3.438 9.8 8.207 11.387.599.111.793-.261.793-.577v-2.234c-3.338.726-4.033-1.416-4.033-1.416-.546-1.387-1.333-1.756-1.333-1.756-1.089-.745.083-.729.083-.729 1.205.084 1.839 1.237 1.839 1.237 1.07 1.834 2.807 1.304 3.492.997.107-.775.418-1.305.762-1.604-2.665-.305-5.467-1.334-5.467-5.931 0-1.311.469-2.381 1.236-3.221-.124-.303-.535-1.524.117-3.176 0 0 1.008-.322 3.301 1.23.957-.266 1.983-.399 3.003-.404 1.02.005 2.047.138 3.006.404 2.291-1.552 3.297-1.23 3.297-1.23.653 1.653.242 2.874.118 3.176.77.84 1.235 1.911 1.235 3.221 0 4.609-2.807 5.624-5.479 5.921.43.372.823 1.102.823 2.222v3.293c0 .319.192.694.801.576 4.765-1.589 8.199-6.086 8.199-11.386 0-6.627-5.373-12-12-12z"/>
          </svg>
          <span>GitHub</span>
        </a>
        
        <!-- Logged in: show user avatar -->
        <div v-if="isLoggedIn" class="user-menu-container">
          <button class="user-avatar-btn" type="button" @click="toggleUserMenu">
            <div class="avatar-circle">
              <svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
                <path d="M20 21v-2a4 4 0 00-4-4H8a4 4 0 00-4 4v2" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
                <circle cx="12" cy="7" r="4" stroke="currentColor" stroke-width="2"/>
              </svg>
            </div>
          </button>
          <div v-if="showUserMenu" class="user-dropdown">
            <div class="user-info">
              <div class="user-avatar-small">
                <svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
                  <path d="M20 21v-2a4 4 0 00-4-4H8a4 4 0 00-4 4v2" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
                  <circle cx="12" cy="7" r="4" stroke="currentColor" stroke-width="2"/>
                </svg>
              </div>
              <div class="user-email">{{ userEmail }}</div>
            </div>
            <div class="dropdown-divider"></div>
            <button class="dropdown-item" type="button" @click="goToViewer">
              <svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
                <path d="M5 12h14M12 5l7 7-7 7" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
              </svg>
              进入系统
            </button>
            <button class="dropdown-item logout" type="button" @click="logout">
              <svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
                <path d="M9 21H5a2 2 0 01-2-2V5a2 2 0 012-2h4M16 17l5-5-5-5M21 12H9" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
              </svg>
              退出登录
            </button>
          </div>
        </div>
        
        <!-- Not logged in: show login button -->
        <router-link v-else to="/login" class="btn-login">
          登录
        </router-link>
      </div>
    </div>
  </header>
</template>

<style scoped>
.navbar {
  position: fixed;
  top: 1rem;
  left: 50%;
  transform: translateX(-50%);
  z-index: 100;
  background: rgba(255, 255, 255, 0.85);
  backdrop-filter: blur(16px);
  border: 1px solid rgba(255, 255, 255, 0.5);
  border-radius: 1rem;
  box-shadow: 
    0 4px 6px -1px rgba(0, 0, 0, 0.05),
    0 10px 20px -5px rgba(0, 0, 0, 0.08),
    0 0 0 1px rgba(0, 0, 0, 0.02);
  animation: navFloatIn 0.6s cubic-bezier(0.16, 1, 0.3, 1) forwards;
  width: 50%;
  max-width: 800px;
  min-width: 360px;
}

@keyframes navFloatIn {
  from {
    opacity: 0;
    transform: translateX(-50%) translateY(-20px);
  }
  to {
    opacity: 1;
    transform: translateX(-50%) translateY(0);
  }
}

.nav-container {
  width: 100%;
  padding: 0.5rem 1rem;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 1rem;
}

.nav-logo {
  display: flex;
  align-items: center;
  gap: 0.625rem;
  cursor: pointer;
  transition: transform 0.2s ease;
}

.nav-logo:hover {
  transform: scale(1.02);
}

.logo-icon {
  width: 32px;
  height: 32px;
  color: var(--color-primary);
  filter: drop-shadow(0 2px 4px rgba(8, 145, 178, 0.2));
}

.logo-text {
  font-size: 1.125rem;
  font-weight: 700;
  color: var(--color-text);
  letter-spacing: -0.02em;
  background: linear-gradient(135deg, var(--color-primary), var(--color-secondary));
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  background-clip: text;
}

.nav-actions {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  margin-right: 0;
}

.nav-link {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 0.375rem;
  padding: 0.5rem 0.75rem;
  background: transparent;
  border: none;
  font-size: 0.875rem;
  font-weight: 500;
  color: var(--color-text-secondary);
  cursor: pointer;
  border-radius: 0.75rem;
  transition: all 0.2s ease;
  position: relative;
  overflow: hidden;
  white-space: nowrap;
  text-decoration: none;
}

.nav-link span {
  transition: opacity 0.2s ease;
}

.nav-link::before {
  content: '';
  position: absolute;
  inset: 0;
  background: linear-gradient(135deg, rgba(8, 145, 178, 0.08), rgba(34, 211, 238, 0.08));
  opacity: 0;
  transition: opacity 0.2s ease;
  border-radius: inherit;
}

.nav-link:hover {
  color: var(--color-primary);
  background: rgba(8, 145, 178, 0.06);
}

.nav-link:hover::before {
  opacity: 1;
}

.nav-link:active {
  transform: scale(0.98);
}

.nav-link svg {
  width: 18px;
  height: 18px;
  transition: transform 0.2s ease;
  flex-shrink: 0;
}

.nav-link:hover svg {
  transform: scale(1.1);
}

.theme-toggle-btn {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 36px;
  height: 36px;
  background: transparent;
  border: none;
  border-radius: 0.75rem;
  cursor: pointer;
  color: var(--color-text-secondary);
  transition: all 0.2s ease;
}

.theme-toggle-btn:hover {
  background: rgba(8, 145, 178, 0.06);
  color: var(--color-primary);
}

.theme-toggle-btn svg {
  width: 20px;
  height: 20px;
}

.btn-login {
  padding: 0.5rem 1.25rem;
  background: linear-gradient(135deg, var(--color-primary), var(--color-secondary));
  color: white;
  border: none;
  border-radius: 0.75rem;
  font-size: 0.875rem;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.3s cubic-bezier(0.16, 1, 0.3, 1);
  box-shadow: 
    0 2px 8px color-mix(in srgb, var(--color-primary) 25%, transparent),
    0 0 0 1px color-mix(in srgb, var(--color-primary) 10%, transparent);
  position: relative;
  overflow: hidden;
  text-decoration: none;
  display: inline-block;
}

.btn-login::before {
  content: '';
  position: absolute;
  inset: 0;
  background: linear-gradient(135deg, rgba(255,255,255,0.2), transparent);
  opacity: 0;
  transition: opacity 0.3s ease;
}

.btn-login:hover {
  transform: translateY(-2px);
  box-shadow: 
    0 4px 16px rgba(8, 145, 178, 0.35),
    0 0 0 1px rgba(8, 145, 178, 0.15);
  color: white;
  text-decoration: none;
}

.btn-login:hover::before {
  opacity: 1;
}

.btn-login:active {
  transform: translateY(0);
}

/* ==================== USER MENU ==================== */
.user-menu-container {
  position: relative;
}

.user-avatar-btn {
  background: none;
  border: none;
  cursor: pointer;
  padding: 0;
  display: flex;
  align-items: center;
  justify-content: center;
}

.avatar-circle {
  width: 34px;
  height: 34px;
  border-radius: 0.75rem;
  background: linear-gradient(135deg, var(--color-primary), var(--color-secondary));
  display: flex;
  align-items: center;
  justify-content: center;
  transition: all 0.3s cubic-bezier(0.16, 1, 0.3, 1);
  box-shadow: 
    0 2px 8px color-mix(in srgb, var(--color-primary) 25%, transparent),
    0 0 0 2px var(--color-border-light);
}

.avatar-circle:hover {
  transform: scale(1.05) translateY(-1px);
  box-shadow: 
    0 4px 16px rgba(8, 145, 178, 0.35),
    0 0 0 2px rgba(255, 255, 255, 0.8);
}

.avatar-circle svg {
  width: 18px;
  height: 18px;
  color: white;
}

.user-dropdown {
  position: absolute;
  top: calc(100% + 10px);
  right: 0;
  min-width: 200px;
  background: rgba(255, 255, 255, 0.95);
  backdrop-filter: blur(12px);
  border: 1px solid rgba(255, 255, 255, 0.5);
  border-radius: 1rem;
  box-shadow: 
    0 10px 40px rgba(0, 0, 0, 0.12),
    0 0 0 1px rgba(0, 0, 0, 0.02);
  padding: 0.5rem;
  z-index: 100;
  animation: dropdownFadeIn 0.25s cubic-bezier(0.16, 1, 0.3, 1);
}

@keyframes dropdownFadeIn {
  from {
    opacity: 0;
    transform: translateY(-12px) scale(0.95);
  }
  to {
    opacity: 1;
    transform: translateY(0) scale(1);
  }
}

.user-info {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  padding: 0.875rem 1rem;
}

.user-avatar-small {
  width: 36px;
  height: 36px;
  border-radius: 0.75rem;
  background: linear-gradient(135deg, var(--color-primary), var(--color-secondary));
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  box-shadow: 0 2px 8px color-mix(in srgb, var(--color-primary) 25%, transparent);
}

.user-avatar-small svg {
  width: 18px;
  height: 18px;
  color: white;
}

.user-email {
  padding: 0.5rem 1rem 0.75rem;
  font-size: 0.8125rem;
  color: var(--color-text-secondary);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.dropdown-divider {
  height: 1px;
  background: var(--color-border);
  margin: 0.375rem 0;
}

.dropdown-item {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 0.75rem;
  width: 100%;
  padding: 0.75rem 1rem;
  background: none;
  border: none;
  border-radius: 0.625rem;
  font-size: 0.875rem;
  color: var(--color-text);
  cursor: pointer;
  transition: all 0.2s ease;
  text-decoration: none;
}

.dropdown-item:hover {
  background: rgba(8, 145, 178, 0.08);
  color: var(--color-primary);
}

.dropdown-item svg {
  width: 18px;
  height: 18px;
  color: var(--color-text-secondary);
  transition: color 0.2s ease;
}

.dropdown-item:hover svg {
  color: var(--color-primary);
}

.dropdown-item.logout {
  color: var(--color-error);
}

.dropdown-item.logout:hover {
  background: color-mix(in srgb, var(--color-error) 8%, transparent);
  color: var(--color-error);
}

.dropdown-item.logout svg {
  color: var(--color-error);
}

.dropdown-item.logout:hover svg {
  color: var(--color-error);
}

/* ==================== RESPONSIVE ==================== */
@media (max-width: 768px) {
  .navbar {
    top: 0.75rem;
    width: 70%;
    min-width: 300px;
  }
  
  .nav-container {
    padding: 0.5rem 0.875rem;
    gap: 0.5rem;
  }
  
  .logo-icon {
    width: 28px;
    height: 28px;
  }
  
  .logo-text {
    font-size: 1rem;
  }
  
  .nav-link span {
    display: none;
  }
  
  .nav-link {
    padding: 0.5rem;
  }
}

@media (max-width: 640px) {
  .navbar {
    top: 0.5rem;
    width: 85%;
    min-width: 280px;
    border-radius: 0.75rem;
  }

  .nav-container {
    padding: 0.5rem 0.75rem;
    gap: 0.375rem;
  }

  .nav-link {
    display: none;
  }
  
  .nav-link:last-child {
    display: flex;
  }
}

/* ==================== DARK MODE OVERRIDES ==================== */
[data-theme="dark"] .navbar {
  background: var(--color-bg-secondary);
  border-color: var(--color-border);
}

[data-theme="dark"] .user-dropdown {
  background: var(--color-bg-secondary);
  border-color: var(--color-border);
}

[data-theme="dark"] .dropdown-item:hover {
  background: var(--color-border-light);
}

[data-theme="dark"] .login-card {
  background: var(--color-bg-secondary);
  box-shadow: 0 4px 24px rgba(0, 0, 0, 0.3);
}
</style>
