<script setup lang="ts">
import { ref, computed, onMounted, onBeforeUnmount, nextTick } from 'vue'
import { useRouter } from 'vue-router'
import NiiViewer from '../components/NiiViewer.vue'

const STORAGE_KEY = 'dentvision_file_history'
const MAX_FILES = 3
const DEFAULT_AZIMUTH = 120
const DEFAULT_ELEVATION = 10

const API_BASE_URL = 'http://localhost:30736/api'

interface FileRecord {
  name: string
  lastModified: number
  file: File | null
}

interface PatientRecord {
  id: number
  name: string
  age: string
  gender: string
  segmentResult: string
  implantResult: string
  diagnosis: string
  remarks: string
  segmentImage: string
  implantImage: string
}

interface SearchResult {
  id: number
  name: string
  age: string
  gender: string
}

const router = useRouter()
const selectedFile = ref<File | null>(null)
const azimuth = ref(DEFAULT_AZIMUTH)
const elevation = ref(DEFAULT_ELEVATION)
const sliceType = ref<'axial' | 'coronal' | 'sagittal' | 'render' | 'multiplanar'>('multiplanar')
const viewerRef = ref<InstanceType<typeof NiiViewer> | null>(null)
const dropdownToggleRef = ref<HTMLButtonElement | null>(null)
const dropdownMenuStyle = ref({ top: '0px', left: '0px' })
const headerFileInputRef = ref<HTMLInputElement | null>(null)
const fileList = ref<FileRecord[]>([])

// 折叠状态
const collapsedSections = ref<Set<string>>(new Set())

// 切换折叠
function toggleSection(section: string) {
  if (collapsedSections.value.has(section)) {
    collapsedSections.value.delete(section)
  } else {
    collapsedSections.value.add(section)
  }
}

function isCollapsed(section: string): boolean {
  return collapsedSections.value.has(section)
}

// 卡片拖拽排序状态
const draggedCard = ref<string | null>(null)
const dragOverCard = ref<string | null>(null)
const cardOrder = ref<string[]>(['segment', 'planning', 'patient'])

function handleDragStart(e: DragEvent, cardId: string) {
  draggedCard.value = cardId
  if (e.dataTransfer) {
    e.dataTransfer.effectAllowed = 'move'
    e.dataTransfer.setData('text/plain', cardId)
  }
}

function handleDragOver(e: DragEvent, cardId: string) {
  e.preventDefault()
  if (draggedCard.value && draggedCard.value !== cardId) {
    dragOverCard.value = cardId
  }
}

function handleDragLeave() {
  dragOverCard.value = null
}

function handleDrop(e: DragEvent, targetCardId: string) {
  e.preventDefault()
  if (!draggedCard.value || draggedCard.value === targetCardId) return

  const newOrder = [...cardOrder.value]
  const dragIndex = newOrder.indexOf(draggedCard.value)
  const targetIndex = newOrder.indexOf(targetCardId)

  if (dragIndex !== -1 && targetIndex !== -1) {
    newOrder.splice(dragIndex, 1)
    newOrder.splice(targetIndex, 0, draggedCard.value)
    cardOrder.value = newOrder
  }

  draggedCard.value = null
  dragOverCard.value = null
}

function handleDragEnd() {
  draggedCard.value = null
  dragOverCard.value = null
}

// 新增状态
const overlayOpacity = ref(70)
const showOverlay = ref(true) // 控制分割遮罩是否显示
const maskOnly = ref(false) // 仅显示分割 mask，隐藏原始图像
const darkBackground = ref(true)
const linearInterpolation = ref(true)
const currentLocation = ref('')

// Display settings (colormap, gamma, etc.)
const colormap = ref('gray')
const gamma = ref(1.0)
const gammaDisplay = ref(1.0)
const colormapInvert = ref(false)
const showColorbar = ref(true)
const threshold = ref(0)
const thresholdDisplay = ref(0)
const showDisplayPanel = ref(true)

// Crosshair settings
const crosshairColor = ref('#ff0000')
const crosshairWidth = ref(1)

function onGammaInput(val: number) {
  gammaDisplay.value = val
}

function onGammaChange(val: number) {
  gamma.value = val
}

function onThresholdInput(val: number) {
  thresholdDisplay.value = val
}

function onThresholdChange(val: number) {
  threshold.value = val
}

const showPatientForm = ref(false)
const patientForm = ref({
  name: '',
  age: '',
  gender: '',
  segmentResult: '',
  implantResult: '',
  diagnosis: '',
  remarks: '',
  segmentImage: '',
  implantImage: ''
})

const showSearchDialog = ref(false)
const searchKeyword = ref('')
const showSearchResult = ref(false)
const searchResults = ref<SearchResult[]>([])
const selectedPatient = ref<PatientRecord | null>(null)
const showExportDialog = ref(false)
const exportFormat = ref('pdf')

const isSegmenting = ref(false)
const segmentProgress = ref(0)
const segmentMessage = ref('')
const hasSegmentationResult = ref(false)
const currentTaskId = ref<string | null>(null)
const segmentationOutputFile = ref<string | null>(null) // Server-side path for implant planning

// Chat Dialog State
interface ChatMessage {
  id: number
  role: 'user' | 'assistant'
  content: string
  timestamp: number
}

const showChatDialog = ref(false)
const chatMessages = ref<ChatMessage[]>([])
const chatInput = ref('')
const isChatLoading = ref(false)
let chatIdCounter = 0

// Implant Planning State
interface ImplantData {
  vertical_entry: number[]
  angled_entry: number[]
  final_point: number[]
  implant_direction: number[]
  mushroom_point: number[]
  issues: string[]
}

interface ImplantPlanResponse {
  success: boolean
  message: string
  data: ImplantData | null
  output_file: string | null
  implant_nii_file: string | null
}

const showImplantDialog = ref(false)
const implantSource = ref<'segmentation' | 'upload'>('segmentation')
const implantLabelFile = ref<File | null>(null)
const implantLabelTaskId = ref<string | null>(null)
const implantSide = ref<'left' | 'right'>('left')
const isImplantPlanning = ref(false)
const implantResult = ref<ImplantPlanResponse | null>(null)
const implantResultCollapsed = ref(false)
const implantDropdownOpen = ref(false)
const showImplantDetailModal = ref(false)

// Draggable window state
const chatPosition = ref({ x: 0, y: 0 })
const isDragging = ref(false)
const dragOffset = ref({ x: 0, y: 0 })
const chatMessagesRef = ref<HTMLElement | null>(null)

// Chat Functions
function openChatDialog() {
  showChatDialog.value = true
  // Center the dialog on first open
  if (chatPosition.value.x === 0 && chatPosition.value.y === 0) {
    chatPosition.value = {
      x: Math.max(100, (window.innerWidth - 480) / 2),
      y: Math.max(60, (window.innerHeight - 560) / 2)
    }
  }
  // Auto-scroll after render
  setTimeout(() => scrollToBottom(), 100)
}

function closeChatDialog() {
  showChatDialog.value = false
}

function clearChatHistory() {
  chatMessages.value = []
}

// Segmentation status helpers
const segmentStatusClass = computed(() => {
  if (isSegmenting.value) return 'running'
  if (hasSegmentationResult.value) return 'complete'
  return 'idle'
})

const segmentStatusLabel = computed(() => {
  if (isSegmenting.value) return '正在分割...'
  if (hasSegmentationResult.value) return '分割完成'
  if (!selectedFile.value) return '请先上传文件'
  return '待开始'
})

// Colorbar gradient based on current colormap
const colorbarGradient = computed(() => {
  const gradients: Record<string, string> = {
    gray: 'linear-gradient(to right, #000 0%, #fff 100%)',
    warm: 'linear-gradient(to right, #000 0%, #300 15%, #a30 30%, #f93 50%, #ffc 75%, #fff 100%)',
    cool: 'linear-gradient(to right, #000 0%, #003 15%, #069 30%, #0cf 50%, #cff 75%, #fff 100%)',
    viridis: 'linear-gradient(to right, #440154 0%, #3b528b 20%, #21908c 40%, #5dc863 60%, #aadc32 80%, #fde725 100%)',
    plasma: 'linear-gradient(to right, #0d0887 0%, #6a00a8 20%, #b12a90 40%, #e16462 60%, #fca636 80%, #f0f921 100%)',
    inferno: 'linear-gradient(to right, #000004 0%, #3b0f70 20%, #8c2981 40%, #de4968 60%, #fca636 80%, #fcffa4 100%)',
    hot: 'linear-gradient(to right, #000 0%, #900 25%, #f80 50%, #ff0 75%, #fff 100%)',
    bone: 'linear-gradient(to right, #000 0%, #236 25%, #8ac 50%, #cde 75%, #fff 100%)',
    batlow: 'linear-gradient(to right, #410964 0%, #6a3590 15%, #9c6a9e 30%, #d4a59a 50%, #f5d8a8 70%, #fff5c6 100%)',
    cubehelix: 'linear-gradient(to right, #000 0%, #303 15%, #036 30%, #069 45%, #0c6 60%, #6c3 75%, #cc0 90%, #fff 100%)',
  }
  return { background: gradients[colormap.value] || gradients.gray }
})

// Drag handlers
function startDrag(e: MouseEvent) {
  isDragging.value = true
  const rect = (e.target as HTMLElement).closest('.chat-float-window')?.getBoundingClientRect()
  if (rect) {
    dragOffset.value = {
      x: e.clientX - rect.left,
      y: e.clientY - rect.top
    }
  }
  document.addEventListener('mousemove', onDrag)
  document.addEventListener('mouseup', stopDrag)
  e.preventDefault()
}

function onDrag(e: MouseEvent) {
  if (!isDragging.value) return
  chatPosition.value = {
    x: e.clientX - dragOffset.value.x,
    y: e.clientY - dragOffset.value.y
  }
}

function stopDrag() {
  isDragging.value = false
  document.removeEventListener('mousemove', onDrag)
  document.removeEventListener('mouseup', stopDrag)
}

async function sendChatMessage() {
  const content = chatInput.value.trim()
  if (!content || isChatLoading.value) return

  // Add user message
  chatMessages.value.push({
    id: ++chatIdCounter,
    role: 'user',
    content,
    timestamp: Date.now()
  })
  chatInput.value = ''
  isChatLoading.value = true

  try {
    const response = await fetch(`${API_BASE_URL}/chat`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ message: content })
    })

    if (!response.ok) {
      const errorData = await response.json().catch(() => ({}))
      throw new Error(errorData.detail || `请求失败 (${response.status})`)
    }

    const data = await response.json()
    chatMessages.value.push({
      id: ++chatIdCounter,
      role: 'assistant',
      content: data.reply,
      timestamp: Date.now()
    })
  } catch (error) {
    chatMessages.value.push({
      id: ++chatIdCounter,
      role: 'assistant',
      content: `抱歉，出现错误：${(error as Error).message}`,
      timestamp: Date.now()
    })
  } finally {
    isChatLoading.value = false
  }
}

function handleChatKeydown(e: KeyboardEvent) {
  if (e.key === 'Enter' && !e.shiftKey) {
    e.preventDefault()
    sendChatMessage()
  }
}

function scrollToBottom() {
  setTimeout(() => {
    if (chatMessagesRef.value) {
      chatMessagesRef.value.scrollTop = chatMessagesRef.value.scrollHeight
    }
  }, 50)
}

// 格式化时间显示
function formatMessageTime(timestamp: number): string {
  const date = new Date(timestamp)
  const hours = date.getHours().toString().padStart(2, '0')
  const minutes = date.getMinutes().toString().padStart(2, '0')
  return `${hours}:${minutes}`
}

// 切片类型选项
const sliceTypes = [
  { value: 'axial' as const, label: '轴向' },
  { value: 'coronal' as const, label: '冠状' },
  { value: 'sagittal' as const, label: '矢状' },
  { value: 'render' as const, label: '3D渲染' },
  { value: 'multiplanar' as const, label: '多平面' },
]

// 3D方向预设
const directionPresets = [
  { label: '左', az: 90, el: 0 },
  { label: '右', az: 270, el: 0 },
  { label: '前', az: 180, el: 0 },
  { label: '后', az: 0, el: 0 },
  { label: '上', az: 0, el: 90 },
  { label: '下', az: 180, el: -90 },
]

const mockPatients: PatientRecord[] = [
  { id: 1, name: '张三', age: '21', gender: '男', segmentResult: '牙齿分割完成', implantResult: '种植钉位置确定', diagnosis: '建议种植', remarks: '首次就诊', segmentImage: '', implantImage: '' },
  { id: 2, name: '张三', age: '45', gender: '男', segmentResult: '牙周炎分割', implantResult: '上颌植入', diagnosis: '牙周治疗', remarks: '复诊', segmentImage: '', implantImage: '' },
  { id: 3, name: '李四', age: '30', gender: '女', segmentResult: '正常', implantResult: '无需种植', diagnosis: '定期检查', remarks: '常规检查', segmentImage: '', implantImage: '' },
]

onMounted(() => {
  const saved = localStorage.getItem(STORAGE_KEY)
  if (saved) {
    try {
      const parsed = JSON.parse(saved) as { name: string; lastModified: number }[]
      fileList.value = parsed.map(item => ({
        name: item.name,
        lastModified: item.lastModified,
        file: null
      }))
    } catch (e) {
      console.error('Failed to load file history:', e)
    }
  }
  
  window.addEventListener('click', handleClickOutside)
})

onBeforeUnmount(() => {
  window.removeEventListener('click', handleClickOutside)
})

function handleClickOutside(e: MouseEvent) {
  const target = e.target as HTMLElement
  if (!target.closest('.implant-dropdown') && !target.closest('.dropdown-menu') && implantDropdownOpen.value) {
    implantDropdownOpen.value = false
  }
}

function toggleImplantDropdown() {
  implantDropdownOpen.value = !implantDropdownOpen.value
}

function saveToStorage() {
  const data = fileList.value.map(f => ({
    name: f.name,
    lastModified: f.lastModified
  }))
  localStorage.setItem(STORAGE_KEY, JSON.stringify(data))
}

function addToFileList(file: File) {
  fileList.value = fileList.value.filter(f => f.name !== file.name)
  fileList.value.unshift({
    name: file.name,
    lastModified: file.lastModified,
    file: file
  })
  if (fileList.value.length > MAX_FILES) {
    fileList.value = fileList.value.slice(0, MAX_FILES)
  }
  saveToStorage()
}

function removeFromFileList(index: number) {
  const removedFile = fileList.value[index]
  if (removedFile && selectedFile.value && removedFile.name === selectedFile.value.name) {
    selectedFile.value = null
    resetSegmentationState()
  }
  fileList.value.splice(index, 1)
  saveToStorage()
}

function selectFromHistory(index: number) {
  const record = fileList.value[index]
  if (record.file) {
    // Reset segmentation state when switching files
    resetSegmentationState()
    selectedFile.value = record.file
    sliceType.value = 'multiplanar'
  } else {
    alert(`文件 "${record.name}" 需要重新选择，请使用上传功能`)
  }
}

function switchToFile(index: number) {
  selectFromHistory(index)
}

function handleFileSelected(file: File) {
  resetSegmentationState()
  selectedFile.value = file
  sliceType.value = 'multiplanar'
  addToFileList(file)
}

function triggerHeaderUpload() {
  headerFileInputRef.value?.click()
}

function onHeaderFileInput(event: Event) {
  const target = event.target as HTMLInputElement
  const file = target.files?.[0]
  if (file) {
    handleFileSelected(file)
    target.value = ''
  }
}

function handleAzimuthChange(value: number) {
  azimuth.value = value
}

function handleElevationChange(value: number) {
  elevation.value = value
}

function handleResetView() {
  azimuth.value = DEFAULT_AZIMUTH
  elevation.value = DEFAULT_ELEVATION
  viewerRef.value?.resetView()
}

function handleViewerLoaded() {
  console.log('Image loaded successfully')
}

function handleViewerError(message: string) {
  console.error('Viewer error:', message)
  alert(message)
}

function goHome() {
  router.push('/')
}

function handleSliceTypeChange(type: 'axial' | 'coronal' | 'sagittal' | 'render' | 'multiplanar') {
  sliceType.value = type
}

function handleDirectionPreset(az: number, el: number) {
  azimuth.value = az
  elevation.value = el
  viewerRef.value?.setRenderDirection(az, el)
}

function handleOpacityChange(value: number) {
  overlayOpacity.value = value
}

function handleLocationChange(data: { string: string }) {
  currentLocation.value = data.string
}

async function handleSegment() {
  if (!selectedFile.value || isSegmenting.value) {
    return
  }

  isSegmenting.value = true
  segmentProgress.value = 0
  segmentMessage.value = '正在上传图像...'

  try {
    const formData = new FormData()
    formData.append('file', selectedFile.value)

    const uploadResponse = await fetch(`${API_BASE_URL}/predict`, {
      method: 'POST',
      body: formData
    })

    if (!uploadResponse.ok) {
      throw new Error('上传失败')
    }

    const { task_id } = await uploadResponse.json()
    segmentMessage.value = '图像上传完成，正在推理...'

    const eventSource = new EventSource(`${API_BASE_URL}/progress/${task_id}`)

    eventSource.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data)

        if (data.heartbeat) {
          return
        }

        if (data.error) {
          console.error('Server error:', data.error)
          return
        }

        segmentProgress.value = data.progress || 0
        segmentMessage.value = data.message || ''

        // Capture output_file path for implant planning
        if (data.output_file) {
          segmentationOutputFile.value = data.output_file
        }

        if (data.stage === 'complete') {
          eventSource.close()
          segmentMessage.value = '分割完成，正在加载结果...'
          downloadAndLoadResult(task_id)
        } else if (data.stage === 'error') {
          eventSource.close()
          isSegmenting.value = false
          alert(`分割出错: ${data.message || 'Unknown error'}`)
        }
      } catch (err) {
        console.error('Failed to parse SSE message:', err)
      }
    }

    eventSource.onerror = (err) => {
      console.error('SSE错误:', err)
      eventSource.close()
      isSegmenting.value = false
      alert('连接中断，请重试')
    }

  } catch (error) {
    console.error('分割失败:', error)
    isSegmenting.value = false
    alert(`分割失败: ${(error as Error).message}`)
  }
}

/**
 * Reset all segmentation-related state to initial values.
 * Called when the user closes the current file.
 */
 function resetSegmentationState() {
  isSegmenting.value = false
  segmentProgress.value = 0
  segmentMessage.value = ''
  hasSegmentationResult.value = false
  currentTaskId.value = null
  segmentationOutputFile.value = null
  showOverlay.value = true
  maskOnly.value = false
  overlayOpacity.value = 70
  implantResult.value = null
  // Reset NiiViewer overlay state
  if (viewerRef.value) {
    viewerRef.value.resetOverlay()
  }
}

async function downloadAndLoadResult(taskId: string) {
  try {
    const response = await fetch(`${API_BASE_URL}/result/${taskId}`)
    if (!response.ok) {
      throw new Error('下载结果失败')
    }

    const blob = await response.blob()
    const resultFile = new File([blob], `segmentation_${taskId}.nii.gz`, {
      type: 'application/gzip'
    })

    if (viewerRef.value) {
      await viewerRef.value.loadResult(resultFile)
    }

    hasSegmentationResult.value = true
    currentTaskId.value = taskId
    segmentMessage.value = '分割完成！'
    isSegmenting.value = false

  } catch (error) {
    console.error('加载结果失败:', error)
    isSegmenting.value = false
    alert(`加载结果失败: ${(error as Error).message}`)
  }
}

async function handleDownloadResult() {
  if (!hasSegmentationResult.value || !currentTaskId.value) {
    alert('未分割')
    return
  }

  try {
    const response = await fetch(`${API_BASE_URL}/result/${currentTaskId.value}`)
    if (!response.ok) {
      throw new Error('下载结果失败')
    }

    const blob = await response.blob()
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `segmentation_${currentTaskId.value}.nii.gz`
    document.body.appendChild(a)
    a.click()
    document.body.removeChild(a)
    URL.revokeObjectURL(url)

  } catch (error) {
    console.error('下载失败:', error)
    alert(`下载失败: ${(error as Error).message}`)
  }
}

async function handleImplant() {
  showImplantDialog.value = true
  implantSource.value = 'segmentation'
  implantLabelFile.value = null
}

function handleImplantFileSelect(event: Event) {
  const input = event.target as HTMLInputElement
  if (input.files && input.files.length > 0) {
    implantLabelFile.value = input.files[0]
  }
}

// 删除未使用的函数
// async function handleUploadSegmentationForImplant(event: Event) { ... }

// function clearImplantMarkers() { ... }

async function uploadImplantLabelFile(): Promise<string> {
  if (!implantLabelFile.value) return ''
  
  const formData = new FormData()
  formData.append('file', implantLabelFile.value)
  
  const response = await fetch(`${API_BASE_URL}/implant/upload`, {
    method: 'POST',
    body: formData
  })
  
  if (!response.ok) {
    throw new Error('文件上传失败')
  }
  
  const data = await response.json()
  implantLabelTaskId.value = data.task_id
  
  selectedFile.value = implantLabelFile.value
  await nextTick()
  if (viewerRef.value) {
    await viewerRef.value.loadFile(implantLabelFile.value)
  }
  
  return data.label_file
}

async function startImplantPlanning() {
  let labelFile = ''
  
  if (implantSource.value === 'segmentation') {
    if (!segmentationOutputFile.value) return
    labelFile = segmentationOutputFile.value
  } else {
    if (!implantLabelFile.value) return
    labelFile = await uploadImplantLabelFile()
  }

  isImplantPlanning.value = true
  implantResult.value = null

  try {
    const response = await fetch(`${API_BASE_URL}/implant/plan`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        label_file: labelFile,
        side: implantSide.value,
        task_id: implantLabelTaskId.value || currentTaskId.value || implantSide.value
      })
    })

    const data = await response.json()

    if (!response.ok) {
      throw new Error(data.detail || `请求失败 (${response.status})`)
    }

    implantResult.value = data
    
    if (data.success) {
      setTimeout(() => {
        closeImplantDialog()
        showImplantOverlay()
      }, 3000)
    }
  } catch (error) {
    implantResult.value = {
      success: false,
      message: `规划失败: ${(error as Error).message}`,
      data: null,
      output_file: null,
      implant_nii_file: null
    }
  } finally {
    isImplantPlanning.value = false
  }
}

async function downloadImplantResult() {
  if (!implantResult.value) {
    alert('没有种植钉规划结果')
    return
  }

  const niiFile = implantResult.value.implant_nii_file
  if (!niiFile) {
    alert('没有NII文件')
    return
  }

  // 从完整路径提取文件名，如 /zhujie/.../implant_plan_ce5b8748.nii.gz -> ce5b8748
  const filename = niiFile.split('/').pop()?.replace('implant_plan_', '').replace('.nii.gz', '') || niiFile
  const fileUrl = `${API_BASE_URL}/implant/download?task_id=${filename}&type=nii`
  console.log('Download URL:', fileUrl)

  try {
    const response = await fetch(fileUrl)
    if (!response.ok) throw new Error('Download failed')

    const blob = await response.blob()
    const link = document.createElement('a')
    link.href = window.URL.createObjectURL(blob)
    link.download = 'implant_plan.nii.gz'
    link.click()
    window.URL.revokeObjectURL(link.href)
  } catch (error) {
    console.error('Download failed:', error)
    alert('下载失败: ' + (error as Error).message)
  }
}

async function showImplantOverlay() {
  console.log('showImplantOverlay called', { 
    implantResult: implantResult.value, 
    viewerRef: !!viewerRef.value
  })
  
  if (!implantResult.value) {
    alert('没有种植钉规划结果')
    return
  }
  
  if (!viewerRef.value) {
    alert('Viewer 未就绪')
    return
  }

  const niiFile = implantResult.value.implant_nii_file
  if (!niiFile) {
    alert('没有NII文件')
    return
  }

  // 从完整路径提取文件名
  const filename = niiFile.split('/').pop()?.replace('implant_plan_', '').replace('.nii.gz', '') || niiFile
  const fileUrl = `${API_BASE_URL}/implant/download?task_id=${filename}&type=nii`
  console.log('URL:', fileUrl)

  try {
    const response = await fetch(fileUrl)
    if (!response.ok) throw new Error('Failed to load implant file')

    const blob = await response.blob()
    const file = new File([blob], 'implant.nii.gz', { type: 'application/gzip' })

    await viewerRef.value.loadResult(file)
  } catch (error) {
    console.error('Failed to show implant overlay:', error)
    alert('显示种植钉失败: ' + (error as Error).message)
  }
}

function handleShowImplantOverlay() {
  implantDropdownOpen.value = false
  showImplantOverlay()
}

function handleDownloadImplantResult() {
  implantDropdownOpen.value = false
  downloadImplantResult()
}

function highlightImplantPoint(pointType: 'vertical' | 'angled' | 'final' | 'mushroom') {
  if (!implantResult.value?.data || !viewerRef.value) return
  
  const data = implantResult.value.data
  let position: number[] | null = null
  
  switch (pointType) {
    case 'vertical':
      position = data.vertical_entry
      break
    case 'angled':
      position = data.angled_entry
      break
    case 'final':
      position = data.final_point
      break
    case 'mushroom':
      position = data.mushroom_point
      break
  }
  
  if (position) {
    viewerRef.value.clearMarkers()
    viewerRef.value.addSphereMarker(position, [1, 0, 0], 3)
  }
}

// 删除未使用的函数
// function clearImplantMarkers() { ... }

function closeImplantDialog() {
  showImplantDialog.value = false
}

function handleNewPatient() {
  showPatientForm.value = true
}

function closePatientForm() {
  showPatientForm.value = false
  patientForm.value = {
    name: '',
    age: '',
    gender: '',
    segmentResult: '',
    implantResult: '',
    diagnosis: '',
    remarks: '',
    segmentImage: '',
    implantImage: ''
  }
}

function handleSearchPatient() {
  showSearchDialog.value = true
  searchKeyword.value = ''
}

function closeSearchDialog() {
  showSearchDialog.value = false
  searchKeyword.value = ''
}

function confirmSearch() {
  if (searchKeyword.value.trim()) {
    const keyword = searchKeyword.value.trim()
    searchResults.value = mockPatients.filter(p => p.name.includes(keyword))
    showSearchDialog.value = false
    showSearchResult.value = true
  }
}

function closeSearchResult() {
  showSearchResult.value = false
  searchResults.value = []
  selectedPatient.value = null
}

function selectPatient(patient: SearchResult) {
  const fullPatient = mockPatients.find(p => p.id === patient.id)
  if (fullPatient) {
    selectedPatient.value = fullPatient
  }
}

function handleSegmentImageUpload(event: Event) {
  const input = event.target as HTMLInputElement
  if (input.files && input.files[0]) {
    const reader = new FileReader()
    reader.onload = (e) => {
      patientForm.value.segmentImage = e.target?.result as string
    }
    reader.readAsDataURL(input.files[0])
  }
}

function handleImplantImageUpload(event: Event) {
  const input = event.target as HTMLInputElement
  if (input.files && input.files[0]) {
    const reader = new FileReader()
    reader.onload = (e) => {
      patientForm.value.implantImage = e.target?.result as string
    }
    reader.readAsDataURL(input.files[0])
  }
}

function savePatientForm() {
  if (!patientForm.value.name.trim()) {
    alert('请输入病人姓名')
    return
  }
  if (!patientForm.value.age) {
    alert('请输入年龄')
    return
  }
  if (!patientForm.value.gender) {
    alert('请选择性别')
    return
  }
  if (!patientForm.value.segmentResult.trim() && !patientForm.value.segmentImage) {
    alert('请输入分割结果或上传分割图像')
    return
  }
  if (!patientForm.value.implantResult.trim() && !patientForm.value.implantImage) {
    alert('请输入种植钉植入结果或上传种植钉图像')
    return
  }
  if (!patientForm.value.diagnosis.trim()) {
    alert('请输入诊断建议')
    return
  }
  mockPatients.push({
    id: Date.now(),
    name: patientForm.value.name,
    age: patientForm.value.age,
    gender: patientForm.value.gender,
    segmentResult: patientForm.value.segmentResult,
    implantResult: patientForm.value.implantResult,
    diagnosis: patientForm.value.diagnosis,
    remarks: patientForm.value.remarks,
    segmentImage: patientForm.value.segmentImage,
    implantImage: patientForm.value.implantImage
  })
  closePatientForm()
}

function handleExportReport() {
  showExportDialog.value = true
  exportFormat.value = 'pdf'
}

function closeExportDialog() {
  showExportDialog.value = false
}

function confirmExport() {
  if (!selectedPatient.value) return
  
  const patient = selectedPatient.value
  const content = `
病人档案信息
============
姓名: ${patient.name}
年龄: ${patient.age}
性别: ${patient.gender}
分割结果: ${patient.segmentResult}
种植钉植入结果: ${patient.implantResult}
诊断建议: ${patient.diagnosis || ''}
备注: ${patient.remarks}
  `.trim()
  
  let blob: Blob
  let filename: string
  let mimeType: string
  
  if (exportFormat.value === 'txt') {
    blob = new Blob([content], { type: 'text/plain' })
    filename = `${patient.name}_档案.txt`
    mimeType = 'text/plain'
  } else if (exportFormat.value === 'doc') {
    blob = new Blob([content], { type: 'application/msword' })
    filename = `${patient.name}_档案.doc`
    mimeType = 'application/msword'
  } else if (exportFormat.value === 'png') {
    const canvas = document.createElement('canvas')
    canvas.width = 800
    canvas.height = 600
    const ctx = canvas.getContext('2d')
    if (ctx) {
      ctx.fillStyle = '#ffffff'
      ctx.fillRect(0, 0, canvas.width, canvas.height)
      ctx.fillStyle = '#000000'
      ctx.font = '16px sans-serif'
      const lines = content.split('\n')
      lines.forEach((line, index) => {
        ctx.fillText(line, 20, 30 + index * 24)
      })
      canvas.toBlob((b) => {
        if (b) {
          const url = URL.createObjectURL(b)
          const a = document.createElement('a')
          a.href = url
          a.download = `${patient.name}_档案.png`
          a.click()
          URL.revokeObjectURL(url)
        }
      }, 'image/png')
    }
    closeExportDialog()
    return
  } else {
    blob = new Blob([content], { type: 'application/pdf' })
    filename = `${patient.name}_档案.pdf`
    mimeType = 'application/pdf'
  }
  
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = filename
  a.click()
  URL.revokeObjectURL(url)
  closeExportDialog()
}

</script>

<template>
  <div class="viewer-page">
    <!-- Header -->
    <header class="viewer-header">
      <button class="back-button" @click="goHome" title="返回首页">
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

      <div class="header-actions">
        <!-- File Tabs (like browser tabs) -->
        <div v-if="fileList.length > 0" class="file-tabs">
          <button 
            v-for="(file, index) in fileList" 
            :key="index"
            class="file-tab"
            :class="{ active: selectedFile?.name === file.name }"
            @click="switchToFile(index)"
            :title="file.name"
          >
            <svg class="tab-icon" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
              <path d="M14 2H6a2 2 0 00-2 2v16a2 2 0 002 2h12a2 2 0 002-2V8z" stroke="currentColor" stroke-width="2"/>
              <polyline points="14,2 14,8 20,8" stroke="currentColor" stroke-width="2"/>
            </svg>
            <span class="tab-name">{{ file.name }}</span>
            <button 
              class="tab-close" 
              @click.stop="removeFromFileList(index)"
              title="关闭"
            >
              <svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
                <path d="M18 6L6 18M6 6l12 12" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
              </svg>
            </button>
          </button>
        </div>
        
        <!-- Header Upload Button -->
        <button class="header-upload-btn" @click="triggerHeaderUpload" title="上传图像">
          <svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
            <path d="M21 15v4a2 2 0 01-2 2H5a2 2 0 01-2-2v-4" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
            <polyline points="17,8 12,3 7,8" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
            <line x1="12" y1="3" x2="12" y2="15" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
          </svg>
          <span class="upload-text">上传图像</span>
        </button>
        
        <!-- Header AI Chat Button -->
        <button class="header-upload-btn" @click="openChatDialog" title="AI助手">
          <svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
            <path d="M21 15a2 2 0 01-2 2H7l-4 4V5a2 2 0 012-2h14a2 2 0 012 2z" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
          </svg>
          <span class="upload-text">AI助手</span>
        </button>
        <input
          ref="headerFileInputRef"
          type="file"
          accept=".nii.gz,.mha"
          class="hidden-input"
          @change="onHeaderFileInput"
        />
      </div>
    </header>

    <!-- Main Content -->
    <div class="viewer-main">
      <!-- Left Panel - Action Buttons -->
      <aside class="left-panel">
        <template v-for="cardId in cardOrder" :key="cardId">
        <!-- Card: Segmentation Tools -->
        <div v-if="cardId === 'segment'"
          class="action-card"
          :class="{ collapsed: isCollapsed('segment'), dragging: draggedCard === 'segment', dragOver: dragOverCard === 'segment' }"
          @dragover="handleDragOver($event, 'segment')"
          @dragleave="handleDragLeave"
          @drop="handleDrop($event, 'segment')"
        >
          <div class="card-header" draggable="true" @click="toggleSection('segment')" @dragstart="handleDragStart($event, 'segment')" @dragend="handleDragEnd">
            <svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
              <path d="M21 16V8a2 2 0 00-1-1.73l-7-4a2 2 0 00-2 0l-7 4A2 2 0 003 8v8a2 2 0 001 1.73l7 4a2 2 0 002 0l7-4A2 2 0 0021 16z" stroke="currentColor" stroke-width="2"/>
              <polyline points="3.27,6.96 12,12.01 20.73,6.96" stroke="currentColor" stroke-width="2"/>
              <line x1="12" y1="22.08" x2="12" y2="12" stroke="currentColor" stroke-width="2"/>
            </svg>
            <span>分割工具</span>
            <svg class="collapse-icon" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
              <path d="M18 15l-6-6-6 6" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
            </svg>
          </div>
          <div class="card-body" v-show="!isCollapsed('segment')">
            <button class="action-btn segment-btn" @click="handleSegment" :disabled="!selectedFile || isSegmenting">
              <svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
                <path d="M21 16V8a2 2 0 00-1-1.73l-7-4a2 2 0 00-2 0l-7 4A2 2 0 003 8v8a2 2 0 001 1.73l7 4a2 2 0 002 0l7-4A2 2 0 0021 16z" stroke="currentColor" stroke-width="2"/>
                <polyline points="3.27,6.96 12,12.01 20.73,6.96" stroke="currentColor" stroke-width="2"/>
                <line x1="12" y1="22.08" x2="12" y2="12" stroke="currentColor" stroke-width="2"/>
              </svg>
              <span>{{ isSegmenting ? '分割中...' : '开始分割' }}</span>
            </button>

            <!-- Segmentation Status Bar -->
            <div class="segment-status" :class="segmentStatusClass">
              <div class="status-row">
                <div class="status-indicator">
                  <!-- Idle State -->
                  <svg v-if="!isSegmenting && !hasSegmentationResult" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
                    <circle cx="12" cy="12" r="10" stroke="currentColor" stroke-width="2" stroke-dasharray="3 3"/>
                    <path d="M12 8v4l2 2" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
                  </svg>
                  <!-- Running State -->
                  <svg v-else-if="isSegmenting" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
                    <path d="M12 2v4M12 18v4M4.93 4.93l2.83 2.83M16.24 16.24l2.83 2.83M2 12h4M18 12h4M4.93 19.07l2.83-2.83M16.24 7.76l2.83-2.83" stroke="currentColor" stroke-width="2" stroke-linecap="round" class="status-spin"/>
                  </svg>
                  <!-- Complete State -->
                  <svg v-else viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
                    <path d="M22 11.08V12a10 10 0 11-5.93-9.14" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
                    <polyline points="22,4 12,14.01 9,11.01" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
                  </svg>
                </div>
                <div class="status-info">
                  <span class="status-label">{{ segmentStatusLabel }}</span>
                  <span v-if="isSegmenting" class="status-detail">{{ segmentMessage }}</span>
                </div>
              </div>
              <!-- Progress bar (only when running) -->
              <div v-if="isSegmenting" class="status-progress">
                <div class="progress-bar">
                  <div class="progress-fill" :style="{ width: segmentProgress + '%' }"></div>
                </div>
              </div>
            </div>

            <button
              class="action-btn download-btn"
              :class="{ 'has-result': hasSegmentationResult }"
              @click="handleDownloadResult"
              :disabled="!hasSegmentationResult"
            >
              <svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
                <path d="M21 15v4a2 2 0 01-2 2H5a2 2 0 01-2-2v-4" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
                <polyline points="7,10 12,15 17,10" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
                <line x1="12" y1="15" x2="12" y2="3" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
              </svg>
              <span>下载结果</span>
            </button>
            <!-- Overlay Visibility Toggle -->
            <button 
              class="action-btn overlay-toggle-btn" 
              :class="{ 'toggle-btn-active': showOverlay, 'toggle-btn-disabled': !hasSegmentationResult }"
              @click="showOverlay = !showOverlay"
              :disabled="!hasSegmentationResult"
              title="叠加显示分割结果"
            >
              <svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
                <path d="M12 2L2 7l10 5 10-5-10-5z" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
                <path d="M2 17l10 5 10-5" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
                <path d="M2 12l10 5 10-5" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
              </svg>
              <span>叠加显示</span>
            </button>
            <!-- Mask Only Toggle -->
            <button 
              class="action-btn mask-only-btn" 
              :class="{ 'toggle-btn-active': maskOnly, 'toggle-btn-disabled': !hasSegmentationResult }"
              @click="maskOnly = !maskOnly"
              :disabled="!hasSegmentationResult"
              title="仅显示分割 Mask"
            >
              <svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
                <rect x="3" y="3" width="18" height="18" rx="2" stroke="currentColor" stroke-width="2"/>
                <path d="M9 3v18M3 9h18" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
              </svg>
              <span>仅显示 Mask</span>
            </button>
            <!-- Opacity Slider -->
            <div class="opacity-control" :class="{ disabled: !hasSegmentationResult }">
              <label class="opacity-label">
                <span>分割透明度</span>
                <input
                  type="range"
                  class="opacity-slider"
                  min="0"
                  max="100"
                  :value="overlayOpacity"
                  @input="handleOpacityChange(Number(($event.target as HTMLInputElement).value))"
                  :disabled="!hasSegmentationResult"
                />
                <span class="opacity-value">{{ overlayOpacity }}%</span>
              </label>
            </div>
          </div>
        </div>

        <!-- Card: Planning Tools -->
        <div v-if="cardId === 'planning'"
          class="action-card"
          :class="{ collapsed: isCollapsed('planning'), dragging: draggedCard === 'planning', dragOver: dragOverCard === 'planning' }"
          @dragover="handleDragOver($event, 'planning')"
          @dragleave="handleDragLeave"
          @drop="handleDrop($event, 'planning')"
        >
          <div class="card-header" draggable="true" @click="toggleSection('planning')" @dragstart="handleDragStart($event, 'planning')" @dragend="handleDragEnd">
            <svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
              <path d="M12 2L2 7l10 5 10-5-10-5zM2 17l10 5 10-5M2 12l10 5 10-5" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
              <circle cx="12" cy="12" r="3" stroke="currentColor" stroke-width="2"/>
            </svg>
            <span>规划工具</span>
            <svg class="collapse-icon" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
              <path d="M18 15l-6-6-6 6" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
            </svg>
          </div>
            <div class="card-body" v-show="!isCollapsed('planning')">
              <button class="action-btn implant-btn" @click="handleImplant">
                <svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
                  <path d="M12 2L2 7l10 5 10-5-10-5zM2 17l10 5 10-5M2 12l10 5 10-5" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
                  <circle cx="12" cy="12" r="3" stroke="currentColor" stroke-width="2"/>
                </svg>
                <span>种植钉植入</span>
              </button>
              <div v-if="implantResult" class="implant-sub-buttons">
                <button class="action-btn dropdown-item" @click="showImplantDetailModal = true">
                  <svg viewBox="0 0 24 24" fill="none">
                    <circle cx="12" cy="12" r="10" stroke="currentColor" stroke-width="2"/>
                    <line x1="12" y1="8" x2="12" y2="12" stroke="currentColor" stroke-width="2"/>
                    <line x1="12" y1="16" x2="12.01" y2="16" stroke="currentColor" stroke-width="2"/>
                  </svg>
                  <span>查看详情</span>
                </button>
                <button class="action-btn dropdown-item" @click="handleShowImplantOverlay">
                  <svg viewBox="0 0 24 24" fill="none">
                    <path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z" stroke="currentColor" stroke-width="2"/>
                    <circle cx="12" cy="12" r="3" stroke="currentColor" stroke-width="2"/>
                  </svg>
                  <span>显示种植钉</span>
                </button>
                <button class="action-btn dropdown-item" @click="handleDownloadImplantResult">
                  <svg viewBox="0 0 24 24" fill="none">
                    <path d="M21 15v4a2 2 0 01-2 2H5a2 2 0 01-2-2v-4M7 10l5 5 5-5M12 15V3" stroke="currentColor" stroke-width="2"/>
                  </svg>
                  <span>下载NII</span>
                </button>
              </div>
            </div>
          </div>

        <!-- Card: Patient Records -->
        <div v-if="cardId === 'patient'"
          class="action-card"
          :class="{ collapsed: isCollapsed('patient'), dragging: draggedCard === 'patient', dragOver: dragOverCard === 'patient' }"
          @dragover="handleDragOver($event, 'patient')"
          @dragleave="handleDragLeave"
          @drop="handleDrop($event, 'patient')"
        >
          <div class="card-header" draggable="true" @click="toggleSection('patient')" @dragstart="handleDragStart($event, 'patient')" @dragend="handleDragEnd">
            <svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
              <path d="M16 21v-2a4 4 0 00-4-4H5a4 4 0 00-4 4v2" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
              <circle cx="8.5" cy="7" r="4" stroke="currentColor" stroke-width="2"/>
              <line x1="20" y1="8" x2="20" y2="14" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
              <line x1="23" y1="11" x2="17" y2="11" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
            </svg>
            <span>术前规划</span>
            <svg class="collapse-icon" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
              <path d="M18 15l-6-6-6 6" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
            </svg>
          </div>
          <div class="card-body" v-show="!isCollapsed('patient')">
            <button class="action-btn patient-btn" @click="handleNewPatient">
              <svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
                <path d="M16 21v-2a4 4 0 00-4-4H5a4 4 0 00-4 4v2" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
                <circle cx="8.5" cy="7" r="4" stroke="currentColor" stroke-width="2"/>
                <line x1="20" y1="8" x2="20" y2="14" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
                <line x1="23" y1="11" x2="17" y2="11" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
              </svg>
              <span>新建档案</span>
            </button>
            <button class="action-btn patient-btn" @click="handleSearchPatient">
              <svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
                <circle cx="11" cy="11" r="8" stroke="currentColor" stroke-width="2"/>
                <line x1="21" y1="21" x2="16.65" y2="16.65" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
              </svg>
              <span>查找病例</span>
            </button>
          </div>
        </div>
        </template>
      </aside>

      <!-- Right Panel - Viewer -->
      <main class="right-panel">
        <div class="viewer-container">
          <!-- View Mode Toggle -->
          <div v-if="selectedFile" class="view-toggle">
            <button 
              v-for="st in sliceTypes" 
              :key="st.value"
              class="toggle-btn" 
              :class="{ active: sliceType === st.value }"
              @click="handleSliceTypeChange(st.value)"
            >
              {{ st.label }}
            </button>
            <div class="toggle-spacer"></div>
            <button 
              class="toggle-btn small" 
              :class="{ active: darkBackground }"
              @click="darkBackground = !darkBackground"
              title="切换背景颜色"
            >
              背景
            </button>
            <button 
              class="toggle-btn small" 
              :class="{ active: linearInterpolation }"
              @click="linearInterpolation = !linearInterpolation"
              title="切换插值模式"
            >
              插值
            </button>
            <button 
              class="toggle-btn small" 
              :class="{ active: showDisplayPanel }"
              @click="showDisplayPanel = !showDisplayPanel"
              title="显示设置"
            >
              显示
            </button>
          </div>
          <!-- Display Settings Panel -->
          <div v-if="selectedFile && showDisplayPanel" class="display-settings-panel">
            <!-- Colormap Group -->
            <div class="setting-group">
              <label class="setting-label">Colormap</label>
              <select v-model="colormap" class="setting-select">
                <option value="gray">Gray</option>
                <option value="warm">Warm</option>
                <option value="cool">Cool</option>
                <option value="viridis">Viridis</option>
                <option value="plasma">Plasma</option>
                <option value="inferno">Inferno</option>
                <option value="hot">Hot</option>
                <option value="bone">Bone</option>
                <option value="batlow">Batlow</option>
                <option value="cubehelix">Cubehelix</option>
              </select>
            </div>
            <!-- Divider -->
            <div class="setting-divider"></div>
            <!-- Gamma Group -->
            <div class="setting-group">
              <label class="setting-label">Gamma</label>
              <input
                type="range"
                class="setting-slider"
                min="0.1"
                max="3.0"
                step="0.1"
                :value="gammaDisplay"
                @input="onGammaInput(($event.target as HTMLInputElement).valueAsNumber)"
                @change="onGammaChange(($event.target as HTMLInputElement).valueAsNumber)"
              />
              <span class="setting-value">{{ gammaDisplay.toFixed(1) }}</span>
            </div>
            <!-- Divider -->
            <div class="setting-divider"></div>
            <!-- Toggle Group -->
            <div class="setting-group">
              <label class="setting-toggle">
                <input type="checkbox" v-model="colormapInvert" />
                <span>反转</span>
              </label>
            </div>
            <!-- Colorbar Toggle + Mini Bar (always present, no jumping) -->
            <div class="setting-group colorbar-group">
              <label class="setting-toggle">
                <input type="checkbox" v-model="showColorbar" />
                <span>Colorbar</span>
              </label>
              <div class="mini-colorbar" :class="{ hidden: !showColorbar }" :style="colorbarGradient"></div>
            </div>
            <!-- Divider -->
            <div class="setting-divider"></div>
            <!-- Threshold Group -->
            <div class="setting-group threshold-group">
              <label class="setting-label">阈值</label>
              <input
                type="range"
                class="setting-slider"
                min="0"
                max="1"
                step="0.01"
                :value="thresholdDisplay"
                @input="onThresholdInput(($event.target as HTMLInputElement).valueAsNumber)"
                @change="onThresholdChange(($event.target as HTMLInputElement).valueAsNumber)"
              />
              <span class="setting-value">{{ thresholdDisplay.toFixed(2) }}</span>
            </div>
            <!-- Divider -->
            <div class="setting-divider"></div>
            <!-- Crosshair Settings -->
            <div class="setting-group crosshair-group">
              <label class="setting-label">准线颜色</label>
              <input
                type="color"
                class="color-picker"
                v-model="crosshairColor"
              />
            </div>
            <div class="setting-divider"></div>
            <div class="setting-group threshold-group">
              <label class="setting-label">准线宽度</label>
              <input
                type="range"
                class="setting-slider"
                min="1"
                max="5"
                step="1"
                v-model.number="crosshairWidth"
              />
              <span class="setting-value">{{ crosshairWidth }}px</span>
            </div>
          </div>
          
          <!-- NiiViewer Canvas -->
          <div class="canvas-wrapper">
            <NiiViewer
              v-if="selectedFile"
              ref="viewerRef"
              :file="selectedFile"
              :azimuth="azimuth"
              :elevation="elevation"
              :slice-type="sliceType"
              :overlay-opacity="overlayOpacity"
              :show-overlay="showOverlay"
              :mask-only="maskOnly"
              :dark-background="darkBackground"
              :linear-interpolation="linearInterpolation"
              :colormap="colormap"
              :gamma="gamma"
              :colormap-invert="colormapInvert"
              :show-colorbar="showColorbar"
              :threshold="threshold"
              :crosshair-color="crosshairColor"
              :crosshair-width="crosshairWidth"
              @loaded="handleViewerLoaded"
              @error="handleViewerError"
              @location-change="handleLocationChange"
            />
            
            <!-- Empty State -->
            <div v-else class="empty-state">
              <div class="empty-drop-zone" @click="triggerHeaderUpload">
                <div class="empty-icon">
                  <svg viewBox="0 0 64 64" fill="none" xmlns="http://www.w3.org/2000/svg">
                    <rect x="8" y="8" width="48" height="48" rx="8" stroke="currentColor" stroke-width="2" stroke-dasharray="4 4"/>
                    <path d="M32 24v16M24 32l8 8 8-8" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
                  </svg>
                </div>
                <h3 class="empty-title">未加载图像</h3>
                <p class="empty-desc">上传医学图像以查看</p>
                <button class="empty-upload-btn">
                  <svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
                    <path d="M21 15v4a2 2 0 01-2 2H5a2 2 0 01-2-2v-4" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
                    <polyline points="17,8 12,3 7,8" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
                    <line x1="12" y1="3" x2="12" y2="15" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
                  </svg>
                  选择文件
                </button>
                <p class="empty-hint">支持 .nii.gz / .mha 格式，最大 500MB</p>
              </div>
            </div>
            
            <!-- Position Bar -->
            <div v-if="selectedFile && currentLocation" class="position-bar">
              <span class="position-text">{{ currentLocation }}</span>
            </div>
          </div>

          <!-- 3D Controls - Only show in render mode -->
          <div v-if="selectedFile && sliceType === 'render'" class="viewer-controls">
            <!-- Direction Presets -->
            <div class="direction-presets">
              <button 
                v-for="dir in directionPresets" 
                :key="dir.label"
                class="preset-btn" 
                @click="handleDirectionPreset(dir.az, dir.el)"
                :title="`${dir.label} (${dir.az}°, ${dir.el}°)`"
              >
                {{ dir.label }}
              </button>
            </div>
            
            <div class="slider-group">
              <label class="slider-label">
                <span>方位角</span>
                <input
                  type="range"
                  class="slider"
                  min="0"
                  max="360"
                  :value="azimuth"
                  @input="handleAzimuthChange(Number(($event.target as HTMLInputElement).value))"
                />
                <span class="slider-value">{{ azimuth }}°</span>
              </label>
            </div>

            <div class="slider-group">
              <label class="slider-label">
                <span>仰角</span>
                <input
                  type="range"
                  class="slider"
                  min="-90"
                  max="90"
                  :value="elevation"
                  @input="handleElevationChange(Number(($event.target as HTMLInputElement).value))"
                />
                <span class="slider-value">{{ elevation }}°</span>
              </label>
            </div>

            <button class="reset-button" @click="handleResetView" title="重置视图">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <path d="M1 4v6h6M23 20v-6h-6" stroke-linecap="round" stroke-linejoin="round"/>
                <path d="M20.49 9A9 9 0 005.64 5.64L1 10m22 4l-4.64 4.36A9 9 0 013.51 15" stroke-linecap="round" stroke-linejoin="round"/>
              </svg>
              重置
            </button>
          </div>
        </div>
      </main>
    </div>

    <!-- Patient Form Modal -->
    <div v-if="showPatientForm" class="modal-overlay" @click.self="closePatientForm">
      <div class="modal-content patient-form-modal">
        <div class="modal-header">
          <h2 class="modal-title">新建病人档案</h2>
          <div class="modal-actions">
            <button class="modal-btn" @click="closePatientForm" title="关闭">
              <svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
                <path d="M18 6L6 18M6 6l12 12" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
              </svg>
            </button>
          </div>
        </div>
        <div class="modal-body">
          <div class="form-row">
            <div class="form-group">
              <label class="form-label required">病人姓名 *</label>
              <input type="text" v-model="patientForm.name" class="form-input" placeholder="请输入病人姓名" />
            </div>
            <div class="form-group">
              <label class="form-label required">年龄 *</label>
              <input type="number" v-model="patientForm.age" class="form-input" placeholder="请输入年龄" />
            </div>
            <div class="form-group">
              <label class="form-label required">性别 *</label>
              <select v-model="patientForm.gender" class="form-input">
                <option value="">请选择</option>
                <option value="男">男</option>
                <option value="女">女</option>
              </select>
            </div>
          </div>
          <div class="form-group">
            <label class="form-label required">分割结果 *</label>
            <div class="upload-box">
              <input type="file" accept="image/*" class="file-input" @change="handleSegmentImageUpload" />
              <div class="upload-placeholder" v-if="!patientForm.segmentImage">
                <svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
                  <path d="M21 15v4a2 2 0 01-2 2H5a2 2 0 01-2-2v-4" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
                  <polyline points="17,8 12,3 7,8" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
                  <line x1="12" y1="3" x2="12" y2="15" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
                </svg>
                <span>点击上传分割图像</span>
              </div>
              <div v-else class="image-preview">
                <img :src="patientForm.segmentImage" alt="分割图像" />
                <button class="remove-image" @click="patientForm.segmentImage = ''">×</button>
              </div>
            </div>
            <textarea v-model="patientForm.segmentResult" class="form-textarea" placeholder="请输入分割报告内容"></textarea>
          </div>
          <div class="form-group">
            <label class="form-label required">种植钉植入结果 *</label>
            <div class="upload-box">
              <input type="file" accept="image/*" class="file-input" @change="handleImplantImageUpload" />
              <div class="upload-placeholder" v-if="!patientForm.implantImage">
                <svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
                  <path d="M21 15v4a2 2 0 01-2 2H5a2 2 0 01-2-2v-4" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
                  <polyline points="17,8 12,3 7,8" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
                  <line x1="12" y1="3" x2="12" y2="15" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
                </svg>
                <span>点击上传种植钉图像</span>
              </div>
              <div v-else class="image-preview">
                <img :src="patientForm.implantImage" alt="种植钉图像" />
                <button class="remove-image" @click="patientForm.implantImage = ''">×</button>
              </div>
            </div>
            <textarea v-model="patientForm.implantResult" class="form-textarea" placeholder="请输入种植钉植入报告内��"></textarea>
          </div>
          <div class="form-group">
            <label class="form-label required">诊断建议 *</label>
            <textarea v-model="patientForm.diagnosis" class="form-textarea" placeholder="请输入诊断建议" rows="3"></textarea>
          </div>
          <div class="form-group">
            <label class="form-label">备注</label>
            <textarea v-model="patientForm.remarks" class="form-textarea" placeholder="请输入备注信息" rows="3"></textarea>
          </div>
        </div>
        <div class="modal-footer">
          <button class="btn btn-cancel" @click="closePatientForm">取消</button>
          <button class="btn btn-confirm" @click="savePatientForm">保存</button>
        </div>
      </div>
    </div>

    <!-- Search Dialog -->
    <div v-if="showSearchDialog" class="modal-overlay" @click.self="closeSearchDialog">
      <div class="modal-content search-dialog">
        <div class="modal-header">
          <h2 class="modal-title">查找病例</h2>
          <button class="modal-btn" @click="closeSearchDialog" title="关闭">
            <svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
              <path d="M18 6L6 18M6 6l12 12" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
            </svg>
          </button>
        </div>
        <div class="modal-body">
          <div class="search-input-wrapper">
            <svg class="search-icon" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
              <circle cx="11" cy="11" r="8" stroke="currentColor" stroke-width="2"/>
              <line x1="21" y1="21" x2="16.65" y2="16.65" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
            </svg>
            <input 
              type="text" 
              v-model="searchKeyword" 
              class="search-input" 
              placeholder="请输入病人姓名"
              @keyup.enter="confirmSearch"
            />
          </div>
        </div>
        <div class="modal-footer">
          <button class="btn btn-cancel" @click="closeSearchDialog">取消</button>
          <button class="btn btn-confirm" @click="confirmSearch">查找</button>
        </div>
      </div>
    </div>

    <!-- Search Results Dialog -->
    <div v-if="showSearchResult" class="modal-overlay" @click.self="closeSearchResult">
      <div class="modal-content search-result-dialog">
        <div class="modal-header">
          <h2 class="modal-title">搜索结果</h2>
          <button class="modal-btn" @click="closeSearchResult" title="关闭">
            <svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
              <path d="M18 6L6 18M6 6l12 12" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
            </svg>
          </button>
        </div>
        <div class="modal-body">
          <div v-if="searchResults.length === 0" class="no-results">
            <p>未找到匹配的病人记录</p>
          </div>
          <div v-else class="result-list">
            <div 
              v-for="patient in searchResults" 
              :key="patient.id"
              class="result-item"
              @dblclick="selectPatient(patient)"
            >
              <div class="patient-info">
                <span class="patient-name">{{ patient.name }}</span>
                <span class="patient-detail">{{ patient.age }}岁 / {{ patient.gender }}</span>
              </div>
              <span class="double-click-hint">双击查看详情</span>
            </div>
          </div>
        </div>
        <div class="modal-footer">
          <button class="btn btn-cancel" @click="closeSearchResult">关闭</button>
        </div>
      </div>
    </div>

    <!-- Patient Record Display -->
    <div v-if="selectedPatient" class="modal-overlay" @click.self="closeSearchResult">
      <div class="modal-content patient-record-modal">
        <div class="modal-header">
          <h2 class="modal-title">病人档案</h2>
          <button class="modal-btn" @click="closeSearchResult" title="关闭">
            <svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
              <path d="M18 6L6 18M6 6l12 12" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
            </svg>
          </button>
        </div>
        <div class="modal-body">
          <div class="record-header">
            <div class="record-avatar">
              <svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
                <path d="M20 21v-2a4 4 0 00-4-4H8a4 4 0 00-4 4v2" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
                <circle cx="12" cy="7" r="4" stroke="currentColor" stroke-width="2"/>
              </svg>
            </div>
            <div class="record-basic">
              <h3 class="record-name">{{ selectedPatient.name }}</h3>
              <p class="record-meta">{{ selectedPatient.age }}岁 / {{ selectedPatient.gender }}</p>
            </div>
          </div>
          <div class="record-details">
            <div class="record-section">
              <label class="record-label">分割结果</label>
              <p class="record-value">{{ selectedPatient.segmentResult }}</p>
            </div>
            <div class="record-section">
              <label class="record-label">种植钉植入结果</label>
              <p class="record-value">{{ selectedPatient.implantResult }}</p>
            </div>
            <div class="record-section">
              <label class="record-label">备注</label>
              <p class="record-value">{{ selectedPatient.remarks }}</p>
            </div>
          </div>
        </div>
        <div class="modal-footer">
          <button class="btn btn-primary" @click="handleExportReport">导出</button>
          <button class="btn btn-cancel" @click="closeSearchResult">关闭</button>
        </div>
      </div>
    </div>

    <!-- Export Format Dialog -->
    <div v-if="showExportDialog" class="modal-overlay" @click.self="closeExportDialog">
      <div class="modal-content export-dialog">
        <div class="modal-header">
          <h2 class="modal-title">导出档案</h2>
          <button class="modal-btn" @click="closeExportDialog" title="关闭">
            <svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
              <path d="M18 6L6 18M6 6l12 12" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
            </svg>
          </button>
        </div>
        <div class="modal-body">
          <div class="export-options">
            <label class="export-option">
              <input type="radio" v-model="exportFormat" value="pdf" />
              <span class="export-label">PDF</span>
            </label>
            <label class="export-option">
              <input type="radio" v-model="exportFormat" value="doc" />
              <span class="export-label">Word (DOC)</span>
            </label>
            <label class="export-option">
              <input type="radio" v-model="exportFormat" value="txt" />
              <span class="export-label">文本 (TXT)</span>
            </label>
            <label class="export-option">
              <input type="radio" v-model="exportFormat" value="png" />
              <span class="export-label">图片 (PNG)</span>
            </label>
          </div>
        </div>
        <div class="modal-footer">
          <button class="btn btn-cancel" @click="closeExportDialog">取消</button>
          <button class="btn btn-confirm" @click="confirmExport">导出</button>
        </div>
      </div>
    </div>

    <!-- Implant Detail Modal -->
    <div v-if="showImplantDetailModal" class="modal-overlay" @click.self="showImplantDetailModal = false">
      <div class="modal-content implant-detail-modal">
        <div class="modal-header">
          <h2 class="modal-title">种植钉规划详情</h2>
          <div class="modal-actions">
            <button class="modal-btn" @click="showImplantDetailModal = false" title="关闭">
              <svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
                <path d="M18 6L6 18M6 6l12 12" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
              </svg>
            </button>
          </div>
        </div>
        <div class="modal-body">
          <div v-if="implantResult && implantResult.data" class="detail-grid">
            <div class="detail-item clickable" @click="highlightImplantPoint('vertical')">
              <span class="detail-label">垂直入口点</span>
              <span class="detail-value">{{ implantResult.data.vertical_entry.map(v => v.toFixed(2)).join(', ') }}</span>
            </div>
            <div class="detail-item clickable" @click="highlightImplantPoint('angled')">
              <span class="detail-label">倾斜入口点</span>
              <span class="detail-value">{{ implantResult.data.angled_entry.map(v => v.toFixed(2)).join(', ') }}</span>
            </div>
            <div class="detail-item clickable" @click="highlightImplantPoint('final')">
              <span class="detail-label">最终位置</span>
              <span class="detail-value">{{ implantResult.data.final_point.map(v => v.toFixed(2)).join(', ') }}</span>
            </div>
            <div class="detail-item">
              <span class="detail-label">植入方向</span>
              <span class="detail-value">{{ implantResult.data.implant_direction.map(v => v.toFixed(3)).join(', ') }}</span>
            </div>
            <div class="detail-item clickable" @click="highlightImplantPoint('mushroom')">
              <span class="detail-label">蘑菇点</span>
              <span class="detail-value">{{ implantResult.data.mushroom_point.map(v => v.toFixed(2)).join(', ') }}</span>
            </div>
          </div>
        </div>
        <div class="modal-footer">
          <button class="btn btn-primary" @click="showImplantDetailModal = false">关闭</button>
        </div>
      </div>
    </div>

    <!-- Chat Dialog (Draggable Floating Window) -->
    <div v-if="showChatDialog" class="chat-float-overlay">
      <div 
        class="chat-float-window"
        :style="{ left: chatPosition.x + 'px', top: chatPosition.y + 'px' }"
      >
        <!-- Draggable Header -->
        <div class="chat-float-header" @mousedown="startDrag">
          <div class="chat-float-title">
            <svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
              <path d="M12 2a2 2 0 012 2c0 .74-.4 1.39-1 1.73V7h1a7 7 0 017 7h1a1 1 0 011 1v3a1 1 0 01-1 1h-1v1a2 2 0 01-2 2H5a2 2 0 01-2-2v-1H2a1 1 0 01-1-1v-3a1 1 0 011-1h1a7 7 0 017-7h1V5.73c-.6-.34-1-.99-1-1.73a2 2 0 012-2z" stroke="currentColor" stroke-width="2"/>
              <circle cx="9" cy="10" r="1" fill="currentColor"/>
              <circle cx="15" cy="10" r="1" fill="currentColor"/>
            </svg>
            <span>AI 助手</span>
          </div>
          <div class="chat-header-actions">
            <button class="chat-header-btn" @click="clearChatHistory" title="清空对话">
              <svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
                <path d="M3 6h18M19 6v14a2 2 0 01-2 2H7a2 2 0 01-2-2V6m3 0V4a2 2 0 012-2h4a2 2 0 012 2v2" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
              </svg>
            </button>
            <button class="chat-float-close" @click="closeChatDialog" title="关闭">
              <svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
                <path d="M18 6L6 18M6 6l12 12" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
              </svg>
            </button>
          </div>
        </div>

        <!-- Chat Messages -->
        <div class="chat-float-messages" ref="chatMessagesRef">
          <div v-if="chatMessages.length === 0" class="chat-empty">
            <svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
              <path d="M21 15a2 2 0 01-2 2H7l-4 4V5a2 2 0 012-2h14a2 2 0 012 2z" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
            </svg>
            <p>开始与 AI 助手对话</p>
          </div>
          <div v-else class="message-list">
            <div 
              v-for="msg in chatMessages" 
              :key="msg.id"
              class="message"
              :class="msg.role"
            >
              <div class="message-avatar">
                <svg v-if="msg.role === 'user'" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
                  <path d="M20 21v-2a4 4 0 00-4-4H8a4 4 0 00-4 4v2" stroke="currentColor" stroke-width="2"/>
                  <circle cx="12" cy="7" r="4" stroke="currentColor" stroke-width="2"/>
                </svg>
                <svg v-else viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
                  <path d="M12 2a2 2 0 012 2c0 .74-.4 1.39-1 1.73V7h1a7 7 0 017 7h1a1 1 0 011 1v3a1 1 0 01-1 1h-1v1a2 2 0 01-2 2H5a2 2 0 01-2-2v-1H2a1 1 0 01-1-1v-3a1 1 0 011-1h1a7 7 0 017-7h1V5.73c-.6-.34-1-.99-1-1.73a2 2 0 012-2z" stroke="currentColor" stroke-width="2"/>
                  <circle cx="9" cy="10" r="1" fill="currentColor"/>
                  <circle cx="15" cy="10" r="1" fill="currentColor"/>
                </svg>
              </div>
              <div class="message-wrapper">
                <div class="message-content">{{ msg.content }}</div>
                <div class="message-time">{{ formatMessageTime(msg.timestamp) }}</div>
              </div>
            </div>
            <!-- Loading indicator -->
            <div v-if="isChatLoading" class="message assistant loading">
              <div class="message-avatar">
                <svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
                  <path d="M12 2a2 2 0 012 2c0 .74-.4 1.39-1 1.73V7h1a7 7 0 017 7h1a1 1 0 011 1v3a1 1 0 01-1 1h-1v1a2 2 0 01-2 2H5a2 2 0 01-2-2v-1H2a1 1 0 01-1-1v-3a1 1 0 011-1h1a7 7 0 017-7h1V5.73c-.6-.34-1-.99-1-1.73a2 2 0 012-2z" stroke="currentColor" stroke-width="2"/>
                  <circle cx="9" cy="10" r="1" fill="currentColor"/>
                  <circle cx="15" cy="10" r="1" fill="currentColor"/>
                </svg>
              </div>
              <div class="message-content">
                <div class="typing-indicator">
                  <span></span><span></span><span></span>
                </div>
              </div>
            </div>
          </div>
        </div>

        <!-- Chat Input -->
        <div class="chat-float-input">
          <textarea
            v-model="chatInput"
            class="chat-input"
            placeholder="输入消息..."
            rows="1"
            @keydown="handleChatKeydown"
          ></textarea>
          <button 
            class="chat-send-btn" 
            @click="sendChatMessage"
            :disabled="!chatInput.trim() || isChatLoading"
          >
            <svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
              <path d="M22 2L11 13M22 2l-7 20-4-9-9-4 20-7z" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
            </svg>
          </button>
        </div>
      </div>
    </div>

    <!-- Implant Planning Dialog -->
    <div v-if="showImplantDialog" class="modal-overlay" @click.self="closeImplantDialog">
      <div class="modal-content implant-dialog">
        <div class="modal-header">
          <h2 class="modal-title">种植钉植入规划</h2>
          <button class="modal-btn" @click="closeImplantDialog" title="关闭">
            <svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
              <path d="M18 6L6 18M6 6l12 12" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
            </svg>
          </button>
        </div>
        <div class="modal-body">
          <!-- Source Selection -->
          <div class="implant-source-selector">
            <label class="side-label">选择分割结果来源</label>
            <div class="side-options">
              <button 
                class="side-option" 
                :class="{ active: implantSource === 'segmentation' }"
                @click="implantSource = 'segmentation'"
                :disabled="!hasSegmentationResult"
              >
                使用分割结果
              </button>
              <button 
                class="side-option" 
                :class="{ active: implantSource === 'upload' }"
                @click="implantSource = 'upload'"
              >
                上传分割文件
              </button>
            </div>
          </div>

          <!-- Upload File -->
          <div v-if="implantSource === 'upload'" class="implant-file-upload">
            <label class="file-upload-label">
              <input 
                type="file" 
                accept=".nii,.nii.gz" 
                @change="handleImplantFileSelect"
                class="file-input"
              />
              <span v-if="!implantLabelFile">点击选择 .nii.gz 文件</span>
              <span v-else>已选择: {{ implantLabelFile.name }}</span>
            </label>
          </div>

          <!-- Side Selection -->
          <div class="implant-side-selector" v-if="implantSource === 'upload' || hasSegmentationResult">
            <label class="side-label">选择侧别</label>
            <div class="side-options">
              <button 
                class="side-option" 
                :class="{ active: implantSide === 'left' }"
                @click="implantSide = 'left'"
              >
                左侧
              </button>
              <button 
                class="side-option" 
                :class="{ active: implantSide === 'right' }"
                @click="implantSide = 'right'"
              >
                右侧
              </button>
            </div>
          </div>

          <!-- Planning Button -->
          <button 
            class="implant-plan-btn" 
            @click="startImplantPlanning"
            :disabled="isImplantPlanning || (implantSource === 'segmentation' && !hasSegmentationResult) || (implantSource === 'upload' && !implantLabelFile)"
          >
            <svg v-if="isImplantPlanning" class="spin-icon" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
              <path d="M12 2v4M12 18v4M4.93 4.93l2.83 2.83M16.24 16.24l2.83 2.83M2 12h4M18 12h4M4.93 19.07l2.83-2.83M16.24 7.76l2.83-2.83" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
            </svg>
            <svg v-else viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
              <path d="M12 2L2 7l10 5 10-5-10-5zM2 17l10 5 10-5M2 12l10 5 10-5" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
              <circle cx="12" cy="12" r="3" stroke="currentColor" stroke-width="2"/>
            </svg>
            <span>{{ isImplantPlanning ? '规划中...' : '开始规划' }}</span>
          </button>

          <!-- Loading State -->
          <div v-if="isImplantPlanning" class="implant-loading">
            <div class="loading-dots">
              <span></span><span></span><span></span>
            </div>
            <p>正在计算种植钉位置...</p>
          </div>

          <!-- Result Display in Dialog -->
          <div v-if="implantResult && !isImplantPlanning" class="implant-result">
            <div v-if="implantResult.success" class="result-success">
              <p class="result-message">{{ implantResult.message }}</p>
            </div>
            <div v-else class="result-error">
              <p class="result-message">{{ implantResult.message }}</p>
            </div>
          </div>
        </div>
        <div class="modal-footer">
          <button class="btn btn-cancel" @click="closeImplantDialog">关闭</button>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.viewer-page {
  height: 100vh;
  display: flex;
  flex-direction: column;
  background: var(--color-bg);
}

/* Header */
.viewer-header {
  display: flex;
  align-items: center;
  height: 56px;
  padding: 0 1rem;
  background: var(--color-bg-secondary);
  border-bottom: 1px solid var(--color-border);
  gap: 1rem;
  flex-shrink: 0;
}

.back-button {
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

.back-button:hover {
  background: var(--color-border-light);
  color: var(--color-primary);
}

.back-button svg {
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

.header-actions {
  margin-left: auto;
  display: flex;
  align-items: center;
  gap: 0.75rem;
}

/* File Tabs */
.file-tabs {
  display: flex;
  align-items: center;
  gap: 0.25rem;
  max-width: 400px;
  overflow-x: auto;
}

.file-tab {
  display: flex;
  align-items: center;
  gap: 0.375rem;
  padding: 0.25rem 0.5rem 0.25rem 0.625rem;
  background: var(--color-bg);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-md) var(--radius-md) 0 0;
  font-size: 0.8125rem;
  color: var(--color-text-secondary);
  cursor: pointer;
  transition: all var(--transition-fast);
  white-space: nowrap;
  max-width: 140px;
}

.file-tab:hover {
  background: var(--color-border-light);
  color: var(--color-text);
}

.file-tab.active {
  background: var(--color-bg-secondary);
  border-bottom-color: var(--color-bg-secondary);
  color: var(--color-primary);
  font-weight: 500;
  box-shadow: 0 -1px 0 var(--color-primary) inset;
}

.tab-icon {
  width: 14px;
  height: 14px;
  flex-shrink: 0;
}

.tab-name {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.tab-close {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 16px;
  height: 16px;
  border: none;
  background: transparent;
  border-radius: var(--radius-sm);
  color: var(--color-text-muted);
  cursor: pointer;
  opacity: 0;
  transition: all var(--transition-fast);
  flex-shrink: 0;
}

.file-tab:hover .tab-close {
  opacity: 1;
}

.tab-close:hover {
  background: color-mix(in srgb, var(--color-error) 15%, transparent);
  color: var(--color-error);
  transform: scale(1.1);
}

/* Tab Exit Animation */
.file-tab.closing {
  animation: tab-exit 0.25s ease-out forwards;
}

.tab-close svg {
  width: 12px;
  height: 12px;
}

/* Header Upload Button */
.header-upload-btn {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  padding: 0.5rem 0.875rem;
  background: var(--color-primary);
  color: white;
  border: none;
  border-radius: var(--radius-md);
  font-size: 0.875rem;
  font-weight: 500;
  cursor: pointer;
  transition: all var(--transition-fast);
  white-space: nowrap;
}

.header-upload-btn:hover {
  background: var(--color-primary-hover);
  transform: translateY(-1px);
}

.header-upload-btn svg {
  width: 18px;
  height: 18px;
}

.hidden-input {
  display: none;
}

.file-name {
  font-size: 0.875rem;
  color: var(--color-text-secondary);
  max-width: 200px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.clear-button {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 32px;
  height: 32px;
  border: none;
  background: transparent;
  border-radius: var(--radius-sm);
  color: var(--color-text-muted);
  cursor: pointer;
  transition: all var(--transition-fast);
}

.clear-button:hover {
  background: color-mix(in srgb, var(--color-error) 15%, transparent);
  color: var(--color-error);
}

.clear-button svg {
  width: 18px;
  height: 18px;
}

/* Main Content */
.viewer-main {
  flex: 1;
  display: flex;
  overflow: hidden;
  gap: 1rem;
  padding: 1rem;
}

/* Left Panel */
.left-panel {
  width: 260px;
  flex-shrink: 0;
  display: flex;
  flex-direction: column;
  gap: 1rem;
  height: 100%;
  overflow-y: auto;
  overflow-x: hidden;
  padding-right: 0.25rem;
}

/* Action Cards */
.action-card {
  background: var(--color-bg-secondary);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-lg);
  overflow: visible;
  flex-shrink: 0;
  transition: all 0.3s ease;
  position: relative;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.06), 0 1px 2px rgba(0, 0, 0, 0.04);
  animation: card-slide-in 0.4s ease-out both;
}

.action-card:nth-child(1) { animation-delay: 0.05s; }
.action-card:nth-child(2) { animation-delay: 0.1s; }
.action-card:nth-child(3) { animation-delay: 0.15s; }
.action-card:nth-child(4) { animation-delay: 0.2s; }

@keyframes card-slide-in {
  from {
    opacity: 0;
    transform: translateY(8px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

.action-card:hover {
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.08), 0 2px 4px rgba(0, 0, 0, 0.04);
  border-color: rgba(8, 145, 178, 0.3);
}

.action-card.collapsed {
  background: var(--color-bg-secondary);
}

.action-card.collapsed .card-header {
  background: linear-gradient(180deg, var(--color-bg) 0%, var(--color-border-light) 100%);
}

.action-card.dragging {
  opacity: 0.5;
  transform: scale(0.98);
  cursor: grabbing;
}

.action-card.dragOver {
  border-color: var(--color-primary);
  box-shadow: 0 0 0 2px rgba(74, 124, 138, 0.2);
}

.action-card.dragOver::before {
  content: '';
  position: absolute;
  top: -2px;
  left: 0;
  right: 0;
  height: 3px;
  background: var(--color-primary);
  border-radius: 2px;
}

.card-header {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  padding: 0.625rem 0.875rem;
  background: linear-gradient(180deg, var(--color-bg) 0%, var(--color-border-light) 100%);
  border-bottom: 1px solid var(--color-border);
  font-size: 0.8125rem;
  font-weight: 600;
  color: var(--color-text);
  cursor: grab;
  user-select: none;
  transition: background 0.2s;
}

.card-header:active {
  cursor: grabbing;
}

.card-header:hover {
  background: linear-gradient(180deg, var(--color-border-light) 0%, var(--color-border) 100%);
}

.card-header svg {
  width: 16px;
  height: 16px;
  color: var(--color-primary);
  flex-shrink: 0;
}

.collapse-icon {
  margin-left: auto;
  transition: transform 0.3s ease;
  transform: rotate(180deg);
}

.action-card.collapsed .collapse-icon {
  transform: rotate(0deg);
}

.card-body {
  padding: 0.5rem;
  display: flex;
  flex-direction: column;
  gap: 0.375rem;
  max-height: 500px;
  overflow: visible;
  transition: max-height 0.3s ease, padding 0.3s ease, opacity 0.3s ease;
}

.action-card.collapsed .card-body {
  max-height: 0;
  padding: 0;
  opacity: 0;
}

.action-buttons {
  display: flex;
  flex-direction: column;
  gap: 0.75rem;
}

.action-btn {
  display: flex;
  align-items: center;
  justify-content: flex-start;
  gap: 0.5rem;
  padding: 0.5rem 0.625rem;
  min-height: 38px;
  background: var(--color-bg-secondary);
  color: var(--color-text);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-md);
  font-size: 0.8125rem;
  font-weight: 500;
  cursor: pointer;
  transition: all var(--transition-normal);
  position: relative;
  transform-origin: center;
}

.action-btn svg {
  width: 16px;
  height: 16px;
  flex-shrink: 0;
}

.action-btn:active {
  transform: scale(0.95) translateY(0);
  transition: transform 0.08s ease-out;
}

.action-btn:not(:active) {
  transition: transform 0.2s cubic-bezier(0.34, 1.56, 0.64, 1);
}

.action-btn:hover {
  background: var(--color-border-light);
  border-color: var(--color-text-muted);
  transform: translateY(-1px);
}

/* Segmentation Status Bar */
.segment-status {
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
  padding: 0.5rem 0.625rem;
  border-radius: var(--radius-md);
  border: 1px solid var(--color-border);
  background: var(--color-bg);
  transition: all 0.3s ease;
}

.segment-status .status-row {
  display: flex;
  align-items: center;
  gap: 0.5rem;
}

.segment-status .status-indicator {
  width: 24px;
  height: 24px;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: 50%;
  flex-shrink: 0;
  transition: all 0.3s ease;
}

.segment-status .status-indicator svg {
  width: 14px;
  height: 14px;
}

.segment-status .status-info {
  display: flex;
  align-items: center;
  gap: 0.375rem;
  min-width: 0;
  flex: 1;
}

.segment-status .status-label {
  font-size: 0.75rem;
  font-weight: 600;
  line-height: 1;
  white-space: nowrap;
}

.segment-status .status-detail {
  font-size: 0.6875rem;
  opacity: 0.7;
  line-height: 1;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  min-width: 0;
  flex: 1;
}

.segment-status .status-progress {
  width: 100%;
  margin-top: 0.25rem;
}

.progress-bar {
  height: 8px;
  background: var(--color-border-light);
  border-radius: 4px;
  overflow: hidden;
  box-shadow: inset 0 1px 2px rgba(0, 0, 0, 0.1);
}

.progress-fill {
  height: 100%;
  min-width: 2%;
  background: var(--color-primary);
  border-radius: 4px;
  transition: width 0.2s ease;
}

/* Idle State */
.segment-status.idle {
  background: var(--color-bg);
  border-color: var(--color-border);
}

.segment-status.idle .status-indicator {
  background: var(--color-border-light);
  color: var(--color-text-muted);
}

.segment-status.idle .status-label {
  color: var(--color-text-secondary);
}

/* Running State */
.segment-status.running {
  background: var(--color-bg);
  border-color: var(--color-border);
}

.segment-status.running .status-indicator {
  background: var(--color-border-light);
  color: var(--color-text-secondary);
}

.segment-status.running .status-indicator .status-spin {
  animation: status-spin 1.5s linear infinite;
  transform-origin: center;
}

.segment-status.running .status-label {
  color: var(--color-text);
}

.segment-status.running .status-detail {
  color: var(--color-text-secondary);
}

/* Complete State */
.segment-status.complete {
  background: var(--color-bg);
  border-color: var(--color-border);
}

.segment-status.complete .status-indicator {
  background: var(--color-border-light);
  color: var(--color-text-secondary);
}

.segment-status.complete .status-label {
  color: var(--color-text);
}

.segment-status.complete .status-detail {
  color: var(--color-text-secondary);
}

@keyframes status-spin {
  from { transform: rotate(0deg); }
  to { transform: rotate(360deg); }
}

.download-btn.has-result {
  background: var(--color-bg-secondary);
  color: var(--color-text);
  border: 1px solid var(--color-border);
}

.download-btn.has-result:hover {
  background: var(--color-border-light);
  border-color: var(--color-text-muted);
  transform: translateY(-1px);
}

/* Disabled Button Styles */
.action-btn:disabled {
  opacity: 0.4 !important;
  cursor: not-allowed !important;
  pointer-events: none !important;
  background: var(--color-bg-secondary) !important;
  color: var(--color-text-muted) !important;
  border-color: var(--color-border) !important;
  box-shadow: none !important;
  animation: none !important;
}

.action-btn:disabled:hover {
  transform: none;
  background: var(--color-bg-secondary);
  border-color: var(--color-border);
}

.action-btn:disabled svg {
  opacity: 0.5;
}

/* Toggle Button Active State (shared) */
.toggle-btn-active {
  background: var(--color-primary);
  color: white;
  border-color: var(--color-primary);
}

.toggle-btn-active:hover {
  background: var(--color-primary-hover);
  transform: translateY(-1px);
  box-shadow: 0 4px 12px rgba(8, 145, 178, 0.3);
}

/* Toggle Button Disabled State (shared) */
.toggle-btn-disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.toggle-btn-disabled:hover {
  transform: none;
  background: var(--color-bg-secondary);
  border-color: var(--color-border);
}

/* Overlay Toggle Button */
.overlay-toggle-btn {
  background: var(--color-bg-secondary);
  color: var(--color-text);
  border: 1px solid var(--color-border);
}

/* Mask Only Toggle Button */
.mask-only-btn {
  background: var(--color-bg-secondary);
  color: var(--color-text);
  border: 1px solid var(--color-border);
}

.overlay-btn {
  background: var(--color-bg-secondary);
  color: var(--color-text);
  border: 1px solid var(--color-border);
}

.overlay-btn.active {
  background: linear-gradient(135deg, #6366f1 0%, #4f46e5 100%);
  color: white;
  border: none;
}

.overlay-btn.active:hover {
  background: linear-gradient(135deg, #4f46e5 0%, #4338ca 100%);
  transform: translateY(-2px);
}

.segment-progress {
  margin-top: 0.25rem;
  padding: 0.5rem;
  background: var(--color-bg);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-md);
}

.progress-bar {
  height: 6px;
  background: var(--color-border-light);
  border-radius: 3px;
  overflow: hidden;
}

.progress-fill {
  height: 100%;
  min-width: 2%;
  background: var(--color-primary);
  border-radius: 3px;
  transition: width 0.3s ease;
}

.progress-text {
  margin-top: 0.25rem;
  font-size: 0.75rem;
  color: var(--color-text-secondary);
  text-align: center;
}

/* Icon Animations on Hover */
.segment-btn:hover svg { animation: icon-rotate 0.5s ease; }
.implant-btn:hover svg { animation: icon-pulse-scale 0.5s ease; }
.patient-btn:hover svg { animation: icon-wiggle 0.4s ease; }
.export-btn:hover svg { animation: icon-slide-up 0.3s ease; }

/* Loading State */
.action-btn.is-loading {
  pointer-events: none;
  position: relative;
  color: transparent;
}

.action-btn.is-loading::after {
  content: '';
  position: absolute;
  width: 18px;
  height: 18px;
  border: 2px solid var(--color-border);
  border-top-color: var(--color-primary);
  border-radius: 50%;
  animation: btn-spinner 0.8s linear infinite;
}

.segment-btn:hover,
.patient-btn:hover,
.export-btn:hover {
  background: var(--color-border-light);
  border-color: var(--color-text-muted);
  transform: translateY(-1px);
}

.patient-buttons {
  display: flex;
  flex-direction: column;
  gap: 0.75rem;
  margin-top: 0.5rem;
  padding-top: 0.5rem;
  border-top: 1px solid var(--color-border-light);
}

/* Right Panel */
.right-panel {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
}

.viewer-container {
  flex: 1;
  display: flex;
  flex-direction: column;
  background: var(--color-bg-secondary);
  border-radius: 12px;
  border: 1px solid var(--color-border);
  box-shadow: 
    0 2px 4px rgba(0, 0, 0, 0.04),
    0 8px 16px rgba(0, 0, 0, 0.04);
  overflow: hidden;
}

/* View Toggle - Pill Segmented Control */
.view-toggle {
  display: flex;
  align-items: center;
  gap: 0.25rem;
  padding: 0.375rem;
  background: linear-gradient(180deg, var(--color-bg) 0%, var(--color-border-light) 100%);
  border-bottom: 1px solid var(--color-border);
  position: relative;
}

.toggle-btn {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 0.375rem;
  padding: 0.4375rem 0.75rem;
  background: transparent;
  border: 1px solid transparent;
  border-radius: var(--radius-full);
  font-size: 0.8125rem;
  font-weight: 500;
  color: var(--color-text-secondary);
  cursor: pointer;
  transition: all 0.2s ease;
  position: relative;
  z-index: 1;
}

.toggle-btn:hover {
  color: var(--color-text);
  background: rgba(255, 255, 255, 0.6);
}

.toggle-btn.active {
  background: var(--color-bg-secondary);
  color: var(--color-primary);
  font-weight: 600;
  box-shadow: 0 1px 4px rgba(0, 0, 0, 0.1), 0 1px 2px rgba(0, 0, 0, 0.06);
  border-color: rgba(8, 145, 178, 0.2);
}

.toggle-btn.small {
  padding: 0.3125rem 0.625rem;
  font-size: 0.75rem;
}

.toggle-spacer {
  flex: 1;
}

.toggle-btn svg {
  width: 16px;
  height: 16px;
}

/* Display Settings Panel */
.display-settings-panel {
  display: flex;
  flex-direction: row;
  align-items: center;
  gap: 0;
  padding: 0.625rem 1rem;
  margin-top: 0.5rem;
  background: var(--color-bg-secondary);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-lg);
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.06);
  animation: settings-fade-in 0.2s ease-out;
  flex-wrap: nowrap;
}

@keyframes settings-fade-in {
  from { opacity: 0; transform: translateY(-4px); }
  to { opacity: 1; transform: translateY(0); }
}

/* Implant Result Panel */
.implant-result-panel {
  background: var(--color-bg-secondary);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-lg);
  margin-top: 0.5rem;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.06);
  animation: settings-fade-in 0.2s ease-out;
}

.implant-result-panel.collapsed {
  margin-bottom: 0.5rem;
}

.implant-result-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 0.75rem 1rem;
  border-bottom: 1px solid var(--color-border);
  cursor: pointer;
}

.implant-result-header:hover {
  background: var(--color-bg-secondary);
}

.implant-result-header h3 {
  margin: 0;
  font-size: 0.9375rem;
  font-weight: 600;
  color: var(--color-text);
}

.panel-toggle-btn {
  background: none;
  border: none;
  padding: 0.25rem;
  cursor: pointer;
  color: var(--color-text-secondary);
}

.panel-toggle-btn:hover {
  color: var(--color-text);
}

.panel-toggle-btn svg {
  width: 18px;
  height: 18px;
}

.implant-result-content {
  padding: 1rem;
}

.result-status {
  padding: 0.5rem 0.75rem;
  border-radius: var(--radius-md);
  font-size: 0.875rem;
  font-weight: 500;
  margin-bottom: 0.75rem;
}

.result-status.success {
  background: color-mix(in srgb, var(--color-success) 15%, transparent);
  color: var(--color-success);
}

.result-status.warning {
  background: color-mix(in srgb, var(--color-warning) 15%, transparent);
  color: var(--color-warning);
}

.result-info {
  margin-bottom: 0.75rem;
}

.info-row {
  display: flex;
  justify-content: space-between;
  padding: 0.375rem 0;
  font-size: 0.8125rem;
  border-bottom: 1px solid var(--color-border-light);
}

.info-label {
  color: var(--color-text-secondary);
}

.info-value {
  color: var(--color-text);
  font-family: monospace;
  font-size: 0.75rem;
}

.issues-section {
  margin-top: 0.5rem;
  padding: 0.5rem;
  background: color-mix(in srgb, var(--color-warning) 15%, transparent);
  border-radius: var(--radius-md);
}

.issues-section h4 {
  margin: 0 0 0.25rem 0;
  font-size: 0.8125rem;
  color: var(--color-warning);
}

.issues-section ul {
  margin: 0;
  padding-left: 1.25rem;
  font-size: 0.8125rem;
  color: var(--color-warning);
}

.result-actions {
  display: flex;
  gap: 0.5rem;
  margin-top: 0.75rem;
}

.result-actions .action-btn {
  flex: 1;
  justify-content: center;
}

.result-actions .action-btn svg {
  width: 14px;
  height: 14px;
}

.setting-group {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  flex-shrink: 0;
}

.setting-divider {
  width: 1px;
  height: 24px;
  background: var(--color-border);
  margin: 0 0.75rem;
  flex-shrink: 0;
}

.setting-label {
  font-size: 0.75rem;
  font-weight: 600;
  color: var(--color-text-secondary);
  white-space: nowrap;
}

.setting-select {
  padding: 0.25rem 0.625rem;
  background: var(--color-bg);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-md);
  font-size: 0.75rem;
  color: var(--color-text);
  cursor: pointer;
  outline: none;
  transition: all 0.2s;
  min-width: 100px;
}

.setting-select:focus {
  border-color: var(--color-primary);
  box-shadow: 0 0 0 2px rgba(8, 145, 178, 0.1);
}

.setting-slider {
  width: 100px;
  height: 4px;
  accent-color: var(--color-primary);
  cursor: pointer;
}

.setting-value {
  min-width: 2.25rem;
  font-size: 0.75rem;
  font-family: 'SF Mono', 'Fira Code', monospace;
  color: var(--color-text);
  text-align: center;
  background: var(--color-bg);
  padding: 0.125rem 0.375rem;
  border-radius: var(--radius-sm);
}

.setting-toggle {
  display: flex;
  align-items: center;
  gap: 0.375rem;
  font-size: 0.75rem;
  color: var(--color-text-secondary);
  cursor: pointer;
  user-select: none;
  white-space: nowrap;
  padding: 0.25rem 0.5rem;
  border-radius: var(--radius-md);
  transition: all 0.15s;
}

.setting-toggle:hover {
  background: var(--color-bg);
  color: var(--color-text);
}

.setting-toggle input[type="checkbox"] {
  accent-color: var(--color-primary);
  width: 14px;
  height: 14px;
  cursor: pointer;
}

/* Mini Colorbar */
.colorbar-group {
  display: flex;
  align-items: center;
  gap: 0.5rem;
}

.mini-colorbar {
  width: 80px;
  height: 12px;
  border-radius: 3px;
  border: 1px solid var(--color-border);
  flex-shrink: 0;
  transition: opacity 0.2s ease, background 0.3s ease;
}

.mini-colorbar.hidden {
  opacity: 0.15;
}

/* Threshold Group */
.threshold-group {
  display: flex;
  align-items: center;
  gap: 0.5rem;
}

/* Crosshair Group */
.crosshair-group {
  display: flex;
  align-items: center;
  gap: 0.5rem;
}

.color-picker {
  width: 40px;
  height: 28px;
  padding: 0;
  border: 1px solid var(--color-border);
  border-radius: 4px;
  cursor: pointer;
  background: transparent;
}

.color-picker::-webkit-color-swatch-wrapper {
  padding: 2px;
}

.color-picker::-webkit-color-swatch {
  border-radius: 2px;
  border: none;
}

/* Canvas Wrapper */
.canvas-wrapper {
  flex: 1;
  position: relative;
  min-height: 0;
}

/* Empty State */
.empty-state {
  position: absolute;
  inset: 0;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 1.25rem;
  color: var(--color-text-muted);
  background: var(--color-bg);
  padding: 2rem;
}

.empty-drop-zone {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 1rem;
  padding: 2.5rem 2rem;
  border: 2px dashed var(--color-border);
  border-radius: var(--radius-xl);
  background: var(--color-bg-secondary);
  transition: all 0.2s ease;
  cursor: pointer;
  max-width: 320px;
  width: 100%;
}

.empty-drop-zone:hover {
  border-color: var(--color-primary);
  background: var(--color-primary-light);
}

.empty-drop-zone:hover .empty-icon {
  color: var(--color-primary);
  transform: scale(1.05);
}

.empty-icon {
  width: 80px;
  height: 80px;
  color: var(--color-border);
  transition: all 0.3s ease;
}

.empty-icon svg {
  width: 100%;
  height: 100%;
}

/* Empty State Floating Animation */
.empty-icon {
  animation: empty-float 3s ease-in-out infinite;
}

.empty-title {
  font-size: 1.125rem;
  font-weight: 600;
  color: var(--color-text-secondary);
  margin: 0;
  text-align: center;
}

.empty-desc {
  font-size: 0.875rem;
  color: var(--color-text-muted);
  margin: 0;
  text-align: center;
}

.empty-upload-btn {
  display: inline-flex;
  align-items: center;
  gap: 0.5rem;
  padding: 0.625rem 1.25rem;
  background: var(--color-primary);
  color: white;
  border: none;
  border-radius: var(--radius-md);
  font-size: 0.875rem;
  font-weight: 500;
  cursor: pointer;
  transition: all var(--transition-fast);
  margin-top: 0.5rem;
}

.empty-upload-btn:hover {
  background: var(--color-primary-hover);
  transform: translateY(-1px);
  box-shadow: var(--shadow-primary);
}

.empty-upload-btn svg {
  width: 18px;
  height: 18px;
}

.empty-hint {
  font-size: 0.75rem;
  color: var(--color-text-muted);
  text-align: center;
}

/* 3D Controls */
.viewer-controls {
  display: flex;
  align-items: center;
  gap: 1.5rem;
  padding: 0.75rem 1rem;
  background: var(--color-bg-secondary);
  border-top: 1px solid var(--color-border);
  flex-shrink: 0;
}

.slider-group {
  display: flex;
  align-items: center;
}

.slider-label {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  font-size: 0.8125rem;
  color: var(--color-text-secondary);
}

.slider {
  width: 120px;
  height: 4px;
}

/* Slider Thumb Glow Effect */
.slider::-webkit-slider-thumb {
  -webkit-appearance: none;
  appearance: none;
  width: 16px;
  height: 16px;
  background: var(--color-primary);
  border-radius: 50%;
  cursor: pointer;
  transition: box-shadow 0.15s ease, transform 0.15s ease;
  box-shadow: 0 1px 3px rgba(8, 145, 178, 0.3);
}

.slider::-webkit-slider-thumb:hover {
  transform: scale(1.15);
  box-shadow: 0 0 0 4px rgba(8, 145, 178, 0.15), 0 2px 6px rgba(8, 145, 178, 0.3);
}

.slider:active::-webkit-slider-thumb {
  box-shadow: 0 0 0 6px rgba(8, 145, 178, 0.25), 0 2px 8px rgba(8, 145, 178, 0.4);
  transform: scale(1.2);
}

.slider::-moz-range-thumb {
  width: 16px;
  height: 16px;
  background: var(--color-primary);
  border-radius: 50%;
  border: none;
  cursor: pointer;
  transition: box-shadow 0.15s ease, transform 0.15s ease;
  box-shadow: 0 1px 3px rgba(8, 145, 178, 0.3);
}

.slider::-moz-range-thumb:hover {
  transform: scale(1.15);
  box-shadow: 0 0 0 4px rgba(8, 145, 178, 0.15), 0 2px 6px rgba(8, 145, 178, 0.3);
}

.slider:active::-moz-range-thumb {
  box-shadow: 0 0 0 6px rgba(8, 145, 178, 0.25), 0 2px 8px rgba(8, 145, 178, 0.4);
}

.slider-value {
  min-width: 2.5rem;
  font-size: 0.75rem;
  font-variant-numeric: tabular-nums;
  text-align: right;
}

.reset-button {
  display: flex;
  align-items: center;
  gap: 0.375rem;
  padding: 0.5rem 0.75rem;
  font-size: 0.8125rem;
  font-weight: 500;
  color: var(--color-text-secondary);
  background: transparent;
  border: 1px solid var(--color-border);
  border-radius: var(--radius-md);
  cursor: pointer;
  transition: all var(--transition-fast);
  margin-left: auto;
}

.reset-button:hover {
  color: var(--color-text);
  background: var(--color-border-light);
  border-color: var(--color-text-muted);
}

.reset-button svg {
  width: 16px;
  height: 16px;
}

/* Direction Presets */
.direction-presets {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 4px;
  margin-right: 1rem;
}

.preset-btn {
  padding: 4px 8px;
  border: 1px solid var(--color-border);
  border-radius: var(--radius-sm);
  background: var(--color-bg);
  color: var(--color-text);
  cursor: pointer;
  font-size: 0.75rem;
  transition: all var(--transition-fast);
}

.preset-btn:hover {
  background: var(--color-primary);
  color: white;
  border-color: var(--color-primary);
}

/* Position Bar */
.position-bar {
  position: absolute;
  bottom: 0;
  left: 0;
  right: 0;
  padding: 4px 12px;
  background: rgba(0, 0, 0, 0.6);
  color: white;
  font-size: 0.75rem;
  font-family: monospace;
  z-index: 10;
}

/* Opacity Control */
.opacity-control {
  padding: 0.375rem 0.5rem;
  background: var(--color-bg-secondary);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-lg);
}

.opacity-control.disabled {
  opacity: 0.5;
  pointer-events: none;
}

.opacity-label {
  display: flex;
  align-items: center;
  gap: 0.375rem;
  font-size: 0.75rem;
  color: var(--color-text-secondary);
}

.opacity-slider {
  flex: 1;
  height: 4px;
}

.opacity-value {
  min-width: 2.5rem;
  font-size: 0.75rem;
  font-variant-numeric: tabular-nums;
  text-align: right;
}

/* Modal Styles */
.modal-overlay {
  position: fixed;
  inset: 0;
  background: rgba(0, 0, 0, 0.5);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 1000;
  animation: overlay-fade-in 0.2s ease-out;
}

@keyframes overlay-fade-in {
  from { opacity: 0; }
  to { opacity: 1; }
}

.modal-content {
  background: var(--color-bg-secondary);
  border-radius: 12px;
  box-shadow: 0 20px 60px rgba(0, 0, 0, 0.2);
  max-width: 90vw;
  max-height: 90vh;
  overflow: hidden;
  display: flex;
  flex-direction: column;
  animation: modal-enter 0.25s cubic-bezier(0.34, 1.56, 0.64, 1);
}

.patient-form-modal {
  width: 700px;
}

.implant-detail-modal {
  width: 500px;
}

.detail-grid {
  display: flex;
  flex-direction: column;
  gap: 1rem;
}

.detail-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 0.75rem 1rem;
  background: var(--color-bg-secondary);
  border-radius: 8px;
}

.detail-label {
  font-weight: 500;
  color: var(--color-text-secondary);
}

.detail-value {
  font-family: monospace;
  color: var(--color-text);
}

.detail-item.clickable {
  cursor: pointer;
  transition: background 0.2s, transform 0.1s;
}

.detail-item.clickable:hover {
  background: var(--color-bg-tertiary);
  transform: translateX(4px);
}

.detail-item.clickable .detail-value {
  color: var(--color-primary);
}

.implant-dropdown {
  display: flex;
  align-items: center;
  gap: 0;
  position: relative;
  flex-wrap: wrap;
}

.implant-dropdown .action-btn {
  border-radius: 8px 0 0 8px;
}

.dropdown-toggle {
  width: 36px;
  height: 44px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: var(--color-bg);
  border: 1px solid var(--color-border);
  border-left: none;
  border-radius: 0 8px 8px 0;
  cursor: pointer;
  transition: background 0.2s;
}

.implant-sub-buttons {
  width: 100%;
  display: flex;
  flex-direction: column;
  gap: 0;
  margin-top: 0.25rem;
}

.dropdown-toggle:hover {
  background: var(--color-bg-secondary);
}

.dropdown-toggle svg {
  width: 18px;
  height: 18px;
}

.dropdown-item {
  /* Inherits from .action-btn */
}

.dropdown-item svg {
  width: 16px;
  height: 16px;
  flex-shrink: 0;
}

.search-dialog {
  width: 450px;
}

.modal-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 1rem 1.5rem;
  border-bottom: 1px solid var(--color-border);
}

.modal-title {
  font-size: 1.25rem;
  font-weight: 600;
  color: var(--color-text);
  margin: 0;
}

.modal-actions {
  display: flex;
  gap: 0.5rem;
}

.modal-btn {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 32px;
  height: 32px;
  border: none;
  background: transparent;
  border-radius: var(--radius-md);
  color: var(--color-text-secondary);
  cursor: pointer;
  transition: all var(--transition-fast);
}

.modal-btn:hover {
  background: var(--color-border-light);
  color: var(--color-text);
}

.modal-btn svg {
  width: 20px;
  height: 20px;
}

.modal-body {
  padding: 1.5rem;
  overflow-y: auto;
  flex: 1;
}

.modal-footer {
  display: flex;
  justify-content: flex-end;
  gap: 0.75rem;
  padding: 1rem 1.5rem;
  border-top: 1px solid var(--color-border);
}

/* Form Styles */
.form-row {
  display: flex;
  gap: 1rem;
  margin-bottom: 1rem;
}

.form-group {
  flex: 1;
  margin-bottom: 1rem;
}

.form-label {
  display: block;
  font-size: 0.875rem;
  font-weight: 500;
  color: var(--color-text);
  margin-bottom: 0.5rem;
}

.form-label.required::after {
  content: '*';
  color: var(--color-error);
  margin-left: 0.25rem;
}

.form-input,
.form-textarea {
  width: 100%;
  padding: 0.625rem 0.875rem;
  border: 1px solid var(--color-border);
  border-radius: var(--radius-md);
  font-size: 0.9375rem;
  color: var(--color-text);
  background: var(--color-bg-secondary);
  transition: all var(--transition-fast);
}

.form-input:focus,
.form-textarea:focus {
  outline: none;
  border-color: var(--color-primary);
  box-shadow: 0 0 0 3px rgba(8, 145, 178, 0.1);
}

.form-textarea {
  resize: vertical;
  min-height: 80px;
}

.upload-box {
  position: relative;
  margin-bottom: 0.75rem;
}

.file-input {
  position: absolute;
  inset: 0;
  opacity: 0;
  cursor: pointer;
}

.upload-placeholder {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 0.5rem;
  padding: 1.5rem;
  border: 2px dashed var(--color-border);
  border-radius: var(--radius-md);
  color: var(--color-text-muted);
  transition: all var(--transition-fast);
}

.upload-placeholder:hover {
  border-color: var(--color-primary);
  color: var(--color-primary);
}

.upload-placeholder svg {
  width: 32px;
  height: 32px;
}

.upload-placeholder span {
  font-size: 0.875rem;
}

.image-preview {
  position: relative;
  display: inline-block;
}

.image-preview img {
  max-width: 100%;
  max-height: 200px;
  border-radius: var(--radius-md);
  border: 1px solid var(--color-border);
}

.remove-image {
  position: absolute;
  top: -8px;
  right: -8px;
  width: 24px;
  height: 24px;
  border-radius: 50%;
  background: var(--color-error);
  color: white;
  border: none;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 16px;
  line-height: 1;
}

.remove-image:hover {
  background: var(--color-error);
  opacity: 0.9;
}

.export-dialog {
  width: 400px;
}

.export-options {
  display: flex;
  flex-direction: column;
  gap: 0.75rem;
}

.export-option {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  padding: 0.75rem 1rem;
  border: 1px solid var(--color-border);
  border-radius: var(--radius-md);
  cursor: pointer;
  transition: all var(--transition-fast);
}

.export-option:hover {
  background: var(--color-bg-secondary);
  border-color: var(--color-primary);
}

.export-option input[type="radio"] {
  width: 18px;
  height: 18px;
  accent-color: var(--color-primary);
}

.export-label {
  font-size: 0.9375rem;
  color: var(--color-text);
}

/* Search Dialog */
.search-input-wrapper {
  position: relative;
  display: flex;
  align-items: center;
}

.search-icon {
  position: absolute;
  left: 1rem;
  width: 20px;
  height: 20px;
  color: var(--color-text-muted);
}

.search-input {
  width: 100%;
  padding: 0.875rem 1rem 0.875rem 3rem;
  border: 1px solid var(--color-border);
  border-radius: var(--radius-lg);
  font-size: 1rem;
  color: var(--color-text);
  background: var(--color-bg-secondary);
  transition: all var(--transition-fast);
}

.search-input::placeholder {
  color: var(--color-text-muted);
}

.search-input:focus {
  outline: none;
  border-color: var(--color-primary);
  box-shadow: 0 0 0 3px rgba(8, 145, 178, 0.1);
}

/* Search Result Dialog */
.search-result-dialog {
  width: 500px;
}

.no-results {
  text-align: center;
  padding: 2rem;
  color: var(--color-text-muted);
}

.result-list {
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
}

.result-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0.875rem 1rem;
  border: 1px solid var(--color-border);
  border-radius: var(--radius-md);
  cursor: pointer;
  transition: all var(--transition-fast);
}

.result-item:hover {
  background: var(--color-border-light);
  border-color: var(--color-primary);
}

.patient-info {
  display: flex;
  flex-direction: column;
  gap: 0.25rem;
}

.patient-name {
  font-size: 1rem;
  font-weight: 600;
  color: var(--color-text);
}

.patient-detail {
  font-size: 0.875rem;
  color: var(--color-text-secondary);
}

.double-click-hint {
  font-size: 0.75rem;
  color: var(--color-text-muted);
}

/* Patient Record Modal */
.patient-record-modal {
  width: 500px;
}

.record-header {
  display: flex;
  align-items: center;
  gap: 1rem;
  padding-bottom: 1.5rem;
  border-bottom: 1px solid var(--color-border);
  margin-bottom: 1.5rem;
}

.record-avatar {
  width: 64px;
  height: 64px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: var(--color-border-light);
  border-radius: 50%;
  color: var(--color-primary);
}

.record-avatar svg {
  width: 32px;
  height: 32px;
}

.record-basic {
  flex: 1;
}

.record-name {
  font-size: 1.5rem;
  font-weight: 600;
  color: var(--color-text);
  margin: 0 0 0.25rem 0;
}

.record-meta {
  font-size: 1rem;
  color: var(--color-text-secondary);
  margin: 0;
}

.record-details {
  display: flex;
  flex-direction: column;
  gap: 1rem;
}

.record-section {
  display: flex;
  flex-direction: column;
  gap: 0.375rem;
}

.record-label {
  font-size: 0.875rem;
  font-weight: 500;
  color: var(--color-text-secondary);
}

.record-value {
  font-size: 1rem;
  color: var(--color-text);
  margin: 0;
  padding: 0.625rem 0.875rem;
  background: var(--color-bg-secondary);
  border-radius: var(--radius-md);
}

/* Buttons */
.btn {
  padding: 0.625rem 1.25rem;
  border-radius: var(--radius-md);
  font-size: 0.9375rem;
  font-weight: 500;
  cursor: pointer;
  transition: all var(--transition-fast);
}

.btn-cancel {
  background: var(--color-bg-secondary);
  border: 1px solid var(--color-border);
  color: var(--color-text);
}

.btn-cancel:hover {
  background: var(--color-border-light);
}

.btn-confirm {
  background: var(--color-primary);
  border: 1px solid var(--color-primary);
  color: white;
}

.btn-confirm:hover {
  background: var(--color-primary-hover);
}

.btn-secondary {
  background: var(--color-bg-secondary);
  border: 1px solid var(--color-border);
  color: var(--color-text);
  display: flex;
  align-items: center;
  gap: 0.5rem;
}

.btn-secondary:hover {
  background: var(--color-border-light);
}

.btn-secondary:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.btn-secondary svg {
  width: 16px;
  height: 16px;
}

.btn-primary {
  background: var(--color-primary);
  border: 1px solid var(--color-primary);
  color: white;
  display: flex;
  align-items: center;
  gap: 0.5rem;
}

.btn-primary:hover {
  background: var(--color-primary-hover);
}

.btn-primary:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.btn-primary svg {
  width: 16px;
  height: 16px;
}

/* Responsive */
@media (max-width: 1024px) {
  .left-panel {
    width: 180px;
  }
}

@media (max-width: 768px) {
  .viewer-main {
    flex-direction: column;
    padding: 0.75rem;
  }
  
  .left-panel {
    width: 100%;
    flex-direction: row;
    height: auto;
    gap: 0.5rem;
  }
  
  .action-buttons {
    width: 100%;
    flex-direction: row;
    flex-wrap: wrap;
    gap: 0.5rem;
  }
  
  .action-btn {
    flex: 1;
    min-width: 120px;
    padding: 0.75rem 0.5rem;
    font-size: 0.875rem;
  }
  
  .right-panel {
    min-height: 400px;
  }

  .viewer-controls {
    flex-wrap: wrap;
    gap: 0.75rem;
  }

  .slider {
    width: 80px;
  }
  
  .header-upload-btn .upload-text {
    display: none;
  }
  
  .header-upload-btn {
    padding: 0.5rem;
  }
  
  .file-tabs {
    max-width: 200px;
  }
}

@media (max-width: 640px) {
  .file-name {
    display: none;
  }
  
  .left-panel {
    flex-direction: column;
  }
  
  .action-buttons {
    width: 100%;
  }
  
  .header-upload-btn .upload-text {
    display: none;
  }
  
  .file-tabs {
    max-width: 150px;
  }
  
  .tab-name {
    max-width: 60px;
  }
  
  .action-btn {
    padding: 0.625rem 0.5rem;
    font-size: 0.8125rem;
  }
  
  .action-btn svg {
    width: 18px;
    height: 18px;
  }

  .view-toggle {
    padding: 0.5rem;
  }

  .toggle-btn {
    padding: 0.375rem 0.625rem;
    font-size: 0.75rem;
  }

  .toggle-btn span {
    display: none;
  }
}

/* Toast Notification Styles */
.toast-container {
  position: fixed;
  top: 1rem;
  right: 1rem;
  z-index: 2000;
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
}

.toast {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  padding: 0.875rem 1rem;
  background: var(--color-bg-secondary);
  border-radius: var(--radius-lg);
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.15), 0 2px 4px rgba(0, 0, 0, 0.1);
  min-width: 280px;
  max-width: 400px;
  animation: toast-slide-in 0.3s ease-out;
}

.toast.is-hiding {
  animation: toast-fade-out 0.25s ease-in forwards;
}

@keyframes toast-slide-in {
  from {
    opacity: 0;
    transform: translateX(100%);
  }
  to {
    opacity: 1;
    transform: translateX(0);
  }
}

@keyframes toast-fade-out {
  from {
    opacity: 1;
    transform: translateX(0);
  }
  to {
    opacity: 0;
    transform: translateX(20px);
  }
}

.toast-icon {
  width: 20px;
  height: 20px;
  flex-shrink: 0;
}

.toast-message {
  flex: 1;
  font-size: 0.875rem;
  color: var(--color-text);
}

.toast-close {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 24px;
  height: 24px;
  border: none;
  background: transparent;
  border-radius: var(--radius-sm);
  color: var(--color-text-muted);
  cursor: pointer;
  transition: all var(--transition-fast);
  flex-shrink: 0;
}

.toast-close:hover {
  background: var(--color-border-light);
  color: var(--color-text);
}

/* Toast Variants */
.toast.toast-success {
  border-left: 4px solid var(--color-success);
}

.toast.toast-success .toast-icon {
  color: var(--color-success);
}

.toast.toast-error {
  border-left: 4px solid var(--color-error);
}

.toast.toast-error .toast-icon {
  color: var(--color-error);
}

.toast.toast-warning {
  border-left: 4px solid var(--color-warning);
}

.toast.toast-warning .toast-icon {
  color: var(--color-warning);
}

.toast.toast-info {
  border-left: 4px solid var(--color-primary);
}

.toast.toast-info .toast-icon {
  color: var(--color-primary);
}

/* ==================== Chat Floating Window ==================== */
.chat-float-overlay {
  position: fixed;
  inset: 0;
  z-index: 1000;
  pointer-events: none;
}

.chat-float-window {
  position: absolute;
  width: 420px;
  max-width: calc(100vw - 40px);
  height: 520px;
  max-height: calc(100vh - 80px);
  background: var(--color-bg-secondary);
  border-radius: 20px;
  box-shadow: 
    0 25px 50px -12px rgba(0, 0, 0, 0.25),
    0 12px 24px -8px rgba(0, 0, 0, 0.15),
    0 0 0 1px rgba(0, 0, 0, 0.03);
  display: flex;
  flex-direction: column;
  overflow: hidden;
  pointer-events: auto;
  animation: chat-slide-up 0.4s cubic-bezier(0.16, 1, 0.3, 1);
}

@keyframes chat-slide-up {
  0% {
    opacity: 0;
    transform: translateY(16px) scale(0.96);
  }
  100% {
    opacity: 1;
    transform: translateY(0) scale(1);
  }
}

.chat-float-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 1rem 1.25rem;
  background: linear-gradient(135deg, #06b6d4 0%, #0891b2 100%);
  cursor: grab;
  user-select: none;
  flex-shrink: 0;
}

.chat-float-header:active {
  cursor: grabbing;
}

.chat-float-title {
  display: flex;
  align-items: center;
  gap: 0.625rem;
  font-weight: 600;
  color: white;
  font-size: 1rem;
  letter-spacing: 0.01em;
}

.chat-float-title svg {
  width: 22px;
  height: 22px;
  color: white;
  opacity: 0.9;
}

.chat-float-close {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 32px;
  height: 32px;
  border: none;
  background: rgba(255, 255, 255, 0.15);
  border-radius: 10px;
  color: white;
  cursor: pointer;
  transition: all 0.2s ease;
}

.chat-float-close:hover {
  background: rgba(255, 255, 255, 0.25);
  transform: scale(1.05);
}

.chat-float-close svg {
  width: 18px;
  height: 18px;
}

.chat-header-actions {
  display: flex;
  align-items: center;
  gap: 0.375rem;
}

.chat-header-btn {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 32px;
  height: 32px;
  border: none;
  background: rgba(255, 255, 255, 0.15);
  border-radius: 10px;
  color: white;
  cursor: pointer;
  transition: all 0.2s ease;
}

.chat-header-btn:hover {
  background: rgba(255, 255, 255, 0.25);
  transform: scale(1.05);
}

.chat-header-btn svg {
  width: 18px;
  height: 18px;
}

.chat-float-messages {
  flex: 1;
  overflow-y: auto;
  padding: 1rem;
  background: var(--color-bg);
  display: flex;
  flex-direction: column;
}

.chat-float-input {
  display: flex;
  gap: 0.75rem;
  padding: 1rem 1.25rem;
  border-top: 1px solid var(--color-border);
  background: var(--color-bg-secondary);
  flex-shrink: 0;
}

/* Chat shared styles */
.chat-empty {
  height: 100%;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  color: var(--color-text-muted);
  gap: 1rem;
}

.chat-empty svg {
  width: 56px;
  height: 56px;
  opacity: 0.4;
}

.chat-empty p {
  font-size: 0.9375rem;
  margin: 0;
  font-weight: 500;
}

.message-list {
  display: flex;
  flex-direction: column;
  gap: 1.25rem;
}

.message {
  display: flex;
  gap: 0.625rem;
  max-width: 88%;
  animation: message-fade-in 0.3s ease;
}

@keyframes message-fade-in {
  from {
    opacity: 0;
    transform: translateY(8px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

.message.user {
  flex-direction: row-reverse;
  margin-left: auto;
}

.message-avatar {
  width: 36px;
  height: 36px;
  border-radius: 50%;
  flex-shrink: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
}

.message.user .message-avatar {
  background: linear-gradient(135deg, var(--color-primary) 0%, var(--color-secondary) 100%);
}

.message.assistant .message-avatar {
  background: linear-gradient(135deg, var(--color-secondary) 0%, var(--color-primary) 100%);
}

.message-avatar svg {
  width: 18px;
  height: 18px;
  color: white;
}

.message-wrapper {
  display: flex;
  flex-direction: column;
  gap: 0.25rem;
}

.message-time {
  font-size: 0.6875rem;
  color: var(--color-text-muted);
  padding: 0 0.25rem;
}

.message.user .message-time {
  text-align: right;
}

.message-content {
  padding: 0.875rem 1.125rem;
  border-radius: 18px;
  font-size: 0.9375rem;
  line-height: 1.6;
  white-space: pre-wrap;
  word-break: break-word;
}

.message.user .message-content {
  background: linear-gradient(135deg, #06b6d4 0%, #0891b2 100%);
  color: white;
  border-bottom-right-radius: 6px;
}

.message.assistant .message-content {
  background: var(--color-bg-secondary);
  color: var(--color-text);
  border: 1px solid var(--color-border);
  border-bottom-left-radius: 6px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
}

.message.loading .message-content {
  display: flex;
  align-items: center;
  min-height: 44px;
  padding: 1rem 1.25rem;
}

.typing-indicator {
  display: flex;
  gap: 5px;
}

.typing-indicator span {
  width: 8px;
  height: 8px;
  background: linear-gradient(135deg, #06b6d4 0%, #ec4899 100%);
  border-radius: 50%;
  animation: typing-bounce 1.4s ease-in-out infinite;
}

.typing-indicator span:nth-child(2) {
  animation-delay: 0.2s;
}

.typing-indicator span:nth-child(3) {
  animation-delay: 0.4s;
}

@keyframes typing-bounce {
  0%, 60%, 100% {
    transform: translateY(0);
    opacity: 0.5;
  }
  30% {
    transform: translateY(-6px);
    opacity: 1;
  }
}

.chat-input {
  flex: 1;
  padding: 0.875rem 1rem;
  border: 1.5px solid var(--color-border);
  border-radius: 14px;
  font-size: 0.9375rem;
  font-family: inherit;
  resize: none;
  outline: none;
  transition: all 0.2s ease;
  max-height: 100px;
  min-height: 48px;
  line-height: 1.5;
  background: var(--color-bg);
  color: var(--color-text);
}

.chat-input:focus {
  border-color: var(--color-primary);
  background: var(--color-bg);
  box-shadow: 0 0 0 4px color-mix(in srgb, var(--color-primary) 20%, transparent);
}

.chat-send-btn {
  width: 48px;
  height: 48px;
  background: linear-gradient(135deg, #06b6d4 0%, #0891b2 100%);
  color: white;
  border: none;
  border-radius: 14px;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: all 0.2s ease;
  flex-shrink: 0;
  box-shadow: 0 2px 8px rgba(6, 182, 212, 0.3);
}

.chat-send-btn:hover:not(:disabled) {
  transform: translateY(-2px);
  box-shadow: 0 4px 12px rgba(6, 182, 212, 0.4);
}

.chat-send-btn:active:not(:disabled) {
  transform: translateY(0);
}

.chat-send-btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
  box-shadow: none;
}

.chat-send-btn svg {
  width: 20px;
  height: 20px;
}

/* Implant Planning Dialog */
.implant-dialog {
  width: 520px;
  max-height: 85vh;
}

.implant-side-selector {
  margin-bottom: 1rem;
}

.implant-source-selector {
  margin-bottom: 1rem;
}

.implant-file-upload {
  margin-bottom: 1rem;
}

.file-upload-label {
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 1rem;
  border: 1px dashed var(--color-border);
  border-radius: var(--radius-md);
  cursor: pointer;
  background: var(--color-bg-secondary);
  transition: all var(--transition-fast);
}

.file-upload-label:hover {
  border-color: var(--color-primary);
  background: var(--color-bg);
}

.file-input {
  display: none;
}

.file-upload-label span {
  font-size: 0.875rem;
  color: var(--color-text-secondary);
}

.selected-file {
  margin-top: 0.5rem;
  padding: 0.5rem;
  background: var(--color-bg-secondary);
  border-radius: var(--radius-md);
  font-size: 0.8125rem;
  color: var(--color-text-secondary);
}

.side-label {
  display: block;
  font-size: 0.8125rem;
  font-weight: 600;
  color: var(--color-text-secondary);
  margin-bottom: 0.5rem;
}

.side-options {
  display: flex;
  gap: 0.5rem;
}

.side-option {
  flex: 1;
  padding: 0.625rem 1rem;
  background: var(--color-bg-secondary);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-md);
  font-size: 0.875rem;
  font-weight: 500;
  color: var(--color-text);
  cursor: pointer;
  transition: all 0.2s ease;
}

.side-option:hover {
  background: var(--color-border-light);
  border-color: var(--color-text-muted);
}

.side-option.active {
  background: var(--color-primary);
  color: white;
  border-color: var(--color-primary);
}

.implant-plan-btn {
  width: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 0.5rem;
  padding: 0.75rem 1.5rem;
  background: var(--color-primary);
  color: white;
  border: none;
  border-radius: var(--radius-md);
  font-size: 0.875rem;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.2s ease;
  margin-bottom: 1rem;
}

.implant-plan-btn:hover:not(:disabled) {
  background: var(--color-primary-hover);
  transform: translateY(-1px);
  box-shadow: 0 4px 12px rgba(8, 145, 178, 0.3);
}

.implant-plan-btn:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.implant-plan-btn svg {
  width: 18px;
  height: 18px;
}

.implant-plan-btn .spin-icon {
  animation: status-spin 1.5s linear infinite;
  transform-origin: center;
}

.implant-loading {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 0.75rem;
  padding: 1.5rem 0;
  color: var(--color-text-secondary);
  font-size: 0.875rem;
}

.loading-dots {
  display: flex;
  gap: 0.375rem;
}

.loading-dots span {
  width: 8px;
  height: 8px;
  background: var(--color-primary);
  border-radius: 50%;
  animation: loading-bounce 1.4s ease-in-out infinite both;
}

.loading-dots span:nth-child(1) { animation-delay: -0.32s; }
.loading-dots span:nth-child(2) { animation-delay: -0.16s; }

@keyframes loading-bounce {
  0%, 80%, 100% { transform: scale(0); opacity: 0.5; }
  40% { transform: scale(1); opacity: 1; }
}

.implant-result {
  margin-top: 0.5rem;
}

.result-success,
.result-error {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  padding: 0.75rem 1rem;
  border-radius: var(--radius-md);
  margin-bottom: 1rem;
}

.result-success {
  background: color-mix(in srgb, var(--color-success) 15%, transparent);
  border: 1px solid color-mix(in srgb, var(--color-success) 30%, transparent);
}

.result-error {
  background: color-mix(in srgb, var(--color-error) 15%, transparent);
  border: 1px solid color-mix(in srgb, var(--color-error) 30%, transparent);
}

.result-icon {
  width: 32px;
  height: 32px;
  flex-shrink: 0;
}

.result-icon.success {
  color: var(--color-success);
}

.result-icon.error {
  color: var(--color-error);
}

.result-icon svg {
  width: 100%;
  height: 100%;
}

.result-message {
  font-size: 0.875rem;
  font-weight: 500;
}

.result-success .result-message {
  color: var(--color-success);
}

.result-error .result-message {
  color: var(--color-error);
}

.implant-data {
  border: 1px solid var(--color-border);
  border-radius: var(--radius-md);
  overflow: hidden;
}

.coord-grid {
  padding: 0.75rem;
}

.coord-row {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  padding: 0.5rem 0;
  border-bottom: 1px solid var(--color-border-light);
}

.coord-row:last-child {
  border-bottom: none;
}

.coord-label {
  font-size: 0.75rem;
  font-weight: 600;
  color: var(--color-text-secondary);
  white-space: nowrap;
}

.coord-value {
  font-size: 0.75rem;
  font-family: 'SF Mono', 'Fira Code', monospace;
  color: var(--color-text);
  text-align: right;
  word-break: break-all;
}

.implant-issues {
  padding: 0.75rem;
  background: color-mix(in srgb, var(--color-warning) 10%, transparent);
  border-top: 1px solid color-mix(in srgb, var(--color-warning) 30%, transparent);
}

.issues-title {
  display: flex;
  align-items: center;
  gap: 0.375rem;
  font-size: 0.8125rem;
  font-weight: 600;
  color: var(--color-warning);
  margin-bottom: 0.5rem;
}

.issues-title svg {
  width: 16px;
  height: 16px;
}

.issues-list {
  list-style: none;
  padding: 0;
  margin: 0;
}

.issues-list li {
  font-size: 0.75rem;
  color: var(--color-text-secondary);
  padding: 0.25rem 0;
  padding-left: 1rem;
  position: relative;
}

.issues-list li::before {
  content: '•';
  position: absolute;
  left: 0;
  color: var(--color-warning);
  font-weight: bold;
}

/* ==================== DARK MODE OVERRIDES ==================== */
[data-theme="dark"] .viewer-main {
  background: var(--color-bg);
}

[data-theme="dark"] .issues-list li {
  color: var(--color-text);
}

[data-theme="dark"] .issues-list li::before {
  color: var(--color-warning);
}

[data-theme="dark"] .tab-close:hover {
  background: color-mix(in srgb, var(--color-error) 15%, transparent);
}

[data-theme="dark"] .clear-button:hover {
  background: color-mix(in srgb, var(--color-error) 15%, transparent);
}

[data-theme="dark"] .chat-float-window {
  background: var(--color-bg-secondary);
}

[data-theme="dark"] .chat-float-close {
  background: rgba(255, 255, 255, 0.1);
}

[data-theme="dark"] .chat-float-close:hover {
  background: rgba(255, 255, 255, 0.2);
}
</style>