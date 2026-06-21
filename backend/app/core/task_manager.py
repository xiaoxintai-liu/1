import uuid
import time
import threading
from enum import Enum
from typing import Dict, Optional, Callable
from dataclasses import dataclass, field
from pathlib import Path
import logging

from app.config import settings

logger = logging.getLogger(__name__)


class TaskStatus(Enum):
    PENDING = "pending"
    UPLOADING = "uploading"
    PREPROCESSING = "preprocessing"
    INFERRING = "inferring"
    POSTPROCESSING = "postprocessing"
    COMPLETE = "complete"
    ERROR = "error"


@dataclass
class Task:
    task_id: str
    status: TaskStatus
    progress: int = 0
    message: str = ""
    input_file: Optional[Path] = None
    output_file: Optional[Path] = None
    created_at: float = field(default_factory=time.time)
    updated_at: float = field(default_factory=time.time)
    error_message: Optional[str] = None

    # SSE callbacks
    _progress_callbacks: list = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "task_id": self.task_id,
            "status": self.status.value,
            "progress": self.progress,
            "message": self.message,
            "stage": self.status.value,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "error_message": self.error_message,
            "output_file": str(self.output_file) if self.output_file else None
        }

    def update_progress(self, progress: int, message: str, status: Optional[TaskStatus] = None):
        self.progress = progress
        self.message = message
        if status:
            self.status = status
        self.updated_at = time.time()

        # Notify all SSE subscribers
        for callback in self._progress_callbacks:
            try:
                callback(self.to_dict())
            except Exception as e:
                logger.error(f"Error notifying progress callback: {e}")

    def register_callback(self, callback: Callable):
        self._progress_callbacks.append(callback)

    def unregister_callback(self, callback: Callable):
        if callback in self._progress_callbacks:
            self._progress_callbacks.remove(callback)


class TaskManager:
    def __init__(self):
        self._tasks: Dict[str, Task] = {}
        self._lock = threading.RLock()
        self._cleanup_thread: Optional[threading.Thread] = None
        self._stop_cleanup = threading.Event()
        self._start_cleanup_thread()

    def _start_cleanup_thread(self):
        def cleanup_loop():
            while not self._stop_cleanup.wait(settings.TASK_CLEANUP_INTERVAL):
                self._cleanup_old_tasks()

        self._cleanup_thread = threading.Thread(target=cleanup_loop, daemon=True)
        self._cleanup_thread.start()

    def _cleanup_old_tasks(self):
        current_time = time.time()
        with self._lock:
            tasks_to_remove = []
            for task_id, task in self._tasks.items():
                # Remove completed or error tasks older than TASK_MAX_AGE
                if task.status in [TaskStatus.COMPLETE, TaskStatus.ERROR]:
                    if current_time - task.updated_at > settings.TASK_MAX_AGE:
                        tasks_to_remove.append(task_id)
                        # Clean up files
                        self._cleanup_task_files(task)

            for task_id in tasks_to_remove:
                del self._tasks[task_id]
                logger.info(f"Cleaned up old task: {task_id}")

    def _cleanup_task_files(self, task: Task):
        try:
            if task.input_file and task.input_file.exists():
                task.input_file.unlink()
                logger.info(f"Deleted input file: {task.input_file}")
            if task.output_file and task.output_file.exists():
                task.output_file.unlink()
                logger.info(f"Deleted output file: {task.output_file}")
        except Exception as e:
            logger.error(f"Error cleaning up task files: {e}")

    def create_task(self) -> Task:
        task_id = str(uuid.uuid4())
        task = Task(
            task_id=task_id,
            status=TaskStatus.PENDING,
            message="任务已创建，等待处理"
        )
        with self._lock:
            self._tasks[task_id] = task
        logger.info(f"Created task: {task_id}")
        return task

    def get_task(self, task_id: str) -> Optional[Task]:
        with self._lock:
            return self._tasks.get(task_id)

    def update_task_status(self, task_id: str, status: TaskStatus, message: Optional[str] = None):
        task = self.get_task(task_id)
        if task:
            if message:
                task.update_progress(task.progress, message, status)
            else:
                task.status = status
                task.updated_at = time.time()
            logger.info(f"Updated task {task_id} status to {status.value}")

    def update_task_progress(self, task_id: str, progress: int, message: str):
        task = self.get_task(task_id)
        if task:
            task.update_progress(progress, message)

    def set_task_input_file(self, task_id: str, input_file: Path):
        task = self.get_task(task_id)
        if task:
            task.input_file = input_file
            task.updated_at = time.time()

    def set_task_output_file(self, task_id: str, output_file: Path):
        task = self.get_task(task_id)
        if task:
            task.output_file = output_file
            task.updated_at = time.time()

    def set_task_error(self, task_id: str, error_message: str):
        task = self.get_task(task_id)
        if task:
            task.status = TaskStatus.ERROR
            task.error_message = error_message
            task.message = error_message
            task.updated_at = time.time()
            # Notify callbacks
            for callback in task._progress_callbacks:
                try:
                    callback(task.to_dict())
                except Exception as e:
                    logger.error(f"Error notifying error callback: {e}")
            logger.error(f"Task {task_id} error: {error_message}")

    def register_progress_callback(self, task_id: str, callback: Callable):
        task = self.get_task(task_id)
        if task:
            task.register_callback(callback)

    def unregister_progress_callback(self, task_id: str, callback: Callable):
        task = self.get_task(task_id)
        if task:
            task.unregister_callback(callback)

    def stop(self):
        self._stop_cleanup.set()
        if self._cleanup_thread:
            self._cleanup_thread.join(timeout=5)


# Global task manager instance
task_manager = TaskManager()
