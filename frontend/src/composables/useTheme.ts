import { ref } from 'vue'

type Theme = 'light' | 'dark'

const STORAGE_KEY = 'theme'

function getInitialTheme(): Theme {
  try {
    const stored = localStorage.getItem(STORAGE_KEY)
    if (stored === 'dark' || stored === 'light') {
      return stored
    }
  } catch {
    // localStorage unavailable (e.g., private mode)
  }
  return 'light'
}

function saveTheme(value: Theme): void {
  try {
    localStorage.setItem(STORAGE_KEY, value)
  } catch {
    // localStorage unavailable
  }
}

// 单例模式 - 所有组件共享同一个 ref
const theme = ref<Theme>(getInitialTheme())

function toggleTheme() {
  theme.value = theme.value === 'light' ? 'dark' : 'light'
  saveTheme(theme.value)
}

export function useTheme() {
  return {
    theme,
    toggleTheme,
  }
}