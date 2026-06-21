"""Implant planning endpoints."""
import logging
import uuid
from pathlib import Path

from fastapi import APIRouter, HTTPException, UploadFile, File
from fastapi.responses import FileResponse

from app.schemas import ImplantPlanRequest, ImplantPlanResponse
from app.services.implant_planner import run_implant_planning

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api", tags=["implant_planning"])


@router.post("/implant/upload")
async def upload_label_file(file: UploadFile = File(...)):
    """Upload a label file for implant planning."""
    from app.config import settings
    
    if not file.filename:
        raise HTTPException(status_code=400, detail="No file provided")
    
    if not file.filename.endswith(('.nii', '.nii.gz')):
        raise HTTPException(status_code=400, detail="Unsupported file format. Only .nii and .nii.gz are supported.")
    
    task_id = str(uuid.uuid4())[:8]
    filename = f"{task_id}_{file.filename}"
    file_path = settings.OUTPUT_DIR / filename
    
    try:
        content = await file.read()
        with open(file_path, 'wb') as f:
            f.write(content)
    except Exception as e:
        logger.error(f"Failed to save upload file: {e}")
        raise HTTPException(status_code=500, detail="Failed to save file")
    
    return {
        "success": True,
        "label_file": str(file_path),
        "task_id": task_id
    }


@router.post("/implant/plan", response_model=ImplantPlanResponse)
async def plan_implant(request: ImplantPlanRequest):
    """Plan implant placement based on tooth segmentation."""
    if not request.label_file and not request.task_id:
        raise HTTPException(status_code=400, detail="No label file or task_id provided")

    label_file = request.label_file
    if request.task_id and not label_file:
        from app.config import settings
        label_file = str(settings.OUTPUT_DIR / f"{request.task_id}_segmentation.nii.gz")

    label_path = Path(label_file)
    if not label_path.exists():
        raise HTTPException(status_code=404, detail=f"Label file not found: {label_file}")

    try:
        result = run_implant_planning(
            label_file=label_file,
            side=request.side,
            output_dir=request.output_dir,
            task_id=request.task_id
        )

        if not result['success']:
            raise HTTPException(status_code=400, detail=result['message'])

        return ImplantPlanResponse(
            success=True,
            message=result['message'],
            data=result['data'],
            output_file=result.get('output_file'),
            implant_nii_file=result.get('implant_nii_file')
        )

    except HTTPException:
        raise
    except Exception as e:
        error_msg = f"Implant planning failed: {str(e)}"
        logger.error(error_msg)
        raise HTTPException(status_code=500, detail=error_msg)


@router.get("/implant/download")
async def download_implant_result(task_id: str = None, side: str = None):
    """Download the implant planning result file (nii.gz)."""
    from app.config import settings
    import os
    
    identifier = task_id or side
    logger.info(f"Download request: task_id={task_id}, side={side}, identifier={identifier}")
    logger.info(f"OUTPUT_DIR: {settings.OUTPUT_DIR}")
    logger.info(f"OUTPUT_DIR exists: {settings.OUTPUT_DIR.exists()}")
    logger.info(f"OUTPUT_DIR absolute: {settings.OUTPUT_DIR.absolute()}")
    
    if settings.OUTPUT_DIR.exists():
        files = list(settings.OUTPUT_DIR.glob("*"))
        logger.info(f"Files in OUTPUT_DIR: {files}")
    
    file_path = settings.OUTPUT_DIR / f"implant_plan_{identifier}.nii.gz"
    media_type = "application/gzip"
    filename = f"implant_plan_{identifier}.nii.gz"
    
    logger.info(f"Looking for file: {file_path}")
    logger.info(f"File exists: {file_path.exists()}")
    
    if not file_path.exists():
        raise HTTPException(status_code=404, detail=f"File not found: {file_path}")
    
    return FileResponse(
        path=file_path,
        filename=filename,
        media_type=media_type
    )