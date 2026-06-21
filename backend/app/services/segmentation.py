"""Segmentation task execution logic."""
import asyncio
import logging
from pathlib import Path

from app.core.task_manager import task_manager, TaskStatus
from app.services.inference import run_inference

logger = logging.getLogger(__name__)


def run_segmentation_task_sync(task_id: str, input_path: Path, output_path: Path):
    """Synchronous background task to run segmentation."""
    try:
        task_manager.update_task_status(
            task_id,
            TaskStatus.PREPROCESSING,
            "Start preprocessing"
        )

        def progress_callback(progress: int, message: str):
            if progress < 30:
                status = TaskStatus.PREPROCESSING
            elif progress < 70:
                status = TaskStatus.INFERRING
            elif progress < 100:
                status = TaskStatus.POSTPROCESSING
            else:
                status = TaskStatus.COMPLETE

            task_manager.update_task_progress(task_id, progress, message)
            if status != TaskStatus.COMPLETE:
                task_manager.update_task_status(task_id, status)

        success = run_inference(
            task_id=task_id,
            input_path=input_path,
            output_path=output_path,
            progress_callback=progress_callback
        )

        if success:
            task_manager.set_task_output_file(task_id, output_path)
            task_manager.update_task_status(
                task_id,
                TaskStatus.COMPLETE,
                "Segmentation complete"
            )
            logger.info(f"Task {task_id} completed successfully")
        else:
            raise Exception("Inference returned False")

    except Exception as e:
        error_msg = f"Segmentation failed: {str(e)}"
        logger.error(f"Task {task_id} failed: {error_msg}")
        task_manager.set_task_error(task_id, error_msg)


async def run_segmentation_task(task_id: str, input_path: Path, output_path: Path):
    """Wrapper to run segmentation task in a thread pool."""
    loop = asyncio.get_event_loop()
    await loop.run_in_executor(None, run_segmentation_task_sync, task_id, input_path, output_path)
