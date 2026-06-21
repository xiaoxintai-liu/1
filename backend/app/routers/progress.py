"""Task progress and status endpoints."""
import json
import asyncio
from typing import AsyncGenerator

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse

from app.core.task_manager import task_manager, TaskStatus
from app.schemas import TaskStatusResponse

router = APIRouter(prefix="/api", tags=["progress"])


@router.get("/progress/{task_id}")
async def progress_stream(task_id: str) -> StreamingResponse:
    """Server-Sent Events endpoint for real-time progress updates."""
    task = task_manager.get_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    async def event_generator() -> AsyncGenerator[str, None]:
        queue = asyncio.Queue()

        def callback(data):
            try:
                queue.put_nowait(data)
            except asyncio.QueueFull:
                pass

        task_manager.register_progress_callback(task_id, callback)

        try:
            current_task = task_manager.get_task(task_id)
            if not current_task:
                yield f"data: {json.dumps({'error': 'Task not found'})}\n\n"
                return

            yield f"data: {json.dumps(current_task.to_dict())}\n\n"

            if current_task.status in [TaskStatus.COMPLETE, TaskStatus.ERROR]:
                yield f"data: {json.dumps(current_task.to_dict())}\n\n"
                return

            while current_task.status not in [TaskStatus.COMPLETE, TaskStatus.ERROR]:
                try:
                    data = await asyncio.wait_for(queue.get(), timeout=1.0)
                    yield f"data: {json.dumps(data)}\n\n"
                    current_task = task_manager.get_task(task_id)
                    if not current_task or current_task.status in [TaskStatus.COMPLETE, TaskStatus.ERROR]:
                        break
                except asyncio.TimeoutError:
                    yield f"data: {json.dumps({'heartbeat': True})}\n\n"
                    current_task = task_manager.get_task(task_id)
                    if not current_task or current_task.status in [TaskStatus.COMPLETE, TaskStatus.ERROR]:
                        break

            current_task = task_manager.get_task(task_id)
            if current_task:
                yield f"data: {json.dumps(current_task.to_dict())}\n\n"

        finally:
            task_manager.unregister_progress_callback(task_id, callback)

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
            "Access-Control-Allow-Origin": "*"
        }
    )


@router.get("/status/{task_id}", response_model=TaskStatusResponse)
async def get_status(task_id: str):
    """Get current task status (non-SSE)."""
    task = task_manager.get_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    return TaskStatusResponse(
        task_id=task.task_id,
        status=task.status.value,
        progress=task.progress,
        message=task.message,
        stage=task.status.value
    )