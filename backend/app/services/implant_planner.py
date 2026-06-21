import os
import json
import logging
import numpy as np
import SimpleITK as sitk
from pathlib import Path
from typing import Optional, Dict, Any, List

logger = logging.getLogger(__name__)

TOOTH_LABELS = {
    'right': 16,
    'left': 24
}

SINUS_LABELS = {
    'right': 6,
    'left': 5
}

IMPLANT_LENGTH = 16
IMPLANT_DIAMETER = 1.5
MIN_BONE_DEPTH = 4.0
MAX_SINUS_PENETRATION = 1.0
ANGLE_MIN = 55
ANGLE_MAX = 70
VERTICAL_DEPTH = 1.0


class Config:
    def __init__(self, side='left'):
        self.SIDE = side
        self.TOOTH_LABEL = TOOTH_LABELS[side]
        self.SINUS_LABEL = SINUS_LABELS[side]
        self.UPPER_JAW_LABEL = 2
        self.IMPLANT_LENGTH = IMPLANT_LENGTH
        self.IMPLANT_DIAMETER = IMPLANT_DIAMETER
        self.MIN_BONE_DEPTH = MIN_BONE_DEPTH
        self.MAX_SINUS_PENETRATION = MAX_SINUS_PENETRATION
        self.ANGLE_MIN = ANGLE_MIN
        self.ANGLE_MAX = ANGLE_MAX
        self.VERTICAL_DEPTH = VERTICAL_DEPTH


def extract_label(arr, label_value):
    return (arr == label_value).astype(np.uint8)


def get_physical_centroid(mask_arr, spacing, origin, direction):
    if np.sum(mask_arr) == 0:
        return None
    coords = np.array(np.where(mask_arr > 0)).T
    voxel_centroid = coords.mean(axis=0)
    phys_centroid = origin + direction @ voxel_centroid[::-1] * spacing
    return phys_centroid


def fit_occlusal_plane(label_arr, label_img):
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
        logger.warning("牙齿数量不足，使用默认合平面")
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
    tooth_arr = sitk.GetArrayFromImage(tooth_mask)
    jaw_arr = sitk.GetArrayFromImage(upper_jaw_mask)
    
    if np.sum(jaw_arr) == 0:
        logger.warning("上颌骨为空，使用牙齿掩码定位")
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
    
    logger.info(f"Tooth voxel: X={tooth_x}, Y={tooth_y}, Z={tooth_z}")
    logger.info(f"Upper jaw X range: {jaw_x_min}-{jaw_x_max}")
    logger.info(f"Target side: {side}")
    
    z_offset_vox = int(15 / spacing[2])
    target_z = tooth_z + z_offset_vox
    jaw_z_coords = np.where(np.any(jaw_arr > 0, axis=(1,2)))[0]
    jaw_z_max = jaw_z_coords.max() if len(jaw_z_coords) > 0 else tooth_z
    target_z = min(target_z, jaw_z_max + 5)
    
    logger.info(f"Target Z slice: {target_z}")
    
    y_search_start = max(0, tooth_y - 30)
    y_search_end = min(jaw_arr.shape[1], tooth_y + 30)
    
    buccal_x = None
    
    if side == 'left':
        logger.info("Left side: searching from X min outward")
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
        logger.info("Right side: searching from X max inward")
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
    
    logger.info(f"Found buccal X: {buccal_x}")
    
    buccal_point_vox = np.array([target_z, tooth_y, buccal_x], dtype=float)
    buccal_point_phys = origin + direction @ buccal_point_vox[::-1] * spacing
    
    logger.info(f"Buccal voxel [Z,Y,X]: {buccal_point_vox}")
    logger.info(f"Buccal entry physical [X,Y,Z]: {buccal_point_phys}")
    
    return buccal_point_phys


def calculate_implant_path(buccal_entry, tooth_centroid, occlusal_plane_normal, config):
    target_angle_deg = (config.ANGLE_MIN + config.ANGLE_MAX) / 2
    target_angle_rad = np.radians(target_angle_deg)
    
    dir_x = -1 if buccal_entry[0] > tooth_centroid[0] else 1
    
    tilt_from_vertical = 90 - target_angle_deg
    tilt_rad = np.radians(tilt_from_vertical)
    
    implant_dir = np.array([
        dir_x * np.sin(tilt_rad),
        0,
        -np.cos(tilt_rad)
    ], dtype=float)
    implant_dir = implant_dir / np.linalg.norm(implant_dir)
    
    vertical_entry = buccal_entry.copy()
    angled_entry = vertical_entry.copy()
    angled_entry[2] -= config.VERTICAL_DEPTH
    
    remaining_length = config.IMPLANT_LENGTH - config.VERTICAL_DEPTH
    final_point = angled_entry + implant_dir * remaining_length
    
    mushroom_point = buccal_entry.copy()
    mushroom_point[2] += 2
    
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
    
    start_point = implant_path['angled_entry'].copy()
    end_point = implant_path['final_point'].copy()
    implant_dir = implant_path['implant_direction']
    
    phys_to_vox = np.linalg.inv(direction) / spacing
    
    bone_depth = 0
    current_point = start_point.copy()
    total_distance = np.linalg.norm(end_point - start_point)
    steps = int(total_distance / 0.5)
    
    jaw_z_coords = np.where(np.any(jaw_arr > 0, axis=(1,2)))[0]
    if len(jaw_z_coords) > 0:
        logger.info(f"Upper jaw Z range: {jaw_z_coords.min()}-{jaw_z_coords.max()}")
    
    logger.info(f"Start voxel: {((current_point - origin) @ phys_to_vox.T).round()}")
    logger.info(f"End voxel: {((end_point - origin) @ phys_to_vox.T).round()}")
    logger.info(f"Upper jaw shape: {jaw_arr.shape}")
    
    for i in range(max(steps, 1)):
        voxel = (current_point - origin) @ phys_to_vox.T
        voxel_zyx = np.array([voxel[2], voxel[1], voxel[0]])
        vi = tuple(int(np.clip(v, 0, jaw_arr.shape[j]-1)) for j, v in enumerate(voxel_zyx))
        
        if jaw_arr[vi] > 0:
            bone_depth += 0.5
        current_point = current_point + implant_dir * 0.5
    
    logger.info(f"Start: {start_point}, End: {end_point}")
    logger.info(f"Bone depth: {bone_depth:.1f}mm")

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
    
    z_axis = np.array([0, 0, -1])
    implant_dir = implant_path['implant_direction']
    cos_angle = np.dot(implant_dir, z_axis)
    angle_from_vertical = np.degrees(np.arccos(np.clip(cos_angle, -1, 1)))
    actual_angle = 90 - angle_from_vertical
    
    if actual_angle < config.ANGLE_MIN or actual_angle > config.ANGLE_MAX:
        issues.append(f"植入角度不合适: {actual_angle:.1f}度，期望{config.ANGLE_MIN}-{config.ANGLE_MAX}度")
    
    return issues


def generate_implant_geometry(implant_path, ref_img, config):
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
    mask_img = sitk.GetImageFromArray(mask)
    mask_img.CopyInformation(ref_img)
    sitk.WriteImage(mask_img, output_path)
    return output_path


def run_implant_planning(label_file: Optional[str] = None, side: str = 'left', output_dir: Optional[str] = None, task_id: Optional[str] = None) -> Dict[str, Any]:
    logger.info(f"Starting implant planning: label_file={label_file}, side={side}, task_id={task_id}, output_dir={output_dir}")

    if not output_dir:
        from app.config import settings
        output_dir = str(settings.OUTPUT_DIR)
        logger.info(f"Set default output_dir: {output_dir}")

    if task_id and not label_file:
        from app.config import settings
        label_file = str(settings.OUTPUT_DIR / f"{task_id}_segmentation.nii.gz")
        logger.info(f"Resolved label_file from task_id: {label_file}")

    logger.info(f"Final output_dir: {output_dir}")

    if side not in TOOTH_LABELS:
        return {
            'success': False,
            'message': f'Invalid side: {side}. Must be "left" or "right"',
            'data': None
        }

    label_path = Path(label_file)
    if not label_path.exists():
        return {
            'success': False,
            'message': f'Label file not found: {label_file}',
            'data': None
        }

    try:
        label_img = sitk.ReadImage(str(label_path))
        label_arr = sitk.GetArrayFromImage(label_img)

        unique_labels = np.unique(label_arr)
        logger.info(f"Unique labels in segmentation file: {unique_labels}")
        logger.info(f"Expected labels - right: {TOOTH_LABELS.get('right')}, left: {TOOTH_LABELS.get('left')}")

        spacing = np.array(label_img.GetSpacing())
        origin = np.array(label_img.GetOrigin())
        direction = np.array(label_img.GetDirection()).reshape(3, 3)

        config = Config(side)

        tooth_label = TOOTH_LABELS[side]
        tooth_mask_arr = extract_label(label_arr, tooth_label)
        
        if np.sum(tooth_mask_arr) == 0:
            other_side = 'right' if side == 'left' else 'left'
            tooth_label = TOOTH_LABELS[other_side]
            tooth_mask_arr = extract_label(label_arr, tooth_label)
            if np.sum(tooth_mask_arr) > 0:
                logger.warning(f"Switched to {other_side} side first molar")
        
        tooth_mask_img = sitk.GetImageFromArray(tooth_mask_arr)
        tooth_mask_img.CopyInformation(label_img)
        
        tooth_centroid = get_physical_centroid(tooth_mask_arr, spacing, origin, direction)
        if tooth_centroid is None:
            return {'success': False, 'message': '无法获取牙齿质心', 'data': None}
        
        logger.info(f"Tooth centroid: {tooth_centroid}")
        
        upper_jaw_arr = extract_label(label_arr, config.UPPER_JAW_LABEL)
        upper_jaw_img = sitk.GetImageFromArray(upper_jaw_arr)
        upper_jaw_img.CopyInformation(label_img)
        
        sinus_arr = extract_label(label_arr, config.SINUS_LABEL)
        sinus_img = sitk.GetImageFromArray(sinus_arr)
        sinus_img.CopyInformation(label_img)
        
        occlusal_normal = fit_occlusal_plane(label_arr, label_img)
        logger.info(f"Occlusal plane normal: {occlusal_normal}")
        
        occlusal_z = tooth_centroid[2]
        buccal_entry = find_buccal_entry_point(
            tooth_mask_img, upper_jaw_img, tooth_centroid,
            spacing, origin, direction, occlusal_z, side=side
        )
        
        if buccal_entry is None:
            return {'success': False, 'message': '无法找到颊侧入口点', 'data': None}
        
        logger.info(f"Buccal entry: {buccal_entry}")
        
        implant_path = calculate_implant_path(
            buccal_entry, tooth_centroid, occlusal_normal, config
        )
        
        logger.info(f"Vertical entry: {implant_path['vertical_entry']}")
        logger.info(f"Angled entry: {implant_path['angled_entry']}")
        logger.info(f"Final point: {implant_path['final_point']}")
        logger.info(f"Implant direction: {implant_path['implant_direction']}")
        
        issues = validate_implant_path(
            implant_path, upper_jaw_img, sinus_img,
            config, occlusal_normal
        )
        
        if issues:
            logger.info(f"Issues found: {issues}")
        
        result = {
            'success': True,
            'message': '规划成功' if len(issues) == 0 else '规划完成但存在警告',
            'data': {
                'vertical_entry': implant_path['vertical_entry'].tolist(),
                'angled_entry': implant_path['angled_entry'].tolist(),
                'final_point': implant_path['final_point'].tolist(),
                'implant_direction': implant_path['implant_direction'].tolist(),
                'mushroom_point': implant_path['mushroom_point'].tolist(),
                'issues': issues
            }
        }

        if output_dir:
            output_path = Path(output_dir)
            logger.info(f"output_dir: {output_dir}, output_path: {output_path}")
            output_path.mkdir(parents=True, exist_ok=True)
            logger.info(f"Output path created: {output_path}, exists: {output_path.exists()}")

            markup_data = {
                "markups": [
                    {
                        "type": "Line",
                        "name": "ImplantPath",
                        "controlPoints": [
                            implant_path['vertical_entry'].tolist(),
                            implant_path['final_point'].tolist()
                        ],
                        "coordinateSystem": "LPS",
                        "locked": False
                    },
                    {
                        "type": "Fiducial",
                        "name": "EntryPoint",
                        "controlPoints": [implant_path['vertical_entry'].tolist()],
                        "coordinateSystem": "LPS",
                        "locked": False
                    },
                    {
                        "type": "Fiducial",
                        "name": "FinalPoint",
                        "controlPoints": [implant_path['final_point'].tolist()],
                        "coordinateSystem": "LPS",
                        "locked": False
                    }
                ]
            }

            identifier = task_id or side
            output_file = output_path / f"implant_plan_{identifier}.json"
            with open(output_file, 'w') as f:
                json.dump(markup_data, f, indent=4)
            result['output_file'] = str(output_file)
            logger.info(f"Saved JSON to: {output_file}")

            logger.info("Generating implant geometry...")
            implant_mask = generate_implant_geometry(implant_path, label_img, config)
            
            nii_output_file = output_path / f"implant_plan_{identifier}.nii.gz"
            save_implant_mask(implant_mask, label_img, str(nii_output_file))
            result['implant_nii_file'] = str(nii_output_file)
            logger.info(f"Saved NII to: {nii_output_file}")

        logger.info(f"Implant planning completed successfully")
        return result

    except Exception as e:
        logger.error(f"Implant planning failed: {str(e)}")
        return {
            'success': False,
            'message': f'Planning failed: {str(e)}',
            'data': None
        }
