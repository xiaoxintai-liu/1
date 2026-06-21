<script setup lang="ts">
import { ref, onMounted, onUnmounted } from 'vue'
import { useRouter } from 'vue-router'

const router = useRouter()

const activeSection = ref('getting-started')
const showBackToTop = ref(false)

interface Section {
  id: string
  label: string
  icon: string
}

interface FAQ {
  q: string
  a: string
  category: string
}

const sections: Section[] = [
  { id: 'getting-started', label: '快速开始', icon: 'rocket' },
  { id: 'features', label: '核心功能', icon: 'star' },
  { id: 'faq', label: '常见问题', icon: 'question' },
  { id: 'troubleshooting', label: '故障排除', icon: 'wrench' },
]

const faqs: FAQ[] = [
  { q: '支持哪些文件格式？', a: '目前支持 .nii.gz（NIfTI 压缩格式）和 .mha（MetaImage 格式）两种医学影像文件格式。', category: 'general' },
  { q: '文件大小有限制吗？', a: '单个文件最大支持 500MB。如果文件过大，建议先进行压缩或裁剪。', category: 'general' },
  { q: '分割结果可以下载吗？', a: '可以。完成分割后，点击"下载结果"按钮即可保存分割后的文件。', category: 'features' },
  { q: '3D 视图无法显示怎么办？', a: '请确保您的浏览器支持 WebGL 2.0，并更新显卡驱动程序。', category: 'troubleshooting' },
]

function scrollToSection(sectionId: string) {
  activeSection.value = sectionId
  const element = document.getElementById(sectionId)
  if (element) {
    element.scrollIntoView({ behavior: 'smooth', block: 'start' })
  }
}

function goBack() {
  router.push('/')
}

function handleScroll() {
  const sectionElements = document.querySelectorAll('.help-section')
  let current = 'getting-started'

  sectionElements.forEach((section) => {
    const sectionTop = (section as HTMLElement).offsetTop
    if (window.scrollY >= sectionTop - 100) {
      current = section.id
    }
  })

  activeSection.value = current
  showBackToTop.value = window.scrollY > 500
}

function scrollToTop() {
  window.scrollTo({ top: 0, behavior: 'smooth' })
}

onMounted(() => {
  window.addEventListener('scroll', handleScroll)
})

onUnmounted(() => {
  window.removeEventListener('scroll', handleScroll)
})
</script>

<template>
  <div class="help-page">
    <header class="help-header">
      <button class="back-btn" @click="goBack">
        <svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
          <path d="M19 12H5M12 19l-7-7 7-7" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
        </svg>
      </button>
      
      <div class="header-title">
        <svg class="header-logo" viewBox="0 0 48 48" fill="none" xmlns="http://www.w3.org/2000/svg">
          <rect x="4" y="4" width="40" height="40" rx="8" stroke="currentColor" stroke-width="2"/>
          <circle cx="16" cy="16" r="4" fill="currentColor" opacity="0.6"/>
          <circle cx="32" cy="16" r="4" fill="currentColor" opacity="0.6"/>
          <circle cx="16" cy="32" r="4" fill="currentColor" opacity="0.6"/>
          <circle cx="32" cy="32" r="4" fill="currentColor" opacity="0.6"/>
          <path d="M20 24h8M24 20v8" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
        </svg>
        <span>DentVision</span>
      </div>
    </header>

    <button
      class="back-to-top"
      :class="{ visible: showBackToTop }"
      @click="scrollToTop"
    >
      <svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
        <path d="M18 15l-6-6-6 6" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
      </svg>
    </button>

    <div class="help-container">
      <aside class="help-sidebar">
        <nav class="sidebar-nav">
          <button
            v-for="section in sections"
            :key="section.id"
            class="nav-item"
            :class="{ active: activeSection === section.id }"
            @click="scrollToSection(section.id)"
          >
            <span class="nav-icon">
              <svg v-if="section.icon === 'rocket'" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
                <path d="M12 2C6.5 2 2 6.5 2 12s4.5 10 10 10 10-4.5 10-10S17.5 2 12 2z" stroke="currentColor" stroke-width="2"/>
                <path d="M12 8v4m0 4h.01" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
              </svg>
              <svg v-else-if="section.icon === 'star'" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
                <path d="M12 2l3.09 6.26L22 9.27l-5 4.87 1.18 6.88L12 17.77l-6.18 3.25L7 14.14 2 9.27l6.91-1.01L12 2z" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
              </svg>
              <svg v-else-if="section.icon === 'keyboard'" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
                <rect x="2" y="4" width="20" height="16" rx="2" stroke="currentColor" stroke-width="2"/>
                <path d="M6 8h.01M10 8h.01M14 8h.01M18 8h.01M6 12h.01M10 12h.01M14 12h.01M18 12h.01M8 16h8" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
              </svg>
              <svg v-else-if="section.icon === 'question'" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
                <circle cx="12" cy="12" r="10" stroke="currentColor" stroke-width="2"/>
                <path d="M9.09 9a3 3 0 015.83 1c0 2-3 3-3 3M12 17h.01" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
              </svg>
              <svg v-else-if="section.icon === 'wrench'" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
                <path d="M14.7 6.3a1 1 0 000 1.4l1.6 1.6a1 1 0 001.4 0l3.77-3.77a6 6 0 01-7.94 7.94l-6.91 6.91a2.12 2.12 0 01-3-3l6.91-6.91a6 6 0 017.94-7.94l-3.76 3.76z" stroke="currentColor" stroke-width="2"/>
              </svg>
            </span>
            {{ section.label }}
          </button>
        </nav>
      </aside>

      <main class="help-content">
        <section id="getting-started" class="help-section">
          <div class="section-header">
            <div class="section-badge">
              <svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
                <path d="M13 10V3L4 14h7v7l9-11h-7z" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
              </svg>
              入门指南
            </div>
            <h2>快速开始</h2>
            <p class="section-desc">DentVision 是一个专业的医学图像查看器和分割平台，支持 .nii.gz 和 .mha 格式的医学影像文件。</p>

          </div>

          <div class="steps">
            <div class="step">
              <div class="step-marker">
                <span class="step-num">01</span>
                <div class="step-line"></div>
              </div>
              <div class="step-content">
                <h3>登录系统</h3>
                <p>点击右上角"登录"按钮，使用账号密码登录系统后，即可使用全部功能。</p>
              </div>
            </div>
            <div class="step">
              <div class="step-marker">
                <span class="step-num">02</span>
                <div class="step-line"></div>
              </div>
              <div class="step-content">
                <h3>上传医学图像</h3>
                <p>将 .nii.gz 或 .mha 文件拖放到上传区域，或点击"选择文件"按钮选择文件。</p>
              </div>
            </div>
            <div class="step">
              <div class="step-marker">
                <span class="step-num">03</span>
                <div class="step-line"></div>
              </div>
              <div class="step-content">
                <h3>查看与分析</h3>
                <p>使用轴向、矢状、冠状视图浏览图像，或切换到三维视图查看整体结构。</p>
              </div>
            </div>
            <div class="step">
              <div class="step-marker">
                <span class="step-num">04</span>
              </div>
              <div class="step-content">
                <h3>使用分割工具</h3>
                <p>点击"AI 分割"按钮自动分割目标区域，或使用手动工具进行精细调整。</p>
              </div>
            </div>
            <div class="step">
              <div class="step-marker">
                <span class="step-num">05</span>
              </div>
              <div class="step-content">
                <h3>种植钉植入规划</h3>
                <p>根据分割结果，使用种植钉植入规划工具选择合适的植入位置和角度。</p>
              </div>
            </div>
          </div>
        </section>

        <section id="features" class="help-section">
          <div class="section-header">
            <div class="section-badge">
              <svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
                <path d="M11.48 3.499a.562.562 0 011.04 0l2.125 5.111a.563.563 0 00.475.345l5.518.442c.499.04.701.663.321.988l-4.204 3.602a.563.563 0 00-.182.557l1.285 5.385a.562.562 0 01-.84.61l-4.725-2.885a.563.563 0 00-.586 0L6.982 20.54a.562.562 0 01-.84-.61l1.285-5.386a.562.562 0 00-.182-.557l-4.204-3.602a.563.563 0 01.321-.988l5.518-.442a.563.563 0 00.475-.345L11.48 3.5z" stroke="currentColor" stroke-width="2"/>
              </svg>
              核心功能
            </div>
            <h2>强大功能一览</h2>
            <p class="section-desc">DentVision 提供专业的医学图像处理工具，让您的工作更加高效。</p>
          </div>

          <div class="features-grid">
            <div class="feature-card">
              <div class="feature-icon">
                <svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
                  <path d="M4 5a1 1 0 011-1h4a1 1 0 011 1v4a1 1 0 01-1 1H5a1 1 0 01-1-1V5zM14 5a1 1 0 011-1h4a1 1 0 011 1v4a1 1 0 01-1 1h-4a1 1 0 01-1-1V5zM4 15a1 1 0 011-1h4a1 1 0 011 1v4a1 1 0 01-1 1H5a1 1 0 01-1-1v-4zM14 15a1 1 0 011-1h4a1 1 0 011 1v4a1 1 0 01-1 1h-4a1 1 0 01-1-1v-4z" stroke="currentColor" stroke-width="2"/>
                </svg>
              </div>
              <h3>多视图浏览</h3>
              <p>轴向、冠状、矢状三种切面视图自由切换</p>
            </div>
            <div class="feature-card">
              <div class="feature-icon">
                <svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
                  <path d="M21 16V8a2 2 0 00-1-1.73l-7-4a2 2 0 00-2 0l-7 4A2 2 0 003 8v8a2 2 0 001 1.73l7 4a2 2 0 002 0l7-4A2 2 0 0021 16z" stroke="currentColor" stroke-width="2"/>
                  <path d="M3.27 6.96L12 12.01l8.73-5.05M12 22.08V12" stroke="currentColor" stroke-width="2"/>
                </svg>
              </div>
              <h3>种植钉植入规划</h3>
              <p>智能规划种植钉植入位置与角度可视化辅助决策</p>
            </div>
            <div class="feature-card">
              <div class="feature-icon">
                <svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
                  <path d="M9.663 17h4.673M12 3v1m6.364 1.636l-.707.707M21 12h-1M4 12H3m3.343-5.657l-.707-.707m2.828 9.9a5 5 0 117.072 0l-.548.547A3.374 3.374 0 0014 18.469V19a2 2 0 11-4 0v-.531c0-.895-.356-1.754-.988-2.386l-.548-.547z" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
                </svg>
              </div>
              <h3>AI 智能分割</h3>
              <p>基于深度学习的自动分割，准确率高达 91.2%</p>
            </div>
            <div class="feature-card">
              <div class="feature-icon">
                <svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
                  <path d="M21 15v4a2 2 0 01-2 2H5a2 2 0 01-2-2v-4M7 10l5 5 5-5M12 15V3" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
                </svg>
              </div>
              <h3>结果导出</h3>
              <p>一键下载分割结果，支持多种格式</p>
            </div>
          </div>
        </section>

        <section id="faq" class="help-section">
          <div class="section-header">
            <div class="section-badge">
              <svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
                <circle cx="12" cy="12" r="10" stroke="currentColor" stroke-width="2"/>
                <path d="M9.09 9a3 3 0 015.83 1c0 2-3 3-3 3M12 17h.01" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
              </svg>
              答疑解惑
            </div>
            <h2>常见问题</h2>
            <p class="section-desc">找到您问题的答案，快速解决使用中的疑惑。</p>
          </div>

          <div class="faq-list">
            <details v-for="(faq, index) in faqs" :key="index" class="faq-item">
              <summary class="faq-question">
                <span class="faq-icon">Q</span>
                {{ faq.q }}
                <svg class="faq-arrow" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
                  <path d="M6 9l6 6 6-6" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
                </svg>
              </summary>
              <div class="faq-answer">
                <span class="faq-icon">A</span>
                {{ faq.a }}
              </div>
            </details>
          </div>
        </section>

        <section id="troubleshooting" class="help-section">
          <div class="section-header">
            <div class="section-badge">
              <svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
                <path d="M14.7 6.3a1 1 0 000 1.4l1.6 1.6a1 1 0 001.4 0l3.77-3.77a6 6 0 01-7.94 7.94l-6.91 6.91a2.12 2.12 0 01-3-3l6.91-6.91a6 6 0 017.94-7.94l-3.76 3.76z" stroke="currentColor" stroke-width="2"/>
              </svg>
              技术支持
            </div>
            <h2>故障排除</h2>
            <p class="section-desc">遇到问题？查看常见解决方案，快速恢复正常使用。</p>
          </div>

          <div class="troubleshoot-list">
            <div class="troubleshoot-item">
              <div class="troubleshoot-icon warning">
                <svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
                  <path d="M10.29 3.86L1.82 18a2 2 0 001.71 3h16.94a2 2 0 001.71-3L13.71 3.86a2 2 0 00-3.42 0z" stroke="currentColor" stroke-width="2"/>
                  <path d="M12 9v4M12 17h.01" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
                </svg>
              </div>
              <div class="troubleshoot-content">
                <h3>文件加载失败</h3>
                <p>确保文件格式正确（.nii.gz 或 .mha），且文件未损坏。尝试重新下载原始文件。</p>
              </div>
            </div>
            <div class="troubleshoot-item">
              <div class="troubleshoot-icon warning">
                <svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
                  <path d="M10.29 3.86L1.82 18a2 2 0 001.71 3h16.94a2 2 0 001.71-3L13.71 3.86a2 2 0 00-3.42 0z" stroke="currentColor" stroke-width="2"/>
                  <path d="M12 9v4M12 17h.01" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
                </svg>
              </div>
              <div class="troubleshoot-content">
                <h3>3D 渲染异常</h3>
                <p>检查浏览器是否支持 WebGL 2.0，更新显卡驱动，或尝试使用 Chrome/Firefox 最新版本。</p>
              </div>
            </div>
            <div class="troubleshoot-item">
              <div class="troubleshoot-icon success">
                <svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
                  <path d="M22 11.08V12a10 10 0 11-5.93-9.14" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
                  <path d="M22 4L12 14.01l-3-3" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
                </svg>
              </div>
              <div class="troubleshoot-content">
                <h3>联系技术支持</h3>
                <p>如果以上方案无法解决您的问题，请发送邮件至 2943832365@qq.com 获取专业帮助。</p>
              </div>
            </div>
          </div>
        </section>
      </main>
    </div>
  </div>
</template>

<style scoped>
.help-page {
  min-height: 100vh;
  background: var(--color-bg);
  font-family: var(--font-family);
  position: relative;
}

.help-header {
  position: sticky;
  top: 0;
  z-index: 100;
  display: flex;
  align-items: center;
  height: 56px;
  padding: 0 1rem;
  background: var(--color-bg-secondary);
  border-bottom: 1px solid var(--color-border);
  gap: 1rem;
  flex-shrink: 0;
}

.back-btn {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 36px;
  height: 36px;
  border: none;
  background: transparent;
  border-radius: var(--radius-md);
  color: var(--color-text-secondary);
  cursor: pointer;
  transition: all var(--transition-fast);
}

.back-btn:hover {
  background: var(--color-border-light);
  color: var(--color-primary);
}

.back-btn svg {
  width: 20px;
  height: 20px;
}

.header-title {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  font-weight: 600;
  color: var(--color-text);
  font-size: 1rem;
}

.header-logo {
  width: 28px;
  height: 28px;
  color: var(--color-primary);
}

.header-content {
  flex: 1;
}

.help-container {
  display: grid;
  grid-template-columns: 260px 1fr;
  min-height: calc(100vh - 73px);
  position: relative;
}

.help-sidebar {
  position: sticky;
  top: 73px;
  height: fit-content;
  padding: 2rem 1rem;
  background: transparent;
  border-right: 1px solid var(--color-border);
}

.sidebar-nav {
  display: flex;
  flex-direction: column;
  gap: 0.375rem;
}

.nav-item {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  padding: 0.75rem 1rem;
  background: transparent;
  border: none;
  border-radius: var(--radius-md);
  font-size: 0.9375rem;
  font-weight: 500;
  font-family: inherit;
  color: var(--color-text-secondary);
  text-align: left;
  cursor: pointer;
  transition: all var(--transition-normal);
}

.nav-item:hover {
  background: var(--color-primary-light);
  color: var(--color-primary);
}

.nav-item.active {
  background: var(--color-primary);
  color: white;
}

.nav-icon {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 28px;
  height: 28px;
  background: var(--color-primary-light);
  border-radius: var(--radius-sm);
  color: var(--color-primary);
  transition: all var(--transition-normal);
}

.nav-item.active .nav-icon {
  background: rgba(255, 255, 255, 0.2);
  color: white;
}

.nav-icon svg {
  width: 16px;
  height: 16px;
}

.help-content {
  min-width: 0;
  padding: 2.5rem 3rem;
  max-width: 900px;
}

.help-section {
  margin-bottom: 4rem;
  scroll-margin-top: 100px;
}

.section-header {
  margin-bottom: 2rem;
}

.section-badge {
  display: inline-flex;
  align-items: center;
  gap: 0.5rem;
  padding: 0.375rem 0.875rem;
  background: var(--color-primary-light);
  color: var(--color-primary);
  font-size: 0.75rem;
  font-weight: 600;
  border-radius: var(--radius-full);
  margin-bottom: 0.75rem;
}

.section-badge svg {
  width: 14px;
  height: 14px;
}

.help-section h2 {
  font-size: 1.875rem;
  font-weight: 700;
  color: var(--color-text);
  margin: 0 0 0.75rem;
  line-height: 1.2;
}

.section-desc {
  font-size: 1.0625rem;
  color: var(--color-text-secondary);
  line-height: 1.7;
  max-width: 600px;
}

.steps {
  display: flex;
  flex-direction: column;
  gap: 0;
  margin-top: 2rem;
}

.step {
  display: flex;
  gap: 1.5rem;
}

.step-marker {
  display: flex;
  flex-direction: column;
  align-items: center;
  flex-shrink: 0;
}

.step-num {
  width: 40px;
  height: 40px;
  background: var(--color-primary);
  color: white;
  border-radius: var(--radius-lg);
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 0.875rem;
  font-weight: 700;
  flex-shrink: 0;
}

.step-line {
  width: 2px;
  flex: 1;
  background: linear-gradient(to bottom, var(--color-primary), var(--color-border));
  margin-top: 0.5rem;
}

.step:last-child .step-line {
  display: none;
}

.step-content {
  padding-bottom: 2rem;
}

.step-content h3 {
  font-size: 1.125rem;
  font-weight: 600;
  color: var(--color-text);
  margin: 0 0 0.5rem;
}

.step-content p {
  font-size: 0.9375rem;
  color: var(--color-text-secondary);
  line-height: 1.6;
  margin: 0;
}

.features-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 1.25rem;
  margin-top: 2rem;
}

.feature-card {
  background: var(--color-bg-secondary);
  padding: 1.5rem;
  border-radius: var(--radius-xl);
  border: 1px solid var(--color-border);
  transition: all var(--transition-normal);
}

.feature-card:hover {
  transform: translateY(-4px);
  box-shadow: var(--shadow-lg);
  border-color: var(--color-primary);
}

.feature-icon {
  width: 44px;
  height: 44px;
  background: var(--color-primary-light);
  border-radius: var(--radius-lg);
  display: flex;
  align-items: center;
  justify-content: center;
  margin-bottom: 1rem;
}

.feature-icon svg {
  width: 22px;
  height: 22px;
  color: var(--color-primary);
}

.feature-card h3 {
  font-size: 1rem;
  font-weight: 600;
  color: var(--color-text);
  margin: 0 0 0.5rem;
}

.feature-card p {
  font-size: 0.875rem;
  color: var(--color-text-secondary);
  line-height: 1.6;
  margin: 0;
}

.faq-list {
  margin-top: 2rem;
}

.faq-item {
  background: var(--color-bg-secondary);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-lg);
  margin-bottom: 0.75rem;
  overflow: hidden;
  transition: all var(--transition-normal);
}

.faq-item:hover {
  border-color: var(--color-primary);
}

.faq-question {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  padding: 1rem 1.25rem;
  cursor: pointer;
  list-style: none;
  font-size: 1rem;
  font-weight: 500;
  color: var(--color-text);
}

.faq-question::-webkit-details-marker {
  display: none;
}

.faq-icon {
  width: 26px;
  height: 26px;
  background: var(--color-primary);
  color: white;
  border-radius: var(--radius-sm);
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 0.75rem;
  font-weight: 700;
  flex-shrink: 0;
}

.faq-arrow {
  width: 18px;
  height: 18px;
  color: var(--color-text-muted);
  margin-left: auto;
  transition: transform var(--transition-normal);
}

.faq-item[open] .faq-arrow {
  transform: rotate(180deg);
}

.faq-answer {
  display: flex;
  gap: 0.75rem;
  padding: 0 1.25rem 1.25rem;
  font-size: 0.9375rem;
  color: var(--color-text-secondary);
  line-height: 1.6;
}

.faq-answer .faq-icon {
  background: var(--color-primary-light);
  color: var(--color-primary);
}

.troubleshoot-list {
  margin-top: 2rem;
  display: flex;
  flex-direction: column;
  gap: 1rem;
}

.troubleshoot-item {
  display: flex;
  gap: 1rem;
  padding: 1.25rem;
  background: var(--color-bg-secondary);
  border-radius: var(--radius-xl);
  border: 1px solid var(--color-border);
}

.troubleshoot-icon {
  width: 44px;
  height: 44px;
  border-radius: var(--radius-lg);
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.troubleshoot-icon.warning {
  background: color-mix(in srgb, var(--color-warning) 15%, transparent);
  color: var(--color-warning);
}

.troubleshoot-icon.success {
  background: color-mix(in srgb, var(--color-success) 15%, transparent);
  color: var(--color-success);
}

.troubleshoot-icon svg {
  width: 22px;
  height: 22px;
}

.troubleshoot-content h3 {
  font-size: 1rem;
  font-weight: 600;
  color: var(--color-text);
  margin: 0 0 0.375rem;
}

.troubleshoot-content p {
  font-size: 0.9375rem;
  color: var(--color-text-secondary);
  line-height: 1.6;
  margin: 0;
}

.back-to-top {
  position: fixed;
  bottom: 2rem;
  right: 2rem;
  width: 44px;
  height: 44px;
  background: var(--color-primary);
  color: white;
  border: none;
  border-radius: var(--radius-lg);
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  box-shadow: var(--shadow-primary);
  transition: all var(--transition-normal);
  opacity: 0;
  visibility: hidden;
  transform: translateY(10px);
  z-index: 100;
}

.back-to-top.visible {
  opacity: 1;
  visibility: visible;
  transform: translateY(0);
}

.back-to-top:hover {
  background: var(--color-primary-hover);
  transform: translateY(-2px);
  box-shadow: 0 6px 20px rgba(8, 145, 178, 0.4);
}

.back-to-top svg {
  width: 22px;
  height: 22px;
}

@media (max-width: 900px) {
  .help-container {
    grid-template-columns: 1fr;
  }

  .help-sidebar {
    position: static;
    padding: 1rem;
    border-right: none;
    border-bottom: 1px solid var(--color-border);
  }

  .sidebar-nav {
    flex-direction: row;
    flex-wrap: wrap;
    gap: 0.5rem;
  }

  .nav-item {
    padding: 0.5rem 0.75rem;
    font-size: 0.8125rem;
  }

  .nav-icon {
    width: 24px;
    height: 24px;
  }

  .nav-icon svg {
    width: 14px;
    height: 14px;
  }

  .help-content {
    padding: 1.5rem;
  }

  .features-grid {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 640px) {
  .help-header {
    padding: 0.875rem 1rem;
    flex-wrap: wrap;
    gap: 1rem;
  }

  .help-section h2 {
    font-size: 1.5rem;
  }

  .back-to-top {
    bottom: 1rem;
    right: 1rem;
    width: 40px;
    height: 40px;
  }
}
</style>
