"""APScheduler wrapper for managing task schedules."""
import logging
from datetime import datetime
from typing import Callable, List, Optional

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.interval import IntervalTrigger
from apscheduler.triggers.date import DateTrigger
from apscheduler.triggers.cron import CronTrigger

from models import Task

logger = logging.getLogger(__name__)


class SchedulerEngine:
    def __init__(self, task_runner: Callable[[str], None]):
        self._task_runner = task_runner
        self._scheduler = BackgroundScheduler()
        self._running = False

    def start(self) -> None:
        if not self._running:
            # Create a fresh scheduler if the previous one was shut down
            if self._scheduler.state == 0:  # STATE_STOPPED after shutdown
                try:
                    self._scheduler.start()
                except Exception:
                    # Scheduler was already shutdown; create new instance
                    self._scheduler = BackgroundScheduler()
                    self._scheduler.start()
            else:
                self._scheduler.start()
            self._running = True
            logger.info("调度器已启动")

    def stop(self) -> None:
        if self._running:
            self._scheduler.shutdown(wait=False)
            self._running = False
            # Create a fresh scheduler for next start()
            self._scheduler = BackgroundScheduler()
            logger.info("调度器已停止")

    @property
    def is_running(self) -> bool:
        return self._running

    def sync_task(self, task: Task) -> None:
        """Add or update a task job in the scheduler."""
        job_id = task.id
        # Remove existing job
        existing = self._scheduler.get_job(job_id)
        if existing:
            self._scheduler.remove_job(job_id)

        if not task.enabled:
            return

        # Skip interval tasks that have already reached their max_runs
        max_runs = getattr(task, "max_runs", 0)
        if max_runs > 0 and task.schedule_type == "interval":
            if task.remaining_runs <= 0:
                logger.info("任务 '%s' 已达到次数上限 (%d/%d)，跳过调度",
                            task.name, task.max_runs_done, max_runs)
                return

        trigger = self._make_trigger(task)
        if trigger is None:
            logger.warning("任务 '%s' 无法创建触发器，跳过调度", task.name)
            return

        try:
            self._scheduler.add_job(
                self._task_runner,
                trigger=trigger,
                args=[task.id],
                id=job_id,
                replace_existing=True,
                misfire_grace_time=120,
            )
            logger.info("任务 '%s' 已加入调度", task.name)
        except Exception as e:
            logger.error("调度任务失败: %s — %s", task.name, e)

    def remove_task(self, task_id: str) -> None:
        job = self._scheduler.get_job(task_id)
        if job:
            self._scheduler.remove_job(task_id)

    def get_next_run(self, task_id: str) -> Optional[datetime]:
        job = self._scheduler.get_job(task_id)
        if job and job.next_run_time:
            return job.next_run_time.replace(tzinfo=None)
        return None

    def sync_all(self, tasks: List[Task]) -> None:
        for task in tasks:
            self.sync_task(task)

    def _make_trigger(self, task: Task):
        if task.schedule_type == "interval":
            kwargs: dict = {task.interval_unit: task.interval_value}
            if getattr(task, "jitter_enabled", False) and getattr(task, "jitter_minutes", 0) > 0:
                kwargs["jitter"] = task.jitter_minutes * 60
            return IntervalTrigger(**kwargs)

        elif task.schedule_type == "once":
            if not task.once_datetime:
                return None
            try:
                run_date = datetime.fromisoformat(task.once_datetime)
            except ValueError:
                return None
            if run_date <= datetime.now():
                return None   # Already in the past
            return DateTrigger(run_date=run_date)

        elif task.schedule_type == "daily":
            try:
                hour, minute = task.daily_time.split(":")
                return CronTrigger(hour=int(hour), minute=int(minute))
            except ValueError:
                return None

        return None
