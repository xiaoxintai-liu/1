# 微种植钉（支抗钉）植入规划算法

## 一、概述

本程序基于CBCT（锥形束CT）分割结果，自动计算微种植钉（支抗钉）的植入位置和方向。主要用于口腔正畸治疗中的支抗钉植入规划。

### 临床约束条件

| 条件 | 要求 |
|------|------|
| 目标牙齿 | 上第一磨牙（标签16=右上，24=左上） |
| 种植钉位置 | 牙根外侧（颊侧），不触碰牙根 |
| 骨内深度 | ≥ 4mm |
| 上颌窦穿透 | ≤ 1mm |
| 植入角度 | 与合平面夹角55~70度 |
| 蘑菇头距离 | 距合平面垂直距离14~16mm |
| 植入方法 | 先垂直骨面1mm，再倾斜继续植入 |

---

## 二、技术实现

### 2.1 核心模块

```
implant_planner.py
├── Config                    # 配置类
├── load_medical_image()      # 加载医学图像
├── extract_label()           # 提取标签掩码
├── get_physical_centroid()   # 计算物理坐标质心
├── fit_occlusal_plane()      # 拟合合平面
├── find_buccal_entry_point() # 寻找颊侧入口点
├── calculate_implant_path()  # 计算植入路径
├── validate_implant_path()   # 验证植入约束
├── generate_slicer_output()  # 生成3D Slicer输出
├── main()                    # 命令行主函数
├── plan_implant()            # 后端API调用函数
└── run_api_server()          # Flask API服务
```

### 2.2 关键技术方法

#### 2.2.1 医学图像处理

- **SimpleITK**: 用于读取和处理医学图像（NIfTI格式）
- **坐标系转换**: 体素坐标 [Z, Y, X] ↔ 物理坐标 [X, Y, Z]#较为关键，如果不进行体素转换，在3D Slicer中查看时，坐标轴会翻转，结果会发生极大偏移，需要转换一下，也是之前困扰我们的一大问题。

```python
# 体素转物理坐标
phys_centroid = origin + direction @ voxel_centroid[::-1] * spacing

# 物理转体素坐标
phys_to_vox = np.linalg.inv(direction) / spacing
voxel = (point - origin) @ phys_to_vox.T
```

#### 2.2.2 合平面拟合

使用最小二乘法基于多个上颌牙齿质心拟合合平面：
为了计算种植体角度
```python
# 平面方程: Z = a*X + b*Y + c
# 转化为矩阵形式求解
A = np.c_[centroids[:, 0], centroids[:, 1], np.ones(len(centroids))]
coeffs = np.linalg.lstsq(A, b, rcond=None)
```

#### 2.2.3 颊侧入口点定位

根据左右侧别确定搜索方向：

| 侧别 | 搜索策略 |
|------|----------|
| left (左上) | 从X最小值向外（颊侧）搜索 |
| right (右上) | 从X最大值向内（颊侧）搜索 |

#### 2.2.4 植入路径计算

两阶段植入策略：

1. **垂直阶段**: 垂直骨面进入1mm
2. **倾斜阶段**: 以55-70度（与合平面夹角）继续植入

```python
# 计算植入方向
target_angle_deg = 62.5  # 取中间值
tilt_from_vertical = 90 - target_angle_deg  # 与垂直方向夹角

implant_dir = np.array([
    dir_x * np.sin(tilt_rad),  # X方向
    0,                          # Y方向
    -np.cos(tilt_rad)           # Z方向（主要向下）
])
```

#### 2.2.5 约束验证

- **骨内深度**: 沿植入路径采样检查上颌骨掩码
- **上颌窦穿透**: 检查终点是否进入上颌窦区域
- **植入角度**: 计算与合平面的夹角

---

## 三、运行方法

### 3.1 环境依赖

```bash
pip install numpy scipy SimpleITK
pip install flask  # 如需API服务
```

### 3.2 命令行模式

```bash
# 基本用法
python implant_planner.py --label <分割文件> --side <left|right>

# 示例
python implant_planner.py --label D:/data/implant/ToothFairy2F_064.nii.gz --side left
python implant_planner.py --label D:/data/implant/ToothFairy2F_064.nii.gz --side right --output result
```

**参数说明**：

| 参数 | 简写 | 说明 | 默认值 |
|------|------|------|--------|
| --label | -l | 分割标签文件路径（必填） | - |
| --side | -s | 目标侧别 | left |
| --cbct | -c | 原始CBCT文件（可选） | 自动查找 |
| --output | -o | 输出目录 | implant_output |

### 3.3 API接口模式

```bash
# 1. 安装flask
pip install flask

# 2. 启动API服务
python implant_planner.py --api

# 3. 发送请求
curl -X POST http://localhost:5000/api/plan \
  -H "Content-Type: application/json" \
  -d '{"label_file": "path/to/label.nii.gz", "side": "left"}'
```

### 3.4 Python模块调用

```python
from implant_planner import plan_implant

result = plan_implant(
    label_file="D:/data/implant/ToothFairy2F_064.nii.gz",
    side="left",
    cbct_file=None,      # 可选
    output_dir=None      # 可选
)

print(result)
# 输出格式:
# {
#     'success': True,
#     'message': '规划成功',
#     'data': {
#         'vertical_entry': [x, y, z],
#         'angled_entry': [x, y, z],
#         'final_point': [x, y, z],
#         'implant_direction': [x, y, z],
#         'mushroom_point': [x, y, z],
#         'issues': []
#     }
# }
```

---

## 四、输出说明

### 4.1 命令行输出

程序运行后会输出详细的诊断信息：

```
[1] 加载CBCT和分割数据...
[2] 提取目标牙齿...
[3] 提取上颌骨...
[4] 提取上颌窦...
[5] 计算合平面...
[6] 寻找颊侧种植入口点...
[7] 计算植入路径...
[8] 验证植入约束...
[9] 保存结果...
```

### 4.2 输出文件

生成JSON格式的3D Slicer标记文件（.json），包含：

- **ImplantPath**: 种植钉植入路径（起点-终点直线）
- **EntryPoint**: 骨面入口点
- **FinalPoint**: 最终植入点

### 4.3 坐标系

输出坐标采用 **LPS（Left-Posterior-Superior）** 坐标系，与3D Slicer兼容。

---

## 五、数据标签说明

### 分割标签映射

| 标签值 | 组织 |
|--------|------|
| 2 | 上颌骨 |
| 5 | 左侧上颌窦 |
| 6 | 右侧上颌窦 |
| 16 | 右上第一磨牙 |
| 24 | 左上第一磨牙 |

---

## 六、注意事项

1. 输入文件应为`.nii.gz`或`.nii`格式的分割标签文件
2. CBCT原始图像会自动根据标签文件名推断，也可手动指定
3. 规划结果需在3D Slicer中验证后再应用于临床
4. 如验证发现约束不满足，程序会输出具体问题供调整参考
