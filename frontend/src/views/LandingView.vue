<script setup lang="ts">
import { ref, onMounted, onBeforeUnmount } from 'vue'
import { useRouter } from 'vue-router'
import NavBar from '../components/NavBar.vue'

const PARTICLE_COUNT = 10
const TYPING_SPEED = 80
const SCROLL_THROTTLE = 16
const TILT_THROTTLE = 16

const router = useRouter()
const isLoaded = ref(false)
const typingComplete = ref(false)
const isLoggedIn = ref(false)
const userEmail = ref('')

// AI Chat
const showChatDialog = ref(false)
const chatMessages = ref<{ role: 'user' | 'ai'; content: string }[]>([])
const chatInput = ref('')
const isAiTyping = ref(false)

const aiWelcome = "HiHi，我是你的AI好朋友牙小医～ 不管你有啥口腔种植的小疑问，尽管来问我哦！点击我帮你解答。"

const quickQuestions = [
  '分割精度如何',
  '如何使用',
  '种植钉规划依据'
]

const fullTitle = "口腔CBCT牙齿分割与微种植钉智能定位系统"
const displayedText = ref('')

interface Particle {
  id: number
  x: number
  y: number
  size: number
  duration: number
  delay: number
  opacity: number
}

const particles = ref<Particle[]>([])
const statsVisible = ref(false)
const statsRef = ref<HTMLElement | null>(null)

interface Ripple {
  id: number
  x: number
  y: number
}
const ripples = ref<Map<number, Ripple[]>>(new Map())
let rippleIdCounter = 0
let statsObserver: IntersectionObserver | null = null
let scrollRafId: number | null = null
let tiltRafId: number | null = null
let lastScrollTime = 0
let lastTiltTime = 0

function generateParticles() {
  particles.value = Array.from({ length: PARTICLE_COUNT }, (_, i) => ({
    id: i,
    x: Math.random() * 100,
    y: Math.random() * 100,
    size: Math.random() * 2 + 1,
    duration: Math.random() * 10 + 8,
    delay: Math.random() * 5,
    opacity: Math.random() * 0.15 + 0.05
  }))
}

function createRipple(e: MouseEvent, buttonKey: number) {
  const target = e.currentTarget as HTMLElement
  const rect = target.getBoundingClientRect()
  const x = e.clientX - rect.left
  const y = e.clientY - rect.top
  
  const id = rippleIdCounter++
  const currentRipples = ripples.value.get(buttonKey) || []
  ripples.value.set(buttonKey, [...currentRipples, { id, x, y }])
  
  setTimeout(() => {
    const ripplesArr = ripples.value.get(buttonKey) || []
    ripples.value.set(buttonKey, ripplesArr.filter(r => r.id !== id))
  }, 600)
}

function setupStatsObserver() {
  if (!statsRef.value) return
  
  statsObserver = new IntersectionObserver((entries) => {
    entries.forEach(entry => {
      if (entry.isIntersecting) {
        statsVisible.value = true
      }
    })
  }, { threshold: 0.3 })
  
  statsObserver.observe(statsRef.value)
}

function checkLoginStatus() {
  const token = localStorage.getItem('dentvision_token')
  isLoggedIn.value = !!token && localStorage.getItem('dentvision_logged_in') === 'true'
  userEmail.value = localStorage.getItem('dentvision_user_email') || ''
}

function goToLogin() {
  if (isLoggedIn.value) {
    router.push('/viewer')
  } else {
    router.push('/login')
  }
}

function logout() {
  localStorage.removeItem('dentvision_token')
  localStorage.removeItem('dentvision_logged_in')
  localStorage.removeItem('dentvision_user_email')
  isLoggedIn.value = false
  userEmail.value = ''
}

function handleStartNow() {
  if (!isLoggedIn.value) {
    router.push('/login')
  } else {
    router.push('/viewer')
  }
}

function goToDesign() {
  router.push('/design')
}

function toggleChatDialog() {
  showChatDialog.value = !showChatDialog.value
}

function sendMessage(content?: string) {
  const message = content || chatInput.value.trim()
  if (!message) return
  
  chatMessages.value.push({ role: 'user', content: message })
  chatInput.value = ''
  
  isAiTyping.value = true
  chatMessages.value.push({ role: 'ai', content: '' })
  
  let displayText = ''
  let responseIndex = 0
  
  const responses: Record<string, string> = {
    '分割精度如何': '本产品采用先进的nnUNetv2分割网络，经过大量临床数据训练，分割精度可达98.5%以上，能够精准识别牙齿边界、牙槽骨等解剖结构。',
    '如何使用': '使用流程很简单：1）上传CBCT影像；2）系统自动进行牙齿分割；3）AI智能计算种植钉位置；4）查看并导出规划报告。',
    '种植钉规划依据': '种植钉规划基于以下参数：1）牙槽骨密度和高度；2）邻牙位置；3）神经管位置；4）美学区考虑。AI算法会综合这些因素给出最优方案。'
  }
  
  const response = responses[message] || '感谢您的提问！关于口腔种植钉定位，我们的系统会基于CBCT影像数据，通过AI算法自动分析并确定最佳植入位置。如果您想了解更多，可以上传CBCT图像体验完整流程哦～'
  
  const typeInterval = setInterval(() => {
    displayText = response.substring(0, responseIndex + 1)
    responseIndex++
    if (responseIndex >= response.length) {
      clearInterval(typeInterval)
      chatMessages.value[chatMessages.value.length - 1] = { role: 'ai', content: response }
      isAiTyping.value = false
    } else {
      chatMessages.value[chatMessages.value.length - 1] = { role: 'ai', content: displayText }
    }
  }, 100)
}

function minifyChat() {
  showChatDialog.value = false
}

async function typeText() {
  for (let i = 0; i < fullTitle.length; i++) {
    displayedText.value = fullTitle.substring(0, i + 1)
    await new Promise(resolve => setTimeout(resolve, TYPING_SPEED))
  }
  typingComplete.value = true
}

onMounted(() => {
  checkLoginStatus()
  generateParticles()
  
  setTimeout(() => {
    isLoaded.value = true
    typeText()
    setTimeout(setupStatsObserver, 100)
  }, 100)
})

onBeforeUnmount(() => {
  if (statsObserver) statsObserver.disconnect()
})
</script>

<template>
  <div class="landing-page">
    <!-- Floating Navigation Bar -->
    <NavBar 
      :isLoggedIn="isLoggedIn"
      :userEmail="userEmail"
      @logout="logout"
    />

    <!-- Hero Section -->
    <section class="hero" :class="{ 'loaded': isLoaded }">
      <!-- Particle Background -->
      <div class="particles-container">
        <div
          v-for="particle in particles"
          :key="particle.id"
          class="particle"
          :style="{
            left: `${particle.x}%`,
            top: `${particle.y}%`,
            width: `${particle.size}px`,
            height: `${particle.size}px`,
            '--duration': `${particle.duration}s`,
            '--delay': `${particle.delay}s`,
            '--opacity': particle.opacity
          }"
        />
      </div>
      
      <div class="hero-content">
        <!-- Title with typing effect -->
        <h1 class="hero-title">
          <span class="typing-wrapper">
            <span class="typing-text">{{ displayedText }}</span>
            <span class="typing-cursor" :class="{ 'hidden': typingComplete }">|</span>
          </span>
        </h1>
        
        <!-- Description with fade in -->
        <p class="hero-description" :class="{ 'fade-in': typingComplete }">
          本应用专为口腔种植临床与科研场景设计，可实现 CBCT 影像的智能分割、种植位点自动规划及三维可视化模拟，为医师提供精准、高效的术前辅助决策支持。
        </p>
        
        <!-- Buttons with staggered animation -->
        <div class="hero-actions" :class="{ 'fade-in': typingComplete }">
          <button 
            class="btn-primary ripple-btn" 
            type="button" 
            @click="handleStartNow"
            @mouseenter="(e) => createRipple(e, 1)"
          >
            <span class="ripple-container">
              <span
                v-for="ripple in (ripples.get(1) || [])"
                :key="ripple.id"
                class="ripple"
                :style="{ left: `${ripple.x}px`, top: `${ripple.y}px` }"
              />
            </span>
            <svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
              <path d="M5 12h14M12 5l7 7-7 7" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
            </svg>
            立即开始
          </button>
          <button
            class="btn-secondary ripple-btn"
            type="button"
            @click="goToDesign"
            @mouseenter="(e) => createRipple(e, 2)"
          >
            <span class="ripple-container">
              <span
                v-for="ripple in (ripples.get(2) || [])"
                :key="ripple.id"
                class="ripple ripple-secondary"
                :style="{ left: `${ripple.x}px`, top: `${ripple.y}px` }"
              />
            </span>
            <svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
              <path d="M12 2L2 7l10 5 10-5-10-5zM2 17l10 5 10-5M2 12l10 5 10-5" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
            </svg>
            产品介绍
          </button>
        </div>
        
        <!-- Stats with slide up and glow -->
        <div class="hero-stats" :class="{ 'fade-in': typingComplete, 'visible': statsVisible }" ref="statsRef">
          <div class="stat-item" :class="{ 'stat-animate': statsVisible }" style="--delay: 0s">
            <span class="stat-value">.nii.gz / .mha</span>
            <span class="stat-label">支持格式</span>
          </div>
          <div class="stat-divider"></div>
          <div class="stat-item" :class="{ 'stat-animate': statsVisible }" style="--delay: 0.1s">
            <span class="stat-value">2D + 3D</span>
            <span class="stat-label">视图与分割</span>
          </div>
          <div class="stat-divider"></div>
          <div class="stat-item" :class="{ 'stat-animate': statsVisible }" style="--delay: 0.2s">
            <span class="stat-value">AI 驱动</span>
            <span class="stat-label">智能分割</span>
          </div>
        </div>
      </div>
    </section>

    <!-- Footer -->
    <footer class="footer">
      <div class="footer-content">
        <div class="footer-copyright">
          © 2026 DentVision. 保留所有权利。
        </div>
      </div>
    </footer>

    <!-- AI Doctor Floating Button -->
    <button 
      class="ai-doctor-btn" 
      :class="{ 'bounce': !showChatDialog }"
      @click="toggleChatDialog"
    >
      <video 
        class="doctor-video" 
        autoplay 
        loop 
        muted 
        playsinline
      >
        <source src="@/assets/ai-doctor.mp4" type="video/mp4" />
      </video>
      <span class="doctor-tooltip">HiHi，我是你的AI好朋友牙小医呀～ 不管你有啥口腔种植的小疑问，尽管来问我哦！点击我让我帮你解答。</span>
    </button>

    <!-- Chat Dialog -->
    <div 
      class="chat-dialog-overlay" 
      :class="{ 'visible': showChatDialog }"
      @click.self="minifyChat"
    >
      <div class="chat-dialog">
        <div class="chat-header">
          <h3>AI智能助手</h3>
          <button class="chat-close" @click="minifyChat">
            <svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
              <path d="M18 6L6 18M6 6l12 12" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
            </svg>
          </button>
        </div>
        <div class="chat-messages">
          <div 
            v-for="(msg, index) in chatMessages" 
            :key="index" 
            class="chat-message"
            :class="msg.role"
          >
            {{ msg.content }}
          </div>
          <div v-if="isAiTyping" class="chat-message ai typing">
            <span class="typing-indicator"></span>
            <span class="typing-indicator"></span>
            <span class="typing-indicator"></span>
          </div>
        </div>
        <div class="chat-quick-questions">
          <button 
            v-for="q in quickQuestions" 
            :key="q"
            class="quick-btn"
            @click="sendMessage(q)"
          >
            {{ q }}
          </button>
        </div>
        <div class="chat-input-area">
          <input 
            v-model="chatInput" 
            type="text" 
            placeholder="请输入您的问题..."
            @keyup.enter="sendMessage()"
          />
          <button class="send-btn" @click="sendMessage()">
            <svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
              <path d="M22 2L11 13M22 2l-7 20-4-9-9-4 20-7z" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
            </svg>
          </button>
        </div>
      </div>
    </div>

    <!-- Background Decoration -->
    <div class="bg-decoration">
      <div class="bg-grid"></div>
      <img class="bg-tooth-model" src="@/assets/tooth-model.png" alt="牙齿模型" />
    </div>
  </div>
</template>

<style scoped>
@import url('https://fonts.googleapis.com/css2?family=Noto+Serif+SC:wght@400;500;600;700&display=swap');

.landing-page {
  min-height: 100vh;
  background: var(--color-bg);
  position: relative;
  overflow-x: hidden;
  display: flex;
  flex-direction: column;
}

/* ==================== PARTICLE SYSTEM ==================== */
.particles-container {
  position: absolute;
  inset: 0;
  overflow: hidden;
  pointer-events: none;
  z-index: 0;
}

.particle {
  position: absolute;
  background: var(--color-primary);
  border-radius: 50%;
  opacity: var(--opacity);
  animation: particleFloat var(--duration) ease-in-out var(--delay) infinite;
}

@keyframes particleFloat {
  0%, 100% {
    transform: translate(0, 0) scale(1);
    opacity: var(--opacity);
  }
  25% {
    transform: translate(8px, -12px) scale(1.1);
    opacity: calc(var(--opacity) * 1.1);
  }
  50% {
    transform: translate(-6px, -20px) scale(0.95);
    opacity: calc(var(--opacity) * 0.9);
  }
  75% {
    transform: translate(4px, -8px) scale(1.02);
    opacity: var(--opacity);
  }
}

/* ==================== FLOATING NAVIGATION ==================== */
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
  opacity: 0;
  width: 50%;
  max-width: 800px;
  min-width: 360px;
}

@keyframes navFloatIn {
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
    0 2px 8px rgba(8, 145, 178, 0.25),
    0 0 0 1px rgba(8, 145, 178, 0.1);
  position: relative;
  overflow: hidden;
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
    0 2px 8px rgba(8, 145, 178, 0.25),
    0 0 0 2px rgba(255, 255, 255, 0.5);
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
  box-shadow: 0 2px 8px rgba(8, 145, 178, 0.25);
}

.user-avatar-small svg {
  width: 18px;
  height: 18px;
  color: white;
}

.user-name {
  font-size: 0.9375rem;
  font-weight: 600;
  color: var(--color-text);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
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
  background: linear-gradient(90deg, transparent, var(--color-border-light), transparent);
  margin: 0.375rem 0.5rem;
}

.dropdown-item {
  display: flex;
  align-items: center;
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
  text-align: left;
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
  justify-content: center;
  margin-top: 0.25rem;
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

/* ==================== HERO SECTION ==================== */
.hero {
  flex: 1;
  padding: 5rem 2rem 4rem;
  width: 100%;
  max-width: 900px;
  margin: 0 auto;
  position: relative;
  opacity: 0;
  transition: opacity 0.6s ease;
  display: flex;
  align-items: center;
}

.hero.loaded {
  opacity: 1;
}

.hero-content {
  position: relative;
  z-index: 1;
  text-align: center;
  width: 100%;
  display: flex;
  flex-direction: column;
  align-items: center;
}

/* ==================== ENHANCED TYPING EFFECT ==================== */
.hero-title {
  font-size: 3rem;
  font-weight: 700;
  font-family: 'Noto Serif SC', serif;
  color: var(--color-text);
  line-height: 1.2;
  letter-spacing: 0.02em;
  margin: 0 auto 1rem;
  text-align: center;
  display: block;
  width: fit-content;
  max-width: 100%;
}

.typing-wrapper {
  display: inline-block;
  position: relative;
}

.typing-text {
  display: inline;
  color: var(--color-text);
}

.typing-cursor {
  display: inline-block;
  color: var(--color-primary);
  font-weight: 400;
  width: 3px;
  background: var(--color-primary);
  margin-left: 2px;
  animation: cursorSmoothBlink 1.2s ease-in-out infinite;
  box-shadow: 0 0 8px rgba(8, 145, 178, 0.6), 0 0 16px rgba(8, 145, 178, 0.3);
}

.typing-cursor.hidden {
  display: none;
}

@keyframes cursorSmoothBlink {
  0%, 45% { 
    opacity: 1;
    transform: scaleY(1);
  }
  50%, 95% { 
    opacity: 0;
    transform: scaleY(0.8);
  }
  100% {
    opacity: 1;
    transform: scaleY(1);
  }
}

.hero-title .highlight {
  display: block;
  background: linear-gradient(135deg, var(--color-primary), var(--color-secondary));
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  background-clip: text;
  margin-top: 0.25rem;
}

.hero-description {
  font-size: 1.125rem;
  font-family: 'Noto Sans SC', sans-serif;
  color: var(--color-text-secondary);
  line-height: 1.8;
  margin-bottom: 1.25rem;
  margin-left: auto;
  margin-right: auto;
  max-width: 520px;
  opacity: 0;
  transform: translateY(20px);
  transition: all 0.6s ease 0.3s;
  text-align: center;
}

.hero-description.fade-in {
  opacity: 1;
  transform: translateY(0);
}

/* ==================== ENHANCED BUTTONS WITH RIPPLE ==================== */
.hero-actions {
  display: flex;
  gap: 1rem;
  margin-bottom: 1.25rem;
  opacity: 0;
  transform: translateY(20px);
  justify-content: center;
  transition: all 0.6s ease 0.5s;
}

.hero-actions.fade-in {
  opacity: 1;
  transform: translateY(0);
}

.btn-primary, .btn-secondary {
  position: relative;
  overflow: hidden;
}

.ripple-btn {
  display: inline-flex;
  align-items: center;
  gap: 0.5rem;
  padding: 0.875rem 1.5rem;
  border: none;
  border-radius: var(--radius-lg);
  font-size: 0.9375rem;
  font-weight: 600;
  cursor: pointer;
  transition: all var(--transition-normal);
}

.btn-primary.ripple-btn {
  background: var(--color-primary);
  color: white;
  box-shadow: var(--shadow-primary);
}

.btn-primary.ripple-btn:hover {
  background: var(--color-primary-hover);
  transform: translateY(-2px);
}

.btn-secondary.ripple-btn {
  background: var(--color-bg-secondary);
  color: var(--color-text);
  border: 1px solid var(--color-border);
}

.btn-secondary.ripple-btn:hover {
  background: var(--color-border);
  border-color: var(--color-text-muted);
}

.ripple-btn svg {
  width: 18px;
  height: 18px;
  position: relative;
  z-index: 2;
}

.ripple-container {
  position: absolute;
  inset: 0;
  overflow: hidden;
  border-radius: inherit;
  pointer-events: none;
}

.ripple {
  position: absolute;
  width: 200px;
  height: 200px;
  background: radial-gradient(circle, rgba(255, 255, 255, 0.4) 0%, transparent 70%);
  border-radius: 50%;
  transform: translate(-50%, -50%) scale(0);
  animation: rippleExpand 0.6s ease-out forwards;
  pointer-events: none;
}

.ripple-secondary {
  background: radial-gradient(circle, rgba(8, 145, 178, 0.2) 0%, transparent 70%);
}

@keyframes rippleExpand {
  0% {
    transform: translate(-50%, -50%) scale(0);
    opacity: 1;
  }
  100% {
    transform: translate(-50%, -50%) scale(2.5);
    opacity: 0;
  }
}

/* ==================== ENHANCED STATS WITH GLOW ==================== */
.hero-stats {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 1.5rem;
  opacity: 0;
  transform: translateY(20px);
  transition: all 0.6s ease 0.7s;
}

.hero-stats.fade-in {
  opacity: 1;
  transform: translateY(0);
}

.stat-item {
  display: flex;
  flex-direction: column;
  gap: 0.25rem;
  padding: 0.5rem 0.75rem;
  border-radius: var(--radius-md);
  transition: all 0.3s ease;
}

.stat-item.stat-animate {
  animation: statSlideGlow 0.8s ease-out var(--delay) forwards;
}

@keyframes statSlideGlow {
  0% {
    opacity: 0;
    transform: translateY(15px) scale(0.95);
    box-shadow: none;
  }
  50% {
    box-shadow: 0 0 20px rgba(8, 145, 178, 0.3), inset 0 0 10px rgba(8, 145, 178, 0.1);
    background: rgba(8, 145, 178, 0.05);
  }
  100% {
    opacity: 1;
    transform: translateY(0) scale(1);
    box-shadow: 0 0 10px rgba(8, 145, 178, 0.1);
    background: transparent;
  }
}

.stat-item:hover {
  background: rgba(8, 145, 178, 0.05);
  box-shadow: 0 0 15px rgba(8, 145, 178, 0.15);
}

.stat-value {
  font-size: 1rem;
  font-weight: 700;
  color: var(--color-text);
}

.stat-label {
  font-size: 0.75rem;
  color: var(--color-text-muted);
}

.stat-divider {
  width: 1px;
  height: 32px;
  background: var(--color-border);
}

/* ==================== FOOTER ==================== */
.footer {
  border-top: 1px solid var(--color-border-light);
  padding: 0.3rem 1.5rem;
  background: var(--color-bg-secondary);
  margin-top: auto;
}

.footer-content {
  max-width: 1280px;
  margin: 0 auto;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 1.5rem;
}

.footer-copyright {
  font-size: 0.8125rem;
  color: var(--color-text-muted);
}

/* ==================== BACKGROUND DECORATION WITH PARALLAX ==================== */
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

.bg-tooth-model {
  position: absolute;
  left: 0%;
  top: 50%;
  transform: translateY(-40%);
  max-width: 400px;
  opacity: 0.45;
  pointer-events: none;
  mask-image: linear-gradient(to right, rgba(0,0,0,0.6), transparent);
  -webkit-mask-image: linear-gradient(to right, rgba(0,0,0,0.6), transparent);
}

/* ==================== RESPONSIVE ==================== */
@media (max-width: 1024px) {
  .hero {
    padding: 4rem 1.5rem 4rem;
    text-align: center;
  }

  .hero-description {
    margin-left: auto;
    margin-right: auto;
  }

  .hero-actions {
    justify-content: center;
  }

  .hero-stats {
    justify-content: center;
  }

  .bg-tooth-model {
    display: none;
  }
}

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

  .hero {
    padding: 3.5rem 1rem 3rem;
  }

  .hero-title {
    font-size: 1.875rem;
    width: fit-content;
    max-width: 100%;
  }

  .hero-actions {
    flex-direction: column;
  }

  .btn-primary, .btn-secondary {
    width: 100%;
    justify-content: center;
  }

  .hero-stats {
    flex-direction: column;
    gap: 0.75rem;
  }

  .stat-divider {
    display: none;
  }
}

/* ==================== REDUCED MOTION - ACCESSIBILITY ==================== */
@media (prefers-reduced-motion: reduce) {
  .hero,
  .hero-badge,
  .hero-description,
  .hero-actions,
  .hero-stats,
  .hero-visual {
    transition: none;
    opacity: 1;
    transform: none;
  }
  
  .typing-cursor {
    animation: none;
  }
  
  .badge-dot,
  .float-element,
  .particle,
  .typing-text,
  .stat-item.stat-animate,
  .visual-card,
  .bg-gradient {
    animation: none !important;
  }
  
  .visual-card {
    transform: none !important;
    filter: none !important;
  }
  
  .bg-gradient {
    transform: none !important;
  }
  
  .ripple {
    animation: none !important;
  }
  
  .stat-item {
    opacity: 1;
    transform: none;
    box-shadow: none;
    background: transparent;
  }
}

/* ==================== DARK MODE OVERRIDES ==================== */
[data-theme="dark"] .dropdown-item.logout {
  color: var(--color-error);
}

[data-theme="dark"] .dropdown-item.logout:hover {
  background: color-mix(in srgb, var(--color-error) 15%, transparent);
}

[data-theme="dark"] .dropdown-item.logout svg {
  color: var(--color-error);
}

[data-theme="dark"] .login-card {
  background: var(--color-bg-secondary);
  box-shadow: 0 4px 24px rgba(0, 0, 0, 0.3);
}

[data-theme="dark"] .hero {
  background: var(--color-bg);
}

[data-theme="dark"] .visual-card {
  background: var(--color-bg-secondary);
  border-color: var(--color-border);
}

[data-theme="dark"] .feature-card {
  background: var(--color-bg-secondary);
  border-color: var(--color-border);
}

[data-theme="dark"] .stat-item {
  background: var(--color-bg-secondary);
  border-color: var(--color-border);
}

/* ==================== AI DOCTOR FLOATING BUTTON ==================== */
.ai-doctor-btn {
  position: fixed;
  bottom: 5rem;
  right: 1.5rem;
  display: flex;
  align-items: center;
  gap: 0;
  padding: 0;
  border: none;
  border-radius: 50%;
  cursor: pointer;
  z-index: 1000;
  box-shadow: 0 4px 24px rgba(2, 132, 199, 0.4);
  transition: all 0.3s ease;
  width: 70px;
  height: 70px;
  overflow: visible;
}

.ai-doctor-btn:hover {
  transform: scale(1.05);
  box-shadow: 0 6px 32px rgba(59, 130, 246, 0.55);
  width: auto;
  padding: 0.875rem 1.25rem;
  border-radius: 50px;
  gap: 0.75rem;
  border: 2px solid white;
}

.ai-doctor-btn:hover .doctor-tooltip {
  opacity: 1;
  transform: translateX(0);
}

.ai-doctor-btn.bounce {
  animation: breathe 2s ease-in-out infinite;
}

@keyframes breathe {
  0%, 100% { transform: scale(1); }
  50% { transform: scale(1.1); }
}

.doctor-video {
  width: 70px;
  height: 70px;
  object-fit: cover;
  border-radius: 50%;
}

.doctor-tooltip {
  position: absolute;
  bottom: calc(100% + 12px);
  right: 0;
  width: 260px;
  padding: 0.875rem 1rem;
  background: white;
  border-radius: 12px;
  font-size: 0.8125rem;
  line-height: 1.5;
  color: var(--color-text);
  box-shadow: 0 4px 16px rgba(0, 0, 0, 0.12);
  opacity: 0;
  pointer-events: none;
  transform: translateY(10px);
  transition: all 0.3s ease;
  white-space: normal;
  text-align: left;
}

.doctor-tooltip::after {
  content: '';
  position: absolute;
  bottom: -8px;
  right: 50%;
  transform: translateX(50%);
  border: 8px solid transparent;
  border-top-color: white;
}

/* ==================== CHAT DIALOG ==================== */
.chat-dialog-overlay {
  position: fixed;
  inset: 0;
  background: rgba(0, 0, 0, 0.3);
  display: flex;
  justify-content: flex-end;
  align-items: center;
  z-index: 1001;
  opacity: 0;
  visibility: hidden;
  transition: all 0.3s ease;
}

.chat-dialog-overlay.visible {
  opacity: 1;
  visibility: visible;
}

.chat-dialog {
  width: 400px;
  height: 60vh;
  margin-right: -420px;
  background: var(--color-bg);
  border-radius: 16px 0 0 16px;
  border: 1px solid var(--color-border);
  display: flex;
  flex-direction: column;
  transition: margin-right 0.3s ease;
  box-shadow: -4px 0 24px rgba(0, 0, 0, 0.15);
}

.chat-dialog-overlay.visible .chat-dialog {
  margin-right: 0;
}

.chat-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 1rem 1.25rem;
  background: var(--color-primary);
  color: white;
  border-radius: 15px 0 0 0;
}

.chat-header h3 {
  font-size: 1.125rem;
  font-weight: 600;
  margin: 0;
}

.chat-close {
  width: 32px;
  height: 32px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: rgba(255, 255, 255, 0.2);
  border: none;
  border-radius: 8px;
  cursor: pointer;
  transition: background 0.2s ease;
}

.chat-close:hover {
  background: rgba(255, 255, 255, 0.3);
}

.chat-close svg {
  width: 18px;
  height: 18px;
  color: white;
}

.chat-messages {
  flex: 1;
  padding: 1rem;
  overflow-y: auto;
  display: flex;
  flex-direction: column;
  gap: 0.75rem;
}

.chat-message {
  max-width: 85%;
  padding: 0.75rem 1rem;
  border-radius: 12px;
  font-size: 0.9375rem;
  line-height: 1.5;
  word-wrap: break-word;
}

.chat-message.user {
  align-self: flex-end;
  background: var(--color-primary);
  color: white;
}

.chat-message.ai {
  align-self: flex-start;
  background: var(--color-bg-secondary);
  color: var(--color-text);
}

.chat-message.typing {
  display: flex;
  gap: 4px;
  padding: 0.75rem 1rem;
}

.typing-indicator {
  width: 8px;
  height: 8px;
  background: var(--color-text-muted);
  border-radius: 50%;
  animation: typing 1s ease-in-out infinite;
}

.typing-indicator:nth-child(2) { animation-delay: 0.2s; }
.typing-indicator:nth-child(3) { animation-delay: 0.4s; }

@keyframes typing {
  0%, 100% { opacity: 0.3; transform: translateY(0); }
  50% { opacity: 1; transform: translateY(-4px); }
}

.chat-quick-questions {
  display: flex;
  gap: 0.5rem;
  padding: 0.75rem 1rem;
  border-top: 1px solid var(--color-border);
}

.quick-btn {
  flex: 1;
  padding: 0.5rem 0.75rem;
  background: var(--color-bg-secondary);
  border: 1px solid var(--color-border);
  border-radius: 20px;
  font-size: 0.8125rem;
  color: var(--color-text-secondary);
  cursor: pointer;
  transition: all 0.2s ease;
  white-space: nowrap;
}

.quick-btn:hover {
  background: var(--color-primary);
  border-color: var(--color-primary);
  color: white;
}

.chat-input-area {
  display: flex;
  gap: 0.5rem;
  padding: 0.75rem 1rem;
  border-top: 1px solid var(--color-border);
}

.chat-input-area input {
  flex: 1;
  padding: 0.625rem 1rem;
  border: 1px solid var(--color-border);
  border-radius: 24px;
  font-size: 0.9375rem;
  background: var(--color-bg-secondary);
  color: var(--color-text);
}

.chat-input-area input:focus {
  outline: none;
  border-color: var(--color-primary);
}

.send-btn {
  width: 40px;
  height: 40px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: var(--color-primary);
  border: none;
  border-radius: 50%;
  cursor: pointer;
  transition: all 0.2s ease;
}

.send-btn:hover {
  background: var(--color-primary-hover);
  transform: scale(1.05);
}

.send-btn svg {
  width: 18px;
  height: 18px;
  color: white;
}

@media (max-width: 768px) {
  .chat-dialog {
    width: 100%;
    height: 70vh;
    margin-right: -100%;
    border-radius: 16px 16px 0 0;
  }
  
  .ai-doctor-btn {
    width: 56px;
    height: 56px;
    bottom: 4rem;
    right: 1rem;
  }
  
  .doctor-icon {
    width: 56px;
    height: 56px;
  }
  
  .doctor-icon svg {
    width: 54px;
    height: 54px;
  }
}
</style>
