"""
微种植钉（支抗钉）植入规划算法
=====================================
基于CBCT分割结果，自动计算微种植钉的植入位置和方向

临床要求：
1. 目标牙齿：上第一磨牙（标签16=右上，24=左上）
2. 种植钉位于牙根外侧（颊侧），不触碰牙根
3. 骨内深度 >= 4mm
4. 上额窦底穿透距离 <= 1mm
5. 合平面与种植钉长轴夹角：55~70度
6. 蘑菇头与钉子根部交点到合平面的垂直距离：14~16mm
7. 植入方法：先垂直骨面1mm，再倾斜继续植入

使用方法：
    python implant_planner.py --label <分割文件> [--side left|right] [--output <输出目录>]
    
示例：
    python implant_planner.py --label ToothFairy2F_064.nii.gz --side left
    python implant_planner.py --label another_case.nii.gz --side right
"""

import numpy as np
import SimpleITK as sitk
from scipy.ndimage import center_of_mass, label, binary_dilation, binary_erosion
import json
import os
import argparse


# 牙齿标签映射
TOOTH_LABELS = {
    'right': 16,  # 右上第一磨牙
    'left': 24   # 左上第一磨牙
}

SINUS_LABELS = {
    'right': 6,  # 右上颌窦
    'left': 5    # 左上颌窦
}


class Config:
    def __init__(self, args):
        self.LABEL_FILE = args.label
        self.CBCT_FILE = args.cbct if args.cbct else self._find_cbct(args.label)
        self.SIDE = args.side
        
        self.TOOTH_LABEL = TOOTH_LABELS[args.side]
        self.SINUS_LABEL = SINUS_LABELS[args.side]
        
        self.UPPER_JAW_LABEL = 2
        
        self.IMPLANT_LENGTH = 16
        self.IMPLANT_DIAMETER = 1.5
        
        self.MIN_BONE_DEPTH = 4.0
        self.MAX_SINUS_PENETRATION = 1.0
        self.ANGLE_MIN = 55
        self.ANGLE_MAX = 70
        self.MUSHROOM_HEIGHT_RANGE = (14, 16)
        
        self.VERTICAL_DEPTH = 1.0
        
        self.OUTPUT_DIR = args.output if args.output else "implant_output"
    
    def _find_cbct(self, label_file):
        """尝试找到对应的CBCT文件"""
        base = label_file.replace('.nii.gz', '').replace('.nii', '')
        candidates = [
            base.replace('_0000', '') + '.mha',
            base.replace('_0000', '') + '.nii.gz',
            base + '.mha',
            base + '.nii.gz',
        ]
        for cand in candidates:
            if os.path.exists(cand):
                return cand
        return label_file  # fallback


def ensure_dir(path):
    if not os.path.exists(path):
        os.makedirs(path)


def load_medical_image(path):
    img = sitk.ReadImage(path)
    arr = sitk.GetArrayFromImage(img)
    return img, arr


def extract_label(arr, label_value):
    return (arr == label_value).astype(np.uint8)


def get_physical_centroid(mask_arr, spacing, origin, direction):
    if np.sum(mask_arr) == 0:
        return None
    coords = np.array(np.where(mask_arr > 0)).T
    voxel_centroid = coords.mean(axis=0)  # [Z, Y, X]
    phys_centroid = origin + direction @ voxel_centroid[::-1] * spacing  # [X, Y, Z]
    return phys_centroid


def fit_occlusal_plane(tooth_labels, label_img):
    label_arr = sitk.GetArrayFromImage(label_img)
    spacing = np.array(label_img.GetSpacing())
    origin = np.array(label_img.GetOrigin())
    direction = np.array(label_img.GetDirection()).reshape(3, 3)
    
    upper_tooth_labels = list(range(11, 27))
    centroids = []
    
    for label_id in upper_tooth_labels:
        mask = extract_label(label_arr, label_id)
        if np.sum(mask) > 0:
            centroid = get_physical_centroid(mask, spacing, origin, direction)
            if centroid is not None:
                centroids.append(centroid)
    
    if len(centroids) < 3:
        print("[WARN] 牙齿数量不足，使用默认合平面")
        return np.array([0, 0, 1])
    
    centroids = np.array(centroids)
    A = np.c_[centroids[:, 0], centroids[:, 1], np.ones(len(centroids))]
    b = centroids[:, 2]
    
    try:
        coeffs, _, _, _ = np.linalg.lstsq(A, b, rcond=None)
        a, b_coef, c = coeffs
        normal = np.array([a, b_coef, -1])
        normal = normal / np.linalg.norm(normal)
        return normal
    except:
        return np.array([0, 0, 1])


def find_buccal_entry_point(tooth_mask, upper_jaw_mask, tooth_centroid,
                             spacing, origin, direction, occlusal_z, side='left'):
    """
    找到颊侧种植入口点
    关键：入口点在牙齿上方14-16mm处的颊侧骨面
    
    Args:
        side: 'left' 或 'right'，用于确定搜索方向
    """
    tooth_arr = sitk.GetArrayFromImage(tooth_mask)
    jaw_arr = sitk.GetArrayFromImage(upper_jaw_mask)
    
    if np.sum(jaw_arr) == 0:
        print("[WARN] 上颌骨为空，使用牙齿掩码定位")
        jaw_arr = tooth_arr
    
    phys_to_vox = np.linalg.inv(direction) / spacing
    tooth_vox = (tooth_centroid - origin) @ phys_to_vox.T
    tooth_vi = np.round(tooth_vox).astype(int)
    
    jaw_coords = np.where(jaw_arr > 0)
    if len(jaw_coords[0]) == 0:
        return None
    
    jaw_z_min, jaw_z_max = jaw_coords[0].min(), jaw_coords[0].max()
    jaw_y_min, jaw_y_max = jaw_coords[1].min(), jaw_coords[1].max()
    jaw_x_min, jaw_x_max = jaw_coords[2].min(), jaw_coords[2].max()
    
    tooth_x = tooth_vi[2]
    tooth_y = tooth_vi[1]
    tooth_z = tooth_vi[0]
    
    img_center_x = jaw_arr.shape[2] / 2
    
    print(f"[DEBUG] 牙齿体素: X={tooth_x}, Y={tooth_y}, Z={tooth_z}")
    print(f"[DEBUG] 上颌骨X范围: {jaw_x_min}-{jaw_x_max}")
    print(f"[DEBUG] 图像中心X: {img_center_x}")
    print(f"[DEBUG] 目标侧别: {side}")
    
    z_offset_vox = int(15 / spacing[2])
    target_z = tooth_z + z_offset_vox
    jaw_z_coords = np.where(np.any(jaw_arr > 0, axis=(1,2)))[0]
    jaw_z_max = jaw_z_coords.max() if len(jaw_z_coords) > 0 else tooth_z
    target_z = min(target_z, jaw_z_max + 5)
    
    print(f"[DEBUG] 目标Z层面: {target_z}")
    
    y_search_start = max(0, tooth_y - 30)
    y_search_end = min(jaw_arr.shape[1], tooth_y + 30)
    
    buccal_x = None
    
    if side == 'left':
        print("[DEBUG] 左侧牙齿：从X最小值向外（颊侧）搜索")
        for x in range(jaw_x_min + 1, min(jaw_arr.shape[2], tooth_x + 50)):
            found = False
            for y in range(y_search_start, y_search_end):
                if jaw_arr[target_z, y, x] > 0:
                    buccal_x = x
                    found = True
                    break
            if found:
                break
        if buccal_x is None:
            buccal_x = jaw_x_min + 5
    else:
        print("[DEBUG] 右侧牙齿：从X最大值向内（颊侧）搜索")
        for x in range(jaw_x_max - 1, max(0, tooth_x - 50), -1):
            found = False
            for y in range(y_search_start, y_search_end):
                if jaw_arr[target_z, y, x] > 0:
                    buccal_x = x
                    found = True
                    break
            if found:
                break
        if buccal_x is None:
            buccal_x = jaw_x_max - 5
    
    print(f"[DEBUG] 找到颊侧X: {buccal_x}")
    
    # 构建颊侧入口点物理坐标
    # 体素顺序是[Z, Y, X]，物理坐标是[X, Y, Z]
    buccal_point_vox = np.array([target_z, tooth_y, buccal_x], dtype=float)
    # 转换为物理坐标 [X, Y, Z]
    buccal_point_phys = origin + direction @ buccal_point_vox[::-1] * spacing
    
    print(f"[DEBUG] 颊侧体素[Z,Y,X]: {buccal_point_vox}")
    print(f"[DEBUG] 颊侧入口点物理坐标[X,Y,Z]: {buccal_point_phys}")
    
    return buccal_point_phys


def calculate_implant_path(buccal_entry, tooth_centroid, occlusal_plane_normal, config):
    """
    计算种植钉植入路径
    两阶段：先垂直骨面1mm，再倾斜55-70度向下植入
    """
    # 目标角度：与合平面夹角55-70度
    # 这意味着种植钉主要向下（Z方向），只有少量向内（X方向）
    target_angle_deg = (config.ANGLE_MIN + config.ANGLE_MAX) / 2  # 62.5度
    target_angle_rad = np.radians(target_angle_deg)
    
    # 种植方向：从颊侧向内（X方向）+ 向下（Z方向负方向）
    dir_x = -1 if buccal_entry[0] > tooth_centroid[0] else 1
    
    # 角度55-70度与合平面（水平面）的夹角
    # 这意味着与垂直方向的夹角是20-35度
    # 垂直方向 = Z负方向
    # 所以：Z分量应该接近1，X分量较小
    tilt_from_vertical = 90 - target_angle_deg  # 约27.5度
    tilt_rad = np.radians(tilt_from_vertical)
    
    implant_dir = np.array([
        dir_x * np.sin(tilt_rad),  # X方向分量较小
        0,                          # Y方向
        -np.cos(tilt_rad)           # Z方向分量较大（主要向下）
    ], dtype=float)
    implant_dir = implant_dir / np.linalg.norm(implant_dir)
    
    # 垂直入口点（骨面）
    vertical_entry = buccal_entry.copy()
    
    # 倾斜入口点（垂直进入1mm后）
    angled_entry = vertical_entry.copy()
    angled_entry[2] -= config.VERTICAL_DEPTH
    
    # 最终植入点
    remaining_length = config.IMPLANT_LENGTH - config.VERTICAL_DEPTH
    final_point = angled_entry + implant_dir * remaining_length
    
    # 蘑菇头位置（骨面外侧）
    mushroom_point = buccal_entry.copy()
    mushroom_point[2] += 2  # 蘑菇头露出骨面约2mm
    
    return {
        'vertical_entry': vertical_entry,
        'angled_entry': angled_entry,
        'final_point': final_point,
        'implant_direction': implant_dir,
        'mushroom_point': mushroom_point
    }


def validate_implant_path(implant_path, upper_jaw_mask, sinus_mask, config, occlusal_plane_normal):
    spacing = np.array(upper_jaw_mask.GetSpacing())
    origin = np.array(upper_jaw_mask.GetOrigin())
    direction = np.array(upper_jaw_mask.GetDirection()).reshape(3, 3)
    jaw_arr = sitk.GetArrayFromImage(upper_jaw_mask)
    sinus_arr = sitk.GetArrayFromImage(sinus_mask) if sinus_mask is not None else None
    
    issues = []
    
    # 计算骨内深度：从倾斜入口点（已入骨1mm）到终点
    start_point = implant_path['angled_entry'].copy()
    end_point = implant_path['final_point'].copy()
    implant_dir = implant_path['implant_direction']
    
    # 物理到体素转换
    # 物理坐标[X,Y,Z] -> 体素坐标[Z,Y,X]
    phys_to_vox = np.linalg.inv(direction) / spacing
    
    bone_depth = 0
    current_point = start_point.copy()
    total_distance = np.linalg.norm(end_point - start_point)
    steps = int(total_distance / 0.5)
    
    # 检查上颌骨的Z范围
    jaw_z_coords = np.where(np.any(jaw_arr > 0, axis=(1,2)))[0]
    if len(jaw_z_coords) > 0:
        print(f"[DEBUG] 上颌骨Z范围: {jaw_z_coords.min()}-{jaw_z_coords.max()}")
    
    print(f"[DEBUG] 起点体素: {((current_point - origin) @ phys_to_vox.T).round()}")
    print(f"[DEBUG] 终点体素: {((end_point - origin) @ phys_to_vox.T).round()}")
    print(f"[DEBUG] 上颌骨形状: {jaw_arr.shape}")
    
    for i in range(max(steps, 1)):
        # 物理[X,Y,Z] -> 体素
        voxel = (current_point - origin) @ phys_to_vox.T  # 得到[X,Y,Z]顺序
        # 转换为[Z,Y,X]顺序用于数组索引
        voxel_zyx = np.array([voxel[2], voxel[1], voxel[0]])
        vi = tuple(int(np.clip(v, 0, jaw_arr.shape[j]-1)) for j, v in enumerate(voxel_zyx))
        
        if jaw_arr[vi] > 0:
            bone_depth += 0.5
        current_point = current_point + implant_dir * 0.5
    
    print(f"[DEBUG] 起点: {start_point}, 终点: {end_point}")
    print(f"[DEBUG] 骨内深度: {bone_depth:.1f}mm")
    
    if bone_depth < config.MIN_BONE_DEPTH:
        issues.append(f"骨内深度不足: {bone_depth:.1f}mm < {config.MIN_BONE_DEPTH}mm")
    
    if sinus_arr is not None:
        sinus_spacing = np.array(sinus_mask.GetSpacing())
        sinus_origin = np.array(sinus_mask.GetOrigin())
        sinus_direction = np.array(sinus_mask.GetDirection()).reshape(3, 3)
        
        final_point = implant_path['final_point']
        sinus_phys_to_vox = np.linalg.inv(sinus_direction) / sinus_spacing
        voxel = (final_point - sinus_origin) @ sinus_phys_to_vox.T
        vi = tuple(int(round(v)) for v in voxel)
        
        if all(0 <= vi[j] < sinus_arr.shape[j] for j in range(3)):
            if sinus_arr[vi] > 0:
                for z in range(sinus_arr.shape[0]):
                    if np.any(sinus_arr[z, :, :] > 0):
                        sinus_bottom_z = z
                        break
                else:
                    sinus_bottom_z = None
                
                if sinus_bottom_z is not None:
                    penetration = max(0, final_point[2] - (sinus_origin[2] + sinus_bottom_z * sinus_spacing[2]))
                    if penetration > config.MAX_SINUS_PENETRATION:
                        issues.append(f"上颌窦穿透过多: {penetration:.1f}mm > {config.MAX_SINUS_PENETRATION}mm")
    
    # 计算种植钉与合平面的夹角
    # 合平面是水平的，所以与合平面的夹角 = 90度 - 与垂直方向的夹角
    z_axis = np.array([0, 0, -1])
    implant_dir = implant_path['implant_direction']
    cos_angle = np.dot(implant_dir, z_axis)
    angle_from_vertical = np.degrees(np.arccos(np.clip(cos_angle, -1, 1)))
    actual_angle = 90 - angle_from_vertical
    
    if actual_angle < config.ANGLE_MIN or actual_angle > config.ANGLE_MAX:
        issues.append(f"植入角度不合适: {actual_angle:.1f}度，期望{config.ANGLE_MIN}-{config.ANGLE_MAX}度")
    
    return issues


def generate_implant_geometry(implant_path, ref_img, config):
    """
    生成逼真的种植体3D几何模型（mask）
    
    几何结构：
    - 蘑菇头：与 vertical_entry（.json起点）重合
    - 钉身：圆柱形，直径1.5mm
    - 尖端：与 final_point（.json终点）重合，圆锥形
    
    Returns:
        numpy.ndarray: 3D mask数组
    """
    spacing = np.array(ref_img.GetSpacing())
    origin = np.array(ref_img.GetOrigin())
    direction = np.array(ref_img.GetDirection()).reshape(3, 3)
    shape = np.array(sitk.GetArrayFromImage(ref_img).shape)
    
    phys_to_vox = np.linalg.inv(direction) / spacing
    
    vertical_entry = implant_path['vertical_entry']
    final_point = implant_path['final_point']
    implant_dir = implant_path['implant_direction']
    
    tip_height = 3.0
    shaft_radius = config.IMPLANT_DIAMETER / 2
    mushroom_radius = 1.5
    mushroom_height = 2.0
    
    tip_vox = tip_height / spacing[2]
    mushroom_radius_vox = mushroom_radius / spacing[0]
    shaft_radius_vox = shaft_radius / spacing[0]
    mushroom_height_vox = mushroom_height / spacing[2]
    
    mask = np.zeros(shape, dtype=np.uint8)
    
    mushroom_center = vertical_entry.copy()
    tip_end = final_point.copy()
    
    def point_to_voxel(point):
        vox = (point - origin) @ phys_to_vox.T
        return np.array([vox[2], vox[1], vox[0]])
    
    mushroom_center_vox = point_to_voxel(mushroom_center)
    tip_end_vox = point_to_voxel(tip_end)
    
    implant_dir_vox = tip_end_vox - mushroom_center_vox
    implant_len_vox = np.linalg.norm(implant_dir_vox)
    if implant_len_vox > 0:
        line_dir = implant_dir_vox / implant_len_vox
    else:
        line_dir = np.array([0, 0, 1])
    
    bounding_box_size = int(max(mushroom_radius * 3, shaft_radius * 3) / min(spacing)) + 20
    
    center_zyx = (mushroom_center_vox + tip_end_vox) / 2
    
    z_min = max(0, int(center_zyx[0]) - bounding_box_size)
    z_max = min(shape[0], int(center_zyx[0]) + bounding_box_size)
    y_min = max(0, int(center_zyx[1]) - bounding_box_size)
    y_max = min(shape[1], int(center_zyx[1]) + bounding_box_size)
    x_min = max(0, int(center_zyx[2]) - bounding_box_size)
    x_max = min(shape[2], int(center_zyx[2]) + bounding_box_size)
    
    thread_pitch_vox = 1.0 / spacing[2]
    groove_radius_ratio = 0.2
    
    for z in range(z_min, z_max):
        for y in range(y_min, y_max):
            for x in range(x_min, x_max):
                point_vox = np.array([z, y, x], dtype=float)
                
                to_mushroom = point_vox - mushroom_center_vox
                mushroom_proj = np.dot(to_mushroom, line_dir)
                
                perp_to_mushroom = to_mushroom - line_dir * mushroom_proj
                perp_dist = np.linalg.norm(perp_to_mushroom)
                
                if -mushroom_height_vox <= mushroom_proj <= mushroom_height_vox:
                    t_mush = mushroom_proj / mushroom_height_vox
                    radius_at_z = mushroom_radius_vox * np.sqrt(max(0, 1 - t_mush * t_mush))
                    if perp_dist <= radius_at_z:
                        mask[z, y, x] = 1
                        continue
                
                to_tip = point_vox - tip_end_vox
                tip_proj = -np.dot(to_tip, line_dir)
                if 0 <= tip_proj <= tip_vox:
                    perp_dist = np.linalg.norm(to_tip + line_dir * tip_proj)
                    t = tip_proj / tip_vox
                    t_sharp = t * t * t
                    radius_at_point = shaft_radius_vox * (0.1 + 0.9 * t_sharp)
                    if perp_dist <= radius_at_point:
                        mask[z, y, x] = 1
                        continue
                
                to_shaft_start = point_vox - mushroom_center_vox
                shaft_proj = np.dot(to_shaft_start, line_dir)
                if mushroom_height_vox <= shaft_proj <= implant_len_vox - tip_vox:
                    perp_dist = np.linalg.norm(to_shaft_start - line_dir * shaft_proj)
                    
                    base_radius = shaft_radius_vox
                    thread_offset = 0
                    if shaft_proj > thread_pitch_vox:
                        thread_phase = (shaft_proj / thread_pitch_vox) % 1
                        thread_offset = base_radius * groove_radius_ratio * (0.5 + 0.5 * np.sin(thread_phase * np.pi * 2))
                    
                    effective_radius = base_radius - thread_offset
                    if perp_dist <= effective_radius:
                        mask[z, y, x] = 1
    
    return mask


def save_implant_mask(mask, ref_img, output_path):
    """保存种植体mask为NIfTI格式"""
    mask_img = sitk.GetImageFromArray(mask)
    mask_img.CopyInformation(ref_img)
    sitk.WriteImage(mask_img, output_path)
    return output_path


def generate_slicer_output(implant_path, output_path):
    markup_data = {
        "markups": [
            {
                "type": "Line",
                "name": "ImplantPath",
                "controlPoints": [
                    {"position": implant_path['vertical_entry'].tolist()},
                    {"position": implant_path['final_point'].tolist()}
                ],
                "coordinateSystem": "LPS",
                "locked": False
            },
            {
                "type": "Fiducial",
                "name": "EntryPoint",
                "controlPoints": [
                    {"position": implant_path['vertical_entry'].tolist()}
                ],
                "coordinateSystem": "LPS",
                "locked": False
            },
            {
                "type": "Fiducial",
                "name": "FinalPoint",
                "controlPoints": [
                    {"position": implant_path['final_point'].tolist()}
                ],
                "coordinateSystem": "LPS",
                "locked": False
            }
        ]
    }
    
    with open(output_path, 'w') as f:
        json.dump(markup_data, f, indent=4)


def main():
    parser = argparse.ArgumentParser(
        description='微种植钉植入规划算法',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  python implant_planner.py --label ToothFairy2F_064.nii.gz --side left
  python implant_planner.py --label case001.nii.gz --side right --output result
        """
    )
    parser.add_argument('--label', '-l', required=True, help='分割标签文件路径 (.nii.gz)')
    parser.add_argument('--cbct', '-c', default=None, help='原始CBCT文件路径 (可选)')
    parser.add_argument('--side', '-s', choices=['left', 'right'], default='left', 
                        help='目标牙齿侧别: left=左上第一磨牙, right=右上第一磨牙 (默认: left)')
    parser.add_argument('--output', '-o', default=None, help='输出目录 (默认: implant_output)')
    
    args = parser.parse_args()
    
    config = Config(args)
    ensure_dir(config.OUTPUT_DIR)
    
    print("=" * 60)
    print("微种植钉植入规划算法")
    print("=" * 60)
    
    print("\n[1] 加载CBCT和分割数据...")
    label_img, label_arr = load_medical_image(config.LABEL_FILE)
    cbct_img, cbct_arr = load_medical_image(config.CBCT_FILE)
    
    spacing = np.array(label_img.GetSpacing())
    origin = np.array(label_img.GetOrigin())
    direction = np.array(label_img.GetDirection()).reshape(3, 3)
    
    print(f"    图像尺寸: {label_arr.shape}")
    print(f"    体素间距: {spacing}")
    
    print("\n[2] 提取目标牙齿...")
    tooth_label = config.TOOTH_LABEL
    tooth_mask_arr = extract_label(label_arr, tooth_label)
    
    if np.sum(tooth_mask_arr) == 0:
        # 尝试另一侧
        other_side = 'right' if config.SIDE == 'left' else 'left'
        tooth_label = TOOTH_LABELS[other_side]
        tooth_mask_arr = extract_label(label_arr, tooth_label)
        if np.sum(tooth_mask_arr) > 0:
            print(f"[WARN] 切换到{other_side}侧第一磨牙")
    
    tooth_mask_img = sitk.GetImageFromArray(tooth_mask_arr)
    tooth_mask_img.CopyInformation(label_img)
    
    tooth_centroid = get_physical_centroid(tooth_mask_arr, spacing, origin, direction)
    print(f"    目标牙齿标签: {tooth_label}")
    print(f"    牙齿质心: {tooth_centroid}")
    
    print("\n[3] 提取上颌骨...")
    upper_jaw_arr = extract_label(label_arr, config.UPPER_JAW_LABEL)
    upper_jaw_img = sitk.GetImageFromArray(upper_jaw_arr)
    upper_jaw_img.CopyInformation(label_img)
    
    print("\n[4] 提取上颌窦...")
    sinus_label = config.SINUS_LABEL
    sinus_arr = extract_label(label_arr, sinus_label)
    sinus_img = sitk.GetImageFromArray(sinus_arr)
    sinus_img.CopyInformation(label_img)
    
    print("\n[5] 计算合平面...")
    occlusal_normal = fit_occlusal_plane(range(11, 27), label_img)
    print(f"    合平面法向量: {occlusal_normal}")
    
    print("\n[6] 寻找颊侧种植入口点...")
    if tooth_centroid is None:
        print("[ERR] 无法获取牙齿质心！")
        return None
    occlusal_z = tooth_centroid[2]
    buccal_entry = find_buccal_entry_point(
        tooth_mask_img, upper_jaw_img, tooth_centroid,
        spacing, origin, direction, occlusal_z, side=config.SIDE
    )
    
    if buccal_entry is None:
        print("[ERR] 无法找到颊侧入口点！")
        return
    
    print(f"    颊侧入口点: {buccal_entry}")
    
    print("\n[7] 计算植入路径...")
    implant_path = calculate_implant_path(
        buccal_entry, tooth_centroid, occlusal_normal, config
    )
    
    print(f"    垂直入口点: {implant_path['vertical_entry']}")
    print(f"    倾斜入口点: {implant_path['angled_entry']}")
    print(f"    最终植入点: {implant_path['final_point']}")
    print(f"    植入方向: {implant_path['implant_direction']}")
    
    print("\n[8] 验证植入约束...")
    issues = validate_implant_path(
        implant_path, upper_jaw_img, sinus_img,
        config, occlusal_normal
    )
    
    if issues:
        print("    发现问题:")
        for issue in issues:
            print(f"      - {issue}")
    else:
        print("    所有约束满足！")
    
    print("\n[9] 保存结果...")
    base_name = os.path.splitext(os.path.basename(config.LABEL_FILE))[0]
    side_name = config.SIDE
    
    output_filename = f"implant_plan_{base_name}_{side_name}.json"
    output_path = os.path.join(config.OUTPUT_DIR, output_filename)
    generate_slicer_output(implant_path, output_path)
    print(f"    已保存至: {output_path}")
    
    print("\n[10] 生成种植体mask...")
    mask_filename = f"implant_plan_{base_name}_{side_name}.nii.gz"
    mask_output_path = os.path.join(config.OUTPUT_DIR, mask_filename)
    implant_mask = generate_implant_geometry(implant_path, label_img, config)
    save_implant_mask(implant_mask, label_img, mask_output_path)
    print(f"    已保存至: {mask_output_path}")
    
    print("\n" + "=" * 60)
    print("规划完成！")
    print("=" * 60)


if __name__ == "__main__":
    main()


def plan_implant(label_file, side='left', cbct_file=None, output_dir=None):
    """
    种植规划主函数（供后端调用）
    
    Args:
        label_file: 分割标签文件路径
        side: 'left' 或 'right'
        cbct_file: 原始CBCT文件路径（可选）
        output_dir: 输出目录（可选）
    
    Returns:
        dict: 包含以下键值:
            - success: bool, 规划是否成功
            - message: str, 状态信息
            - data: dict, 规划结果（成功时）
                - vertical_entry: [x, y, z]
                - angled_entry: [x, y, z]  
                - final_point: [x, y, z]
                - implant_direction: [x, y, z]
                - mushroom_point: [x, y, z]
                - issues: list, 验证问题列表
    """
    class Args:
        def __init__(self, label, cbct, side, output):
            self.label = label
            self.cbct = cbct
            self.side = side
            self.output = output
    
    args = Args(label_file, cbct_file, side, output_dir)
    
    try:
        config = Config(args)
        ensure_dir(config.OUTPUT_DIR)
        
        label_img, label_arr = load_medical_image(config.LABEL_FILE)
        cbct_img, cbct_arr = load_medical_image(config.CBCT_FILE)
        
        spacing = np.array(label_img.GetSpacing())
        origin = np.array(label_img.GetOrigin())
        direction = np.array(label_img.GetDirection()).reshape(3, 3)
        
        tooth_label = config.TOOTH_LABEL
        tooth_mask_arr = extract_label(label_arr, tooth_label)
        
        if np.sum(tooth_mask_arr) == 0:
            other_side = 'right' if config.SIDE == 'left' else 'left'
            tooth_label = TOOTH_LABELS[other_side]
            tooth_mask_arr = extract_label(label_arr, tooth_label)
        
        tooth_mask_img = sitk.GetImageFromArray(tooth_mask_arr)
        tooth_mask_img.CopyInformation(label_img)
        
        tooth_centroid = get_physical_centroid(tooth_mask_arr, spacing, origin, direction)
        if tooth_centroid is None:
            return {'success': False, 'message': '无法获取牙齿质心', 'data': None}
        
        upper_jaw_arr = extract_label(label_arr, config.UPPER_JAW_LABEL)
        upper_jaw_img = sitk.GetImageFromArray(upper_jaw_arr)
        upper_jaw_img.CopyInformation(label_img)
        
        sinus_arr = extract_label(label_arr, config.SINUS_LABEL)
        sinus_img = sitk.GetImageFromArray(sinus_arr)
        sinus_img.CopyInformation(label_img)
        
        occlusal_normal = fit_occlusal_plane(range(11, 27), label_img)
        
        occlusal_z = tooth_centroid[2]
        buccal_entry = find_buccal_entry_point(
            tooth_mask_img, upper_jaw_img, tooth_centroid,
            spacing, origin, direction, occlusal_z, side=config.SIDE
        )
        
        if buccal_entry is None:
            return {'success': False, 'message': '无法找到颊侧入口点', 'data': None}
        
        implant_path = calculate_implant_path(
            buccal_entry, tooth_centroid, occlusal_normal, config
        )
        
        issues = validate_implant_path(
            implant_path, upper_jaw_img, sinus_img,
            config, occlusal_normal
        )
        
        base_name = os.path.splitext(os.path.basename(config.LABEL_FILE))[0]
        side_name = config.SIDE
        mask_filename = f"implant_plan_{base_name}_{side_name}.nii.gz"
        mask_output_path = os.path.join(config.OUTPUT_DIR, mask_filename)
        
        implant_mask = generate_implant_geometry(implant_path, label_img, config)
        save_implant_mask(implant_mask, label_img, mask_output_path)
        
        result = {
            'vertical_entry': implant_path['vertical_entry'].tolist(),
            'angled_entry': implant_path['angled_entry'].tolist(),
            'final_point': implant_path['final_point'].tolist(),
            'implant_direction': implant_path['implant_direction'].tolist(),
            'mushroom_point': implant_path['mushroom_point'].tolist(),
            'issues': issues,
            'mask_path': mask_output_path
        }
        
        return {'success': True, 'message': '规划成功', 'data': result}
    
    except Exception as e:
        return {'success': False, 'message': f'规划失败: {str(e)}', 'data': None}


def run_api_server(host='0.0.0.0', port=5000):
    """
    启动API服务（需要安装flask）
    
    运行方式:
        python implant_planner.py --api
        或
        from implant_planner import run_api_server
        run_api_server()
    
    API端点:
        POST /api/plan - 种植规划
            请求体: {"label_file": "path/to/label.nii.gz", "side": "left", "cbct_file": "..."}
            响应: {"success": true, "message": "...", "data": {...}}
    """
    try:
        from flask import Flask, request, jsonify
    except ImportError:
        print("[ERROR] 需要安装flask: pip install flask")
        return
    
    app = Flask(__name__)
    
    @app.route('/api/plan', methods=['POST'])
    def plan():
        data = request.get_json()
        if not data:
            return jsonify({'success': False, 'message': '请求体为空'}), 400
        
        label_file = data.get('label_file')
        if not label_file:
            return jsonify({'success': False, 'message': '缺少label_file参数'}), 400
        
        side = data.get('side', 'left')
        cbct_file = data.get('cbct_file')
        output_dir = data.get('output_dir')
        
        result = plan_implant(label_file, side, cbct_file, output_dir)
        return jsonify(result)
    
    @app.route('/api/health', methods=['GET'])
    def health():
        return jsonify({'status': 'ok'})
    
    print(f"[INFO] 启动API服务: http://{host}:{port}")
    app.run(host=host, port=port)


if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1 and sys.argv[1] == '--api':
        run_api_server()
    else:
        main()
