import os
import gc
import sys
from pathlib import Path
from typing import Callable, Optional
import logging

import numpy as np
import torch
from batchgenerators.utilities.file_and_folder_operations import load_json, join
from nnunetv2.imageio.simpleitk_reader_writer import SimpleITKIO

# Add parent directory to path to import from inference script
sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))

logger = logging.getLogger(__name__)

# Import from the existing inference script
from inference_script_semseg_only_customInf2 import (
    CustomPredictor,
    postprocess,
    map_labels_to_toothfairy
)


class InferenceEngine:
    def __init__(self, model_dir: Path, folds: list = [0, 1]):
        self.model_dir = model_dir
        self.folds = folds
        self.predictor: Optional[CustomPredictor] = None
        self._initialized = False

    def initialize(self):
        if self._initialized:
            return

        logger.info(f"Initializing inference engine with model from {self.model_dir}")
        logger.info(f"Using folds: {self.folds}")

        os.environ['nnUNet_compile'] = 'f'

        self.predictor = CustomPredictor(
            tile_step_size=0.5,
            use_mirroring=True,
            use_gaussian=True,
            perform_everything_on_device=False,
            allow_tqdm=True
        )

        self.predictor.initialize_from_trained_model_folder(
            str(self.model_dir),
            use_folds=self.folds,
            checkpoint_name='checkpoint_final.pth'
        )

        self._initialized = True
        logger.info("Inference engine initialized successfully")

    def predict(
        self,
        input_path: Path,
        output_path: Path,
        progress_callback: Optional[Callable[[int, str], None]] = None
    ) -> bool:
        if not self._initialized:
            self.initialize()

        try:
            # Report preprocessing start
            if progress_callback:
                progress_callback(10, "正在加载图像...")

            # Read input image
            rw = SimpleITKIO()
            im, prop = rw.read_images([input_path])

            if progress_callback:
                progress_callback(20, "正在进行预处理...")

            # Run prediction
            if progress_callback:
                progress_callback(30, "正在进行AI推理（这可能需要几分钟）...")

            with torch.no_grad():
                semseg_pred = self.predictor.predict_single_npy_array(
                    im, prop, None
                )
                torch.cuda.empty_cache()
                gc.collect()

            if progress_callback:
                progress_callback(70, "正在进行后处理...")

            # Postprocess
            vol_per_voxel = np.prod(prop['spacing'])
            semseg_pred = postprocess(semseg_pred, vol_per_voxel, verbose=True)

            if progress_callback:
                progress_callback(85, "正在映射标签...")

            # Map labels to ToothFairy format
            semseg_pred = map_labels_to_toothfairy(semseg_pred)

            if progress_callback:
                progress_callback(95, "正在保存结果...")

            # Save output
            rw.write_seg(semseg_pred, output_path, prop)

            if progress_callback:
                progress_callback(100, "分割完成")

            logger.info(f"Prediction completed: {output_path}")
            return True

        except Exception as e:
            logger.error(f"Prediction failed: {e}")
            raise

    def cleanup(self):
        if self.predictor is not None:
            del self.predictor
            self.predictor = None
        torch.cuda.empty_cache()
        gc.collect()
        self._initialized = False
        logger.info("Inference engine cleaned up")


# Global inference engine instance
inference_engine: Optional[InferenceEngine] = None


def get_inference_engine() -> InferenceEngine:
    global inference_engine
    if inference_engine is None:
        from app.config import settings
        inference_engine = InferenceEngine(
            model_dir=settings.MODEL_DIR,
            folds=settings.MODEL_FOLDS
        )
    return inference_engine


def run_inference(
    task_id: str,
    input_path: Path,
    output_path: Path,
    progress_callback: Optional[Callable[[int, str], None]] = None
) -> bool:
    engine = get_inference_engine()
    return engine.predict(input_path, output_path, progress_callback)
