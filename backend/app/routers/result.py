"""Result download endpoint."""
from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

from app.core.task_manager import task_manager, TaskStatus

router = APIRouter(prefix="/api", tags=["result"])


@router.get("/result/{task_id}")
async def get_result(task_id: str):
    """Download the segmentation result file."""
    task = task_manager.get_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    if task.status == TaskStatus.ERROR:
        raise HTTPException(
            status_code=400,
            detail=f"Task failed: {task.error_message}"
        )

    if task.status != TaskStatus.COMPLETE:
        raise HTTPException(
            status_code=202,
            detail=f"Task is still processing. Current status: {task.status.value}"
        )

    if not task.output_file or not task.output_file.exists():
        raise HTTPException(status_code=404, detail="Result file not found")

    return FileResponse(
        path=task.output_file,
        filename=f"segmentation_{task_id}.nii.gz",
        media_type="application/gzip"
    )