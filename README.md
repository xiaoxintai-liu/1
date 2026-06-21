# 🦷 分割 + 种植钉植入

[![Vue 3](https://img.shields.io/badge/Vue-3-%234FC08D?style=flat&logo=vue.js)](https://vuejs.org/) 
[![TypeScript](https://img.shields.io/badge/TypeScript--%233178C6?style=flat&logo=typescript)](https://www.typescriptlang.org/)
[![Python](https://img.shields.io/badge/Python--3776AB?style=flat&logo=python)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115.0-%23009688?style=flat&logo=fastapi)](https://fastapi.tiangolo.com/)
[![nnUNet](https://img.shields.io/badge/nnUNet-v2-blue?style=flat)](https://github.com/MIC-DKFZ/nnUNet)

利用深度学习技术实现口腔种植钉植入位置的自动确定。

---

## 👥 代码提交流流程（vscode中也提供了可视化操作）

### 1. 安装 Git

访问 https://git-scm.com 下载安装包，安装完成后在终端验证：
```bash
git --version
```

### 2. 克隆项目

```bash
git clone https://github.com/zhujie007/26com.git
cd 26com
```

### 3. 创建并切换到新分支

```bash
git checkout -b your-feature-name
```

### 4. 在新分支上修改代码

修改完成后，查看修改状态：
```bash
git status
```

### 5. 提交更改

```bash
git add .
git commit -m "描述你的修改内容"
```

### 6. 推送到远程仓库

```bash
git push origin your-feature-name
```

### 7. 创建 Pull Request

1. 打开 GitHub 仓库页面：https://github.com/zhujie007/26com
2. 系统会提示你创建 Pull Request
3. 填写标题和描述，提交请求

---

## 📋 项目简介

本项目基于 **nnU-Net v2** 深度学习分割网络，对 CBCT（锥形束 CT）医学影像进行自动分割，并结合算法确定最佳的种植钉植入位置。

### 🔑 关键词

| 关键词 | 说明 |
|--------|------|
| 医学图像分割 | 利用深度学习自动识别 CT 影像中的解剖结构 |
| CBCT | 锥形束 CT，口腔种植常用影像学检查 |
| 微种植钉 | 口腔正畸用临时支抗种植体 |

## 🏗️ 技术架构（vue+fastapi）

```
┌─────────────────────────────────────────────────────────────┐
│                        前端 (Vue 3)                         │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐  │
│  │ Landing  │  │  Login   │  │ Viewer   │  │  Design  │  │
│  │  落地页   │  │  登录页   │  │ 影像查看器 │  │  设计页   │  │
│  └──────────┘  └──────────┘  └──────────┘  └──────────┘  │
│                                                             │
│              🔬 Niivue (医学影像渲染引擎)                    │
└─────────────────────────────────────────────────────────────┘
                                │
                                ▼
┌─────────────────────────────────────────────────────────────┐
│                      后端 (FastAPI)                         │
│  ┌──────────────────────────────────────────────────────┐  │
│  │    nnU-Net v2 分割模型 + 种植钉定位 + AI 问答        │  │
│  └──────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
```

### 📁 项目结构

```
computer_competition/
├── assets/                    # 项目静态资源
│   └── *.png                  # 示意图
├── frontend/                  # Vue 3 前端应用
│   ├── src/
│   │   ├── main.ts            # 应用入口
│   │   ├── App.vue            # 根组件
│   │   ├── style.css          # 全局样式
│   │   ├── router/            # 路由配置
│   │   ├── views/             # 页面视图
│   │   │   ├── LandingView.vue
│   │   │   ├── StartView.vue
│   │   │   ├── ViewerView.vue
│   │   │   ├── DesignView.vue
│   │   │   └── HelpView.vue
│   │   └── components/        # 组件
│   │       ├── NiiViewer.vue  # Niivue 核心组件
│   │       └── LoginModal.vue # 登录弹窗
│   ├── package.json
│   └── vite.config.ts
├── backend/                   # FastAPI 后端服务
│   ├── app/
│   │   ├── main.py           # FastAPI 应用主文件
│   │   ├── config.py         # 配置文件
│   │   ├── schemas.py       # Pydantic 数据模型
│   │   ├── utils.py         # 工具函数
│   │   ├── routers/         # API 路由
│   │   │   ├── predict.py   # 分割预测
│   │   │   ├── progress.py  # 进度查询
│   │   │   ├── result.py    # 结果下载
│   │   │   ├── chat.py      # AI 问答
│   │   │   ├── health.py    # 健康检查
│   │   │   └── implant.py   # 种植钉规划
│   │   └── services/        # 业务服务
│   │       ├── segmentation.py
│   │       ├── inference.py
│   │       └── implant_planner.py
│   ├── run.py               # 启动脚本
│   ├── requirements.txt    # Python 依赖
│   └── data/                # 数据目录
│       ├── uploads/         # 上传文件存储
│       ├── outputs/         # 分割结果存储
│       └── temp/            # 临时文件
├── uilties/                  # Python 工具脚本
│   └── implant_planner.py
└── README.md
```

---

## 🚀 快速开始

### 前端运行

这块要用到npm，需要安装node.js

```bash
# 克隆仓库
git clone https://github.com/zhujie007/computer_competition.git

# 进入前端目录
cd frontend

# 安装依赖
npm install

# 启动开发服务器
npm run dev
```

访问 http://localhost:5173

### 后端运行

需创建虚拟环境，通过pip或者其他工具安装[fastapi](https://fastapi.tiangolo.com/)

```bash
# 进入后端目录
cd backend

# 安装依赖
pip install -r requirements.txt

# 启动服务
python run.py
```

或使用 uvicorn 直接启动:
```bash
uvicorn app.main:app --host 0.0.0.0 --port 30736
```

### 后端配置

可以通过环境变量或 `.env` 文件配置:

```bash
# .env 文件示例
HOST=0.0.0.0
PORT=30736
LOG_LEVEL=INFO
MAX_FILE_SIZE=524288000  # 500MB
```

---

## 📖 技术文档

### 1. 后端 API

基于 FastAPI 的口腔 CBCT 牙齿分割后端服务，使用 nnUNet 模型进行推理。

#### 功能特性

- **文件上传**: 支持 `.nii.gz` 和 `.mha` 格式的 CBCT 影像上传
- **实时进度**: 通过 SSE (Server-Sent Events) 推送分割进度
- **异步处理**: 使用 BackgroundTasks 实现非阻塞推理
- **结果下载**: 提供分割结果文件下载接口
- **AI 问答**: 集成 DeepSeek API 提供智能问答功能
- **种植钉规划**: 自动计算最佳种植钉植入位置
- **CORS 支持**: 允许跨域访问，支持本地前端连接服务器后端

#### API 端点

| 方法 | 路径 | 描述 |
|------|------|------|
| POST | `/api/predict` | 上传文件并启动分割任务 |
| GET | `/api/progress/{task_id}` | SSE 实时进度流 |
| GET | `/api/result/{task_id}` | 下载分割结果 |
| GET | `/api/status/{task_id}` | 查询任务状态（非 SSE）|
| POST | `/api/chat` | AI 问答对话 |
| POST | `/api/implant/plan` | 种植钉植入规划 |
| GET | `/health` | 健康检查 |

#### 使用示例

**上传文件并启动分割**

```bash
curl -X POST "http://localhost:30736/api/predict" \
  -F "file=@/path/to/cbct.nii.gz"
```

响应:
```json
{
  "task_id": "uuid-string",
  "message": "文件上传成功，分割任务已启动"
}
```

**监听进度（SSE）**

```javascript
const eventSource = new EventSource('http://localhost:30736/api/progress/{task_id}');

eventSource.onmessage = (event) => {
  const data = JSON.parse(event.data);
  console.log(`Progress: ${data.progress}%, Message: ${data.message}`);
  
  if (data.stage === 'complete') {
    eventSource.close();
    // 下载结果
  }
};
```

**下载结果**

```bash
curl -O "http://localhost:30736/api/result/{task_id}"
```

**种植钉规划**

```bash
curl -X POST "http://localhost:30736/api/implant/plan" \
  -H "Content-Type: application/json" \
  -d '{
    "label_file": "/path/to/segmentation.nii.gz",
    "side": "left"
  }'
```

#### 任务状态

- `pending`: 等待处理
- `uploading`: 文件上传中
- `preprocessing`: 预处理中
- `inferring`: AI 推理中
- `postprocessing`: 后处理中
- `complete`: 完成
- `error`: 错误



#### 注意事项

1. 确保模型文件路径正确配置（`config.py` 中的 `MODEL_DIR`）
2. 首次启动时会加载 nnUNet 模型，可能需要一些时间
3. 分割任务会占用大量 GPU 内存，请确保有足够的显存
4. 定期清理 `data/uploads/` 和 `data/outputs/` 目录以释放磁盘空间

### 2. nnU-Net v2

nnU-Net 是一个**自适应的深度学习框架**，专为医学影像分割设计。

#### 🔬 核心特性

| 特性 | 说明 |
|------|------|
| **自适应pipeline** | 自动配置预处理、训练参数、后处理 |
| **2D/3D/2D+3D** | 支持多种网络架构 |
| **动态规划** | 根据数据自动确定 patch size、batch size |
| **自监督** | 无需手动设计网络结构 |

#### 🔄 处理流程

```
输入 CBCT (.nii.gz / .mha)
        │
        ▼
┌───────────────────┐
│  1. 预处理         │
│  - 归一化          │
│  - 裁剪 + 填充    │
│  - 重采样          │
└───────────────────┘
        │
        ▼
┌───────────────────┐
│  2. 滑动窗口推理   │
│  - 窗口大小: 自适应│
│  - 步长: 50%      │
│  - 高斯融合        │
└───────────────────┘
        │
        ▼
┌───────────────────┐
│  3. 后处理        │
│  - 体积过滤        │
│  - 标签重映射      │
└───────────────────┘
        │
        ▼
分割结果 (.nii.gz)
```

#### 📚 参考资料

- **官方仓库**: [MIC-DKFZ/nnUNet](https://github.com/MIC-DKFZ/nnUNet)
- **本项目参考**: [Toothfairy2](https://github.com/MIC-DKFZ/nnUNet/tree/master/documentation/competitions/Toothfairy2)

### 3. CBCT 影像格式

#### 支持的医学影像格式

| 格式 | 说明 |
|------|------|
| `.nii` / `.nii.gz` | NIfTI 格式，医学影像标准格式，压缩后节省空间 |
| `.mha` | MetaImage 格式，支持元数据存储 |
| `.dicom` | DICOM 格式，医院 PACS 系统常用 |

可以去下载[3Dslicer](https://www.slicer.org/)这个软件，支持各种格式的医学影像的显示

---

### 4. 种植钉植入

#### 临床背景

微种植钉（Micro-implant）是一种临时支抗装置，用于口腔正畸治疗中的牙齿移动控制。

#### 约束条件



![种植钉植入示意图 1](assets/image-20260313164910581.png)

![种植钉植入示意图 2](assets/image-20260313164922156.png)

![种植钉植入示意图 3](assets/image-20260313164934458.png)

![种植钉植入示意图 4](assets/image-20260313164947118.png)

#### 算法说明

1. **数据集**：使用CBCT数据集，文件格式为.nii.gz
2. **算法文件**：`backend/app/services/implant_planner.py`
3. **API 调用**：`POST /api/implant/plan`
4. **命令行运行**：
   ```
   python implant_planner.py --label D:/data/implant/ToothFairy2F_064.nii.gz --side left
   ```
   - `--label`：输入的CBCT分割后的文件路径
   - `--side`：想要种植钉的位置（left/right）

#### 输出数据

| 字段 | 说明 |
|------|------|
| vertical_entry | 垂直入点坐标 [x, y, z] |
| angled_entry | 角度入点坐标 [x, y, z] |
| final_point | 最终位点坐标 [x, y, z] |
| implant_direction | 种植钉方向向量 [dx, dy, dz] |
| mushroom_point | 蘑菇头位置 [x, y, z] |
| issues | 警告信息列表 |

---

## 📝 待办事项

- [ ] 前端 Design 页面完善
- [x] 后端搭建 (FastAPI)
- [x] 种植钉定位算法 API 集成
- [x] AI 问答功能 (DeepSeek API)
- [ ] 论文和 PPT 制作

---

## 📦 依赖版本

### 前端

| 依赖 | 版本 |
|------|------|
| Vue | 3.5.30 |
| Vite | 8.0.1 |
| TypeScript | 5.9.3 |
| @niivue/niivue | 0.68.1 |
| axios | 1.13.6 |
| vue-router | 4.6.4 |

### 后端

| 依赖 | 版本 |
|------|------|
| FastAPI | 0.115.0 |
| uvicorn | 0.32.0 |
| nnunetv2 | latest |
| SimpleITK | latest |
| torch | >=2.0.0 |
| httpx | >=0.27.0 |

