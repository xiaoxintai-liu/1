<script setup lang="ts">
import { ref, onMounted, onBeforeUnmount, watch, nextTick } from 'vue'
import { Niivue } from '@niivue/niivue'

const DEFAULT_AZIMUTH = 120
const DEFAULT_ELEVATION = 10
const DEBOUNCE_DELAY = 50
const INIT_DELAY = 100

const props = defineProps<{
  file: File | null
  azimuth: number
  elevation: number
  sliceType: 'axial' | 'coronal' | 'sagittal' | 'render' | 'multiplanar'
  overlayOpacity: number
  showOverlay: boolean
  maskOnly: boolean
  darkBackground: boolean
  linearInterpolation: boolean
  colormap: string
  gamma: number
  colormapInvert: boolean
  showColorbar: boolean
  threshold: number
  crosshairColor: string
  crosshairWidth: number
}>()

const emit = defineEmits<{
  'loaded': []
  'error': [message: string]
  'location-change': [data: { mm: number[]; vox: number[]; string: string }]
}>()

const canvasRef = ref<HTMLCanvasElement | null>(null)
const canvasContainerRef = ref<HTMLDivElement | null>(null)
const isLoading = ref(false)
const isInitialized = ref(false)
let nv: InstanceType<typeof Niivue> | null = null
let debounceTimer: ReturnType<typeof setTimeout> | null = null
let rafId: number | null = null
let originalCalMax: number | null = null
let originalCalMin: number | null = null

// Batch drawScene calls via requestAnimationFrame to avoid blocking UI
function scheduleDraw() {
  if (rafId !== null) return // Already scheduled
  rafId = requestAnimationFrame(() => {
    rafId = null
    if (nv) nv.drawScene()
  })
}

function createNiivueConfig() {
  const isRenderMode = props.sliceType === 'render'
  return {
    isResizeCanvas: true,
    crosshairColor: [1, 0, 0, 0.8],
    textHeight: 0.08,
    isOrientCube: false,
    isColorbar: false,
    multiplanarEqualSize: true,
    multiplanarPadPixels: 4,
    multiplanarLayout: isRenderMode ? 1 : 3,
    multiplanarShowRender: isRenderMode ? 2 : 0,
    backColor: props.darkBackground ? [0, 0, 0, 1] : [1, 1, 1, 1],
    logLevel: 'error' as const,
    isRadiologicalConvention: false
  }
}

function handleLocationChange(data: { mm: number[]; vox: number[]; string: string }) {
  emit('location-change', {
    mm: data.mm,
    vox: data.vox,
    string: data.string
  })
}

async function initNiivue() {
  if (!canvasRef.value) return

  try {
    nv = new Niivue(createNiivueConfig())
    nv.setCornerOrientationText(true)
    nv.setInterpolation(props.linearInterpolation)
    await nv.attachToCanvas(canvasRef.value)
    nv.addEventListener('locationChange', (event) => {
      handleLocationChange(event.detail as { mm: number[]; vox: number[]; string: string })
    })
    applySliceType()
    nv.drawScene()
    isInitialized.value = true
  } catch (err) {
    console.error('Niivue initialization failed:', err)
    emit('error', 'Viewer initialization failed')
  }
}

function cleanupVolumes() {
  if (!nv) return
  while (nv.volumes.length > 0) {
    nv.removeVolumeByIndex(0)
  }
  nv.updateGLVolume()
}

async function loadFile(file: File) {
  if (!nv) {
    emit('error', 'Viewer not ready')
    return
  }

  if (isLoading.value) return

  isLoading.value = true

  try {
    cleanupVolumes()
    await nv.loadFromFile(file)
    applySliceType()
    nv.opts.multiplanarEqualSize = true
    // Apply display settings after file load
    if (nv.volumes.length > 0) {
      nv.setColormap(nv.volumes[0].id, props.colormap)
      nv.setGamma(props.gamma)
      nv.volumes[0].colormapInvert = props.colormapInvert
      nv.opts.isColorbar = false // Always hide built-in colorbar; parent renders DOM colorbar
      // 保存原始校准值，不修改它们
      const vol = nv.volumes[0]
      originalCalMin = vol.cal_min ?? 0
      originalCalMax = vol.cal_max ?? 1
      // 应用阈值（如果 threshold > 0）
      if (props.threshold > 0 && originalCalMax !== null) {
        vol.cal_min = props.threshold * originalCalMax
      }
      nv.updateGLVolume()
    } else {
      nv.drawScene()
    }
    nv.setRenderAzimuthElevation(props.azimuth, props.elevation)
    emit('loaded')
  } catch (err) {
    console.error('File load failed:', err)
    emit('error', `File load failed: ${err instanceof Error ? err.message : 'Unknown error'}`)
  } finally {
    isLoading.value = false
  }
}

function update3DView() {
  if (!nv) return
  nv.setRenderAzimuthElevation(props.azimuth, props.elevation)
}

function resetView() {
  if (!nv) return
  nv.setRenderAzimuthElevation(DEFAULT_AZIMUTH, DEFAULT_ELEVATION)
}

function applySliceType() {
  if (!nv) return

  const typeMap: Record<string, number> = {
    axial: nv.sliceTypeAxial,
    coronal: nv.sliceTypeCoronal,
    sagittal: nv.sliceTypeSagittal,
    render: nv.sliceTypeRender,
    multiplanar: nv.sliceTypeMultiplanar
  }

  const sliceTypeNum = typeMap[props.sliceType] ?? nv.sliceTypeMultiplanar
  nv.setSliceType(sliceTypeNum)

  if (props.sliceType === 'render') {
    nv.opts.multiplanarLayout = 1
    nv.opts.multiplanarShowRender = 2
  } else if (props.sliceType === 'multiplanar') {
    nv.opts.multiplanarLayout = 3
    nv.opts.multiplanarShowRender = 0
  } else {
    nv.opts.multiplanarLayout = 1
    nv.opts.multiplanarShowRender = 0
  }
}

function setSliceType() {
  if (!nv) return
  applySliceType()
  nv.drawScene()
}

function setRenderDirection(azimuth: number, elevation: number) {
  if (!nv) return
  nv.setRenderAzimuthElevation(azimuth, elevation)
}

function setOverlayOpacity(value: number) {
  if (!nv || nv.volumes.length < 2) return
  const opacity = value / 100
  nv.setOpacity(nv.volumes.length - 1, opacity)
  nv.drawScene()
}

watch(() => props.file, async (newFile) => {
  if (!isInitialized.value) {
    await nextTick()
    await new Promise(resolve => setTimeout(resolve, INIT_DELAY))
  }

  if (newFile && nv && !isLoading.value) {
    await loadFile(newFile)
  }
}, { immediate: true })

watch([() => props.azimuth, () => props.elevation], () => {
  if (debounceTimer) clearTimeout(debounceTimer)
  debounceTimer = setTimeout(() => {
    update3DView()
    debounceTimer = null
  }, DEBOUNCE_DELAY)
})

watch(() => props.sliceType, () => {
  if (!nv || nv.volumes.length === 0) return
  applySliceType()
  nv.drawScene()
})

watch(() => props.overlayOpacity, (val) => {
  if (!nv || nv.volumes.length < 2) return
  const opacity = val / 100
  nv.setOpacity(nv.volumes.length - 1, opacity)
  scheduleDraw()
})

watch(() => props.showOverlay, (show) => {
  if (!nv || nv.volumes.length < 2) return
  const lastIdx = nv.volumes.length - 1
  if (show) {
    nv.setOpacity(lastIdx, props.overlayOpacity / 100)
  } else {
    // 仅当 maskOnly=false 时才隐藏分割层
    // 如果 maskOnly=true，即使 showOverlay=false 也要显示 mask
    if (!props.maskOnly) {
      nv.setOpacity(lastIdx, 0)
    }
  }
  scheduleDraw()
})

watch(() => props.maskOnly, (maskOnly) => {
  if (!nv || nv.volumes.length < 2) return
  const lastIdx = nv.volumes.length - 1
  // maskOnly=true: 隐藏原始图像，强制显示分割层
  // maskOnly=false: 恢复原始图像，分割层由 showOverlay 控制
  if (maskOnly) {
    nv.setOpacity(0, 0)
    nv.setOpacity(lastIdx, props.overlayOpacity / 100)
  } else {
    nv.setOpacity(0, 1)
    // 恢复分割层状态：如果 showOverlay=false 则隐藏
    if (!props.showOverlay) {
      nv.setOpacity(lastIdx, 0)
    } else {
      nv.setOpacity(lastIdx, props.overlayOpacity / 100)
    }
  }
  scheduleDraw()
})

watch(() => props.darkBackground, (dark) => {
  if (!nv) return
  nv.opts.backColor = dark ? [0, 0, 0, 1] : [1, 1, 1, 1]
  nv.drawScene()
})

watch(() => props.linearInterpolation, (linear) => {
  if (!nv) return
  nv.setInterpolation(linear)
})

watch(() => props.colormap, (cmap) => {
  if (!nv || nv.volumes.length === 0) return
  nv.setColormap(nv.volumes[0].id, cmap)
  scheduleDraw()
})

watch(() => props.gamma, (g) => {
  if (!nv) return
  nv.setGamma(g)
})

watch(() => props.colormapInvert, (invert) => {
  if (!nv || nv.volumes.length === 0) return
  nv.volumes[0].colormapInvert = invert
  nv.updateGLVolume()
})

watch(() => props.showColorbar, () => {
  // Parent handles DOM colorbar toggle; no action needed in Niivue
})

watch(() => props.threshold, (thresh) => {
  if (!nv || nv.volumes.length === 0 || originalCalMax === null || originalCalMin === null) return
  const vol = nv.volumes[0]
  
  if (thresh === 0) {
    vol.cal_min = originalCalMin
  } else {
    vol.cal_min = thresh * originalCalMax
  }
  vol.cal_max = originalCalMax
  
  nv.updateGLVolume()
})

watch(() => props.crosshairColor, (color) => {
  if (!nv) return
  const r = parseInt(color.slice(1, 3), 16) / 255
  const g = parseInt(color.slice(3, 5), 16) / 255
  const b = parseInt(color.slice(5, 7), 16) / 255
  nv.setCrosshairColor([r, g, b, 1])
})

watch(() => props.crosshairWidth, (width) => {
  if (!nv) return
  nv.setCrosshairWidth(width)
})

async function loadResult(file: File) {
  if (!nv) {
    emit('error', 'Viewer not ready')
    return
  }

  isLoading.value = true

  try {
    const originalVolumeCount = nv.volumes.length
    await nv.loadFromFile(file)

    if (nv.volumes.length > originalVolumeCount) {
      const resultVolumeIndex = nv.volumes.length - 1
      const loadedVolume = nv.volumes[resultVolumeIndex]
      const opacity = props.overlayOpacity / 100

      nv.setOpacity(resultVolumeIndex, opacity)

      console.log('Result volume loaded:', {
        name: loadedVolume.name,
        shape: loadedVolume.dims,
        colorMap: 'labels',
        opacity: opacity,
        totalVolumes: nv.volumes.length,
        originalVolumeCount: originalVolumeCount
      })

      if (nv.volumes.length > 1) {
        if (props.maskOnly) {
          nv.setOpacity(0, 0)
        }
        console.log('Overlay mode: original image + segmentation')
      }
    }

    applySliceType()
    nv.opts.multiplanarEqualSize = true

    await nextTick()
    nv.drawScene()
    emit('loaded')
  } catch (err) {
    console.error('Result load failed:', err)
    emit('error', `加载分割结果失败: ${err instanceof Error ? err.message : 'Unknown error'}`)
  } finally {
    isLoading.value = false
  }
}

defineExpose({ 
  resetView, 
  loadResult, 
  loadFile, 
  setSliceType,
  setRenderDirection,
  setOverlayOpacity,
  resetOverlay,
  addSphereMarker,
  clearMarkers
})

/**
 * Remove segmentation overlay volumes, keeping only the original image.
 */
function resetOverlay() {
  if (!nv || nv.volumes.length <= 1) return
  // Remove all volumes except the first (original image)
  while (nv.volumes.length > 1) {
    nv.removeVolumeByIndex(nv.volumes.length - 1)
  }
  nv.drawScene()
}

function addSphereMarker(position: number[], color: number[] = [1, 0, 0], radius: number = 3) {
  if (!nv) return
  nv.addSphere(position, color, radius)
  nv.drawScene()
}

function clearMarkers() {
  if (!nv) return
  if (nv.scene?.children) {
    nv.scene.children = nv.scene.children.filter((child: any) => child.type !== 'Sphere')
  }
  nv.drawScene()
}

onMounted(async () => {
  await initNiivue()
})

onBeforeUnmount(() => {
  if (debounceTimer) {
    clearTimeout(debounceTimer)
    debounceTimer = null
  }
  if (rafId !== null) {
    cancelAnimationFrame(rafId)
    rafId = null
  }

  if (nv) {
    try {
      cleanupVolumes()
      nv.cleanup()
    } catch (e) {
      console.warn('Cleanup failed:', e)
    }
    nv = null
  }
  isInitialized.value = false
})
</script>

<template>
  <div class="canvas-container" ref="canvasContainerRef">
    <canvas ref="canvasRef"></canvas>
    <div v-if="isLoading" class="loading-overlay">
      <div class="loading-spinner"></div>
      <span>Loading...</span>
    </div>
  </div>
</template>

<style scoped>
.canvas-container {
  width: 100%;
  height: 100%;
  position: relative;
  background: var(--color-bg);
}

.canvas-container canvas {
  width: 100% !important;
  height: 100% !important;
  display: block;
}

.loading-overlay {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(248, 250, 252, 0.9);
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 1rem;
  color: var(--color-text-secondary);
  font-size: 0.875rem;
}

.loading-spinner {
  width: 36px;
  height: 36px;
  border: 3px solid var(--color-border);
  border-top-color: var(--color-primary);
  border-radius: 50%;
  animation: spin 0.8s linear infinite;
}

@keyframes spin {
  to {
    transform: rotate(360deg);
  }
}
</style>
