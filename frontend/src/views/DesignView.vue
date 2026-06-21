<script setup lang="ts">
import { ref, onMounted, onBeforeUnmount } from 'vue'
import { useRouter } from 'vue-router'

const PARTICLE_COUNT = 50

const router = useRouter()
const isLoaded = ref(false)
const isScrolling = ref(false)
const titleVisible = ref(false)
const subtitleVisible = ref(false)
const ctaVisible = ref(false)
const typingText = ref('')
const typingIndex = ref(0)
const showPreview = ref(false)
const showChatDialog = ref(false)
const chatMessages = ref<{ role: 'user' | 'ai'; content: string }[]>([])
const chatInput = ref('')
const isAiTyping = ref(false)

const quickQuestions = [
  '分割精度如何',
  '如何使用',
  '种植钉规划依据'
]

const aiWelcome = "HiHi，我是你的AI好朋友牙小医呀～ 不管你有啥口腔种植的小疑问，尽管来问我哦！点击我让我帮你解答。"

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

const mainTitle = '口腔CBCT牙齿分割与微种植钉智能定位系统'
const subTitle = '本产品核心致力于通过深度学习技术，实现口腔种植钉位置的自动化精准确定，为口腔种植临床工作提供高效、可靠的辅助支持。该产品采用先进的nnUNetv2分割网络，对输入的CBCT图像进行精准分割处理；后续通过专属算法，依托分割获取的口腔解剖结构数据，自动完成种植钉位置的定位与确定，大幅提升种植方案设计的效率与精度。'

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
const glowOrbs = ref<{ id: number; x: number; y: number; size: number; duration: number }[]>([])

function generateParticles() {
  particles.value = Array.from({ length: PARTICLE_COUNT }, (_, i) => ({
    id: i,
    x: Math.random() * 100,
    y: Math.random() * 100,
    size: Math.random() * 4 + 1,
    duration: Math.random() * 20 + 15,
    delay: Math.random() * 10,
    opacity: Math.random() * 0.15 + 0.05
  }))
  
  glowOrbs.value = Array.from({ length: 5 }, (_, i) => ({
    id: i,
    x: Math.random() * 80 + 10,
    y: Math.random() * 70 + 15,
    size: Math.random() * 200 + 150,
    duration: Math.random() * 8 + 6
  }))
}

function typeWriterEffect() {
  if (typingIndex.value < mainTitle.length) {
    typingText.value = mainTitle.substring(0, typingIndex.value + 1)
    typingIndex.value++
    setTimeout(typeWriterEffect, 150)
  }
}

function handleScroll() {
  if (window.scrollY > 100) {
    isScrolling.value = true
    showPreview.value = true
  } else {
    isScrolling.value = false
    showPreview.value = false
  }
}

function goBack() {
  router.push('/')
}

function goToViewer() {
  const token = localStorage.getItem('dentvision_token')
  if (token && localStorage.getItem('dentvision_logged_in') === 'true') {
    router.push('/viewer')
  } else {
    router.push('/login')
  }
}

onMounted(() => {
  generateParticles()
  
  setTimeout(() => {
    isLoaded.value = true
  }, 100)
  
  setTimeout(() => {
    typeWriterEffect()
  }, 500)
  
  setTimeout(() => {
    subtitleVisible.value = true
  }, 1500)
  
  setTimeout(() => {
    ctaVisible.value = true
  }, 2000)
  
  window.addEventListener('scroll', handleScroll)
})

onBeforeUnmount(() => {
  window.removeEventListener('scroll', handleScroll)
})
</script>

<template>
  <div class="design-page">
    <!-- Back Button (Fixed Position - Always Visible) -->
    <button class="back-button" @click="goBack">
      <svg class="back-icon" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
        <path d="M19 12H5M12 19l-7-7 7-7" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
      </svg>
      <span class="back-text">点我返回主页面</span>
    </button>

    <!-- Hero Section - Full Screen -->
    <section 
      class="hero" 
      :class="{ 'loaded': isLoaded, 'scrolling': isScrolling }"
    >
      <!-- Glow Orbs Background -->
      <div class="glow-orbs">
        <div
          v-for="orb in glowOrbs"
          :key="orb.id"
          class="glow-orb"
          :style="{
            left: `${orb.x}%`,
            top: `${orb.y}%`,
            width: `${orb.size}px`,
            height: `${orb.size}px`,
            animationDuration: `${orb.duration}s`
          }"
        />
      </div>
      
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
      
      <!-- 3D Tooth Model Representation -->
      <div class="tooth-model-container">
        <div class="tooth-model">
          <div class="tooth-crown"></div>
          <div class="tooth-root"></div>
          <div class="implant-screw"></div>
          <div class="glow-ring"></div>
        </div>
      </div>
      
      <div class="hero-content">
        <!-- Product Logo -->
        <div class="hero-logo" :class="{ 'fade-in': isLoaded }">
          <span class="logo-text">DentVision</span>
        </div>
        
        <!-- Main Title with Typewriter -->
        <h1 class="hero-title" :class="{ 'fade-in': titleVisible }">
          <span class="typing-wrapper">
            <span class="typing-text">{{ typingText }}</span>
            <span class="typing-cursor" v-if="typingIndex < mainTitle.length">|</span>
          </span>
        </h1>
        
        <!-- Sub Title -->
        <p class="hero-subtitle" :class="{ 'fade-in': subtitleVisible }">
          {{ subTitle }}
        </p>
        
        <!-- CTA Button -->
        <div class="hero-cta" :class="{ 'fade-in': ctaVisible }">
          <button 
            class="cta-button" 
            type="button" 
            @click="goToViewer"
          >
            <span class="cta-text">立即体验</span>
            <svg class="cta-arrow" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
              <path d="M5 12h14M12 5l7 7-7 7" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
            </svg>
          </button>
        </div>
      </div>
      
      <!-- Scroll Indicator -->
      <div class="scroll-indicator" :class="{ 'fade-in': ctaVisible }">
        <svg class="scroll-arrow" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
          <path d="M12 5v14M5 12l7 7 7-7" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
        </svg>
        <span class="scroll-text">向下滑动查看产品优势</span>
      </div>
    </section>

    <!-- Preview Section with Product Screenshot -->
    <section class="preview-section" :class="{ 'visible': showPreview }">
      <div class="preview-container">
        <h2>拥有简洁易用的操作界面</h2>
        <p class="preview-desc">简洁的设计，流畅的操作流程，让种植方案规划变得前所未有地简单高效</p>
        
        <div class="interface-preview">
          <div class="preview-header">
            <div class="preview-dots">
              <span></span><span></span><span></span>
            </div>
            <span class="preview-title">DentVision - 智能种植规划系统</span>
          </div>
          <div class="preview-body">
            <div class="preview-sidebar">
              <div class="sidebar-item active"></div>
              <div class="sidebar-item"></div>
              <div class="sidebar-item"></div>
              <div class="sidebar-item"></div>
            </div>
            <div class="preview-main">
              <div class="preview-canvas">
                <div class="tooth-preview-grid">
                  <div class="tooth-cell"></div>
                  <div class="tooth-cell"></div>
                  <div class="tooth-cell"></div>
                  <div class="tooth-cell highlight"></div>
                  <div class="tooth-cell"></div>
                  <div class="tooth-cell"></div>
                  <div class="tooth-cell"></div>
                  <div class="tooth-cell"></div>
                  <div class="tooth-cell"></div>
                </div>
              </div>
              <div class="preview-panel">
                <div class="panel-info">
                  <span>种植钉位置</span>
                  <span class="highlight-text">#46</span>
                </div>
                <div class="panel-info">
                  <span>深度</span>
                  <span class="highlight-text">12.5mm</span>
                </div>
                <div class="panel-info">
                  <span>角度</span>
                  <span class="highlight-text">25°</span>
                </div>
              </div>
            </div>
          </div>
        </div>
        
        <h2 class="preview-section-title">实现三维可视化模拟</h2>
        <p class="preview-desc">2D/3D 联动视图，可自由缩放、旋转查看影像细节</p>
        <img class="preview-image" src="@/assets/3d-visualization.png" alt="三维可视化模拟" />
        
        <h2 class="preview-section-title">实现AI智能分割</h2>
        <p class="preview-desc">通过nnUNetv2驱动，精准分割牙齿、颌骨、上颌窦等关键结构；分割结果和实际结果基本一致，实现高精度分割</p>
        <img class="preview-image" src="@/assets/ai-segmentation.png" alt="AI智能分割" />
        
        <h2 class="preview-section-title">实现种植钉智能规划</h2>
        <p class="preview-desc">自动计算符合临床标准的种植钉植入位置、角度、深度，并在模型中对应位置加入种植钉，为诊断提供依据（下图红色圆圈标注即为种植钉位置）</p>
        <img class="preview-image" src="@/assets/implant-planning.png" alt="种植钉智能规划" />
      </div>
    </section>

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
      <span class="doctor-tooltip">HiHi，我是你的AI好朋友牙小医～ 不管你有啥口腔种植的小疑问，尽管来问我哦！点击我帮你解答。</span>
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

.design-page {
  min-height: 200vh;
  background: var(--color-bg);
  position: relative;
  overflow-x: hidden;
}

/* ==================== HERO SECTION ==================== */
.hero {
  flex: 1;
  padding: 5rem 2rem 12rem;
  width: 100%;
  max-width: 900px;
  margin: 0 auto;
  position: relative;
  opacity: 0;
  transition: opacity 0.6s ease;
  display: flex;
  align-items: center;
  background: var(--color-bg);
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

.hero.scrolling {
  transform: translateY(-30px);
  opacity: 0.9;
}

/* Glow Orbs */
.glow-orbs {
  position: absolute;
  inset: 0;
  pointer-events: none;
  z-index: 0;
}

.glow-orb {
  position: absolute;
  border-radius: 50%;
  background: radial-gradient(circle, rgba(8, 145, 178, 0.15) 0%, transparent 70%);
  filter: blur(40px);
  animation: orbPulse ease-in-out infinite;
}

@keyframes orbPulse {
  0%, 100% {
    transform: scale(1);
    opacity: 0.5;
  }
  50% {
    transform: scale(1.2);
    opacity: 0.8;
  }
}

/* Background Decoration */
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

/* Particle Background */
.particles-container {
  position: absolute;
  inset: 0;
  overflow: hidden;
  pointer-events: none;
  z-index: 1;
}

.particle {
  position: absolute;
  background: #22d3ee;
  border-radius: 50%;
  opacity: var(--opacity);
  animation: particleFloat var(--duration) linear var(--delay) infinite;
}

@keyframes particleFloat {
  0% {
    transform: translateY(0) translateX(0);
    opacity: 0;
  }
  10% {
    opacity: var(--opacity);
  }
  90% {
    opacity: var(--opacity);
  }
  100% {
    transform: translateY(-120px) translateX(30px);
    opacity: 0;
  }
}

/* 3D Tooth Model */
.tooth-model-container {
  position: absolute;
  right: 10%;
  top: 50%;
  transform: translateY(-50%);
  width: 400px;
  height: 400px;
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 0;
  opacity: 0.25;
}

@media (max-width: 1024px) {
  .tooth-model-container {
    display: none;
  }
}

.tooth-model {
  position: relative;
  width: 120px;
  height: 180px;
}

.tooth-crown {
  position: absolute;
  top: 0;
  left: 50%;
  transform: translateX(-50%);
  width: 80px;
  height: 70px;
  background: linear-gradient(180deg, var(--color-primary), var(--color-secondary));
  border-radius: 40px 40px 20px 20px;
  opacity: 0.6;
}

.tooth-root {
  position: absolute;
  top: 60px;
  left: 50%;
  transform: translateX(-50%);
  width: 28px;
  height: 90px;
  background: linear-gradient(180deg, var(--color-primary), var(--color-secondary));
  border-radius: 14px;
  opacity: 0.5;
}

.implant-screw {
  position: absolute;
  top: 100px;
  left: 50%;
  transform: translateX(-50%);
  width: 18px;
  height: 60px;
  background: linear-gradient(90deg, var(--color-text-muted), var(--color-border), var(--color-text-muted));
  border-radius: 9px;
  opacity: 0.6;
}

.glow-ring {
  position: absolute;
  top: 110px;
  left: 50%;
  transform: translateX(-50%);
  width: 60px;
  height: 60px;
  border: 2px solid var(--color-primary);
  border-radius: 50%;
  opacity: 0.4;
  animation: ringRotate 4s linear infinite;
}

@keyframes ringRotate {
  from {
    transform: translateX(-50%) rotate(0deg);
  }
  to {
    transform: translateX(-50%) rotate(360deg);
  }
}

/* Back Button */
.back-button {
  position: fixed;
  top: 1.5rem;
  left: 1.5rem;
  display: flex;
  align-items: center;
  gap: 0.5rem;
  padding: 0.625rem 1rem;
  background: rgba(255, 255, 255, 0.9);
  backdrop-filter: blur(12px);
  border: 1px solid var(--color-border);
  border-radius: 12px;
  cursor: pointer;
  transition: all 0.3s ease;
  z-index: 100;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.08);
}

.back-button:hover {
  background: var(--color-primary);
  border-color: var(--color-primary);
  transform: translateY(-2px);
  box-shadow: 0 4px 16px rgba(8, 145, 178, 0.25);
}

.back-button:hover .back-icon,
.back-button:hover .back-text {
  color: white;
}

.back-icon {
  width: 20px;
  height: 20px;
  color: var(--color-text);
  transition: color 0.3s ease;
}

.back-text {
  font-size: 0.875rem;
  font-weight: 500;
  color: var(--color-text);
  white-space: nowrap;
}

/* Hero Content */
.hero-content {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  text-align: center;
  z-index: 2;
  padding: 2rem;
}

/* Logo */
.hero-logo {
  opacity: 0;
  transform: translateX(-50px) scale(0.85);
  transition: all 0.8s cubic-bezier(0.16, 1, 0.3, 1);
  margin-bottom: 1.5rem;
}

.hero-logo.fade-in {
  opacity: 1;
  transform: translateX(0) scale(1);
}

.logo-text {
  font-size: 3.5rem;
  font-weight: 700;
  font-family: 'Noto Serif SC', serif;
  letter-spacing: 0.02em;
  background: linear-gradient(135deg, var(--color-primary), var(--color-secondary));
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  background-clip: text;
}

/* Main Title */
.hero-title {
  opacity: 0;
  transform: translateY(20px);
  transition: all 1s ease;
  margin: 0 0 1rem;
}

.hero-title.fade-in {
  opacity: 1;
  transform: translateY(0);
}

.typing-wrapper {
  display: inline-block;
  position: relative;
}

.typing-text {
  font-size: 1.75rem;
  font-weight: 500;
  font-family: 'Noto Serif SC', serif;
  color: var(--color-text);
  line-height: 1.4;
}

.typing-cursor {
  display: inline-block;
  width: 3px;
  height: 1.75rem;
  background: var(--color-primary);
  margin-left: 2px;
  vertical-align: middle;
  animation: cursorBlink 1s ease-in-out infinite;
  box-shadow: 0 0 10px rgba(8, 145, 178, 0.6);
}

@keyframes cursorBlink {
  0%, 50% { opacity: 1; }
  51%, 100% { opacity: 0; }
}

@media (max-width: 768px) {
  .logo-text {
    font-size: 2.5rem;
  }
  .typing-text {
    font-size: 1.5rem;
  }
  .hero-title {
    height: auto;
  }
  .typing-cursor {
    height: 1.5rem;
  }
}

/* Sub Title */
.hero-subtitle {
  opacity: 0;
  transform: translateY(30px);
  transition: all 0.6s ease;
  margin: 0 0 2rem;
}

.hero-subtitle.fade-in {
  opacity: 1;
  transform: translateY(0);
}

.hero-subtitle {
  font-size: 1.0625rem;
  color: var(--color-text);
  font-weight: 500;
  width: 100%;
  max-width: 800px;
  line-height: 1.8;
  text-align: left;
  padding: 1rem 1.5rem;
  border: 1px solid #E8F4F8;
  border-left: 3px solid var(--color-primary);
  word-wrap: break-word;
  overflow-wrap: anywhere;
}

/* CTA Button */
.hero-cta {
  opacity: 0;
  transform: translateY(30px);
  transition: all 0.6s ease;
}

.hero-cta.fade-in {
  opacity: 1;
  transform: translateY(0);
}

.cta-button {
  display: inline-flex;
  align-items: center;
  gap: 0.75rem;
  padding: 1rem 2.5rem;
  background: var(--color-primary);
  color: white;
  border: none;
  border-radius: 16px;
  font-size: 1.125rem;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.3s cubic-bezier(0.16, 1, 0.3, 1);
  box-shadow: var(--shadow-primary);
}

.cta-button:hover {
  transform: scale(1.05);
  background: var(--color-primary-hover);
  box-shadow: 0 8px 32px rgba(8, 145, 178, 0.5);
}

.cta-button:hover .cta-arrow {
  animation: arrowMove 0.4s ease infinite;
}

.cta-arrow {
  width: 20px;
  height: 20px;
  transition: transform 0.3s ease;
}

@keyframes arrowMove {
  0%, 100% { transform: translateX(0); }
  50% { transform: translateX(5px); }
}

/* Scroll Indicator */
.scroll-indicator {
  position: absolute;
  bottom: 1rem;
  left: 50%;
  transform: translateX(-50%);
  display: flex;
  flex-direction: column-reverse;
  align-items: center;
  opacity: 0;
  transition: opacity 0.6s ease;
  margin-bottom: 3rem;
}

.scroll-indicator.fade-in {
  opacity: 1;
}

.scroll-text {
  font-size: 0.875rem;
  color: var(--color-text-secondary);
  margin-bottom: 0.5rem;
  white-space: nowrap;
}

.scroll-arrow {
  width: 40px;
  height: 40px;
  color: var(--color-primary);
  animation: arrowBounce 1.5s ease-in-out infinite;
}

@keyframes arrowBounce {
  0%, 100% { transform: translateY(0); }
  50% { transform: translateY(8px); }
}

/* ==================== PREVIEW SECTION ==================== */
.preview-section {
  min-height: 80vh;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 5rem 2rem;
  background: var(--color-bg-secondary);
  opacity: 0;
  transform: translateY(40px);
  transition: all 0.8s ease;
}

.preview-section.visible {
  opacity: 1;
  transform: translateY(0);
}

.preview-container {
  text-align: center;
  max-width: 900px;
}

.preview-container h2 {
  font-size: 2.25rem;
  font-weight: 600;
  color: var(--color-text);
  margin-bottom: 1rem;
  font-family: 'Noto Serif SC', serif;
}

.preview-section-title {
  font-size: 2rem;
  font-weight: 600;
  color: var(--color-text);
  margin-top: 3rem;
  margin-bottom: 0.5rem;
  font-family: 'Noto Serif SC', serif;
}

.preview-image {
  width: 100%;
  max-width: 100%;
  border-radius: 12px;
  border: 1px solid var(--color-border);
  margin-top: 1rem;
  object-fit: cover;
}

.preview-desc {
  font-size: 1.125rem;
  color: var(--color-text-secondary);
  margin-bottom: 3rem;
}

.interface-preview {
  background: var(--color-bg-secondary);
  border-radius: 12px;
  border: 1px solid var(--color-border);
  overflow: hidden;
  box-shadow: var(--shadow-lg);
}

.preview-header {
  display: flex;
  align-items: center;
  gap: 1rem;
  padding: 0.75rem 1rem;
  background: var(--color-bg);
  border-bottom: 1px solid var(--color-border);
}

.preview-dots {
  display: flex;
  gap: 0.5rem;
}

.preview-dots span {
  width: 12px;
  height: 12px;
  border-radius: 50%;
  background: var(--color-border);
}

.preview-dots span:nth-child(1) { background: #ef4444; }
.preview-dots span:nth-child(2) { background: #eab308; }
.preview-dots span:nth-child(3) { background: #22c55e; }

.preview-title {
  font-size: 0.875rem;
  color: var(--color-text-muted);
}

.preview-body {
  display: flex;
  padding: 1rem;
  gap: 1rem;
}

.preview-sidebar {
  width: 60px;
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
}

.sidebar-item {
  height: 40px;
  background: var(--color-bg-tertiary);
  border-radius: 6px;
}

.sidebar-item.active {
  background: rgba(8, 145, 178, 0.3);
  border: 1px solid var(--color-primary);
}

.preview-main {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 1rem;
}

.preview-canvas {
  flex: 1;
  min-height: 250px;
  background: var(--color-bg);
  border-radius: 8px;
  display: flex;
  align-items: center;
  justify-content: center;
}

.tooth-preview-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 0.5rem;
}

.tooth-cell {
  width: 40px;
  height: 40px;
  background: var(--color-bg-tertiary);
  border-radius: 8px;
}

.tooth-cell.highlight {
  background: rgba(8, 145, 178, 0.4);
  box-shadow: 0 0 15px rgba(34, 211, 238, 0.4);
}

.preview-panel {
  display: flex;
  gap: 1rem;
  justify-content: center;
}

.panel-info {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 0.25rem;
  padding: 0.75rem 1.25rem;
  background: var(--color-bg-tertiary);
  border-radius: 8px;
  font-size: 0.8125rem;
  color: var(--color-text-muted);
}

.highlight-text {
  font-size: 1.125rem;
  font-weight: 600;
  color: var(--color-primary);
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

@media (max-width: 768px) {
  .ai-doctor-btn {
    width: 60px;
    height: 60px;
  }
}

.ai-doctor-btn:hover {
  transform: scale(1.05);
  box-shadow: 0 6px 32px rgba(5, 150, 105, 0.55);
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

@media (max-width: 768px) {
  .doctor-video {
    width: 60px;
    height: 60px;
  }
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
</style>