"""Segmentation prediction endpoints."""
import logging
from pathlib import Path

from fastapi import APIRouter, File, UploadFile, HTTPException, BackgroundTasks

from app.config import settings
from app.core.task_manager import task_manager, TaskStatus
from app.schemas import PredictResponse
from app.services.segmentation import run_segmentation_task
from app.utils import validate_file_extension, get_file_extension

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api", tags=["segmentation"])


@router.post("/predict", response_model=PredictResponse)
async def predict(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...)
):
    if not file.filename:
        raise HTTPException(status_code=400, detail="No file provided")

    if not validate_file_extension(file.filename):
        raise HTTPException(
            status_code=400,
            detail="Unsupported file format. Only .nii.gz and .mha files are supported."
        )

    task = task_manager.create_task()
    task_id = task.task_id

    try:
        task_manager.update_task_status(
            task_id,
            TaskStatus.UPLOADING,
            "Uploading file..."
        )

        ext = get_file_extension(file.filename)
        input_filename = f"{task_id}{ext}"
        input_path = settings.UPLOAD_DIR / input_filename

        content = await file.read()
        if len(content) > settings.MAX_FILE_SIZE:
            raise HTTPException(
                status_code=400,
                detail=f"File too large. Maximum size is {settings.MAX_FILE_SIZE / 1024 / 1024}MB"
            )

        with open(input_path, 'wb') as f:
            f.write(content)

        task_manager.set_task_input_file(task_id, input_path)
        logger.info(f"File saved: {input_path}")

        output_filename = f"{task_id}_segmentation.nii.gz"
        output_path = settings.OUTPUT_DIR / output_filename

        background_tasks.add_task(
            run_segmentation_task,
            task_id,
            input_path,
            output_path
        )

        return PredictResponse(
            task_id=task_id,
            message="File uploaded successfully, segmentation task started"
        )

    except HTTPException:
        task_manager.set_task_error(task_id, "File upload failed")
        raise
    except Exception as e:
        error_msg = f"Failed to process upload: {str(e)}"
        logger.error(error_msg)
        task_manager.set_task_error(task_id, error_msg)
        raise HTTPException(status_code=500, detail=error_msg)