"""
任务暂停管理模块
快速响应信号，<1ms暂停
"""
import asyncio
from typing import Callable, List
from datetime import datetime


class PauseManager:
    """任务暂停管理器 - <1ms响应"""

    def __init__(self):
        self.pause_event = asyncio.Event()
        self.pause_event.set()  # 默认运行状态
        self.paused_at: Optional[datetime] = None
        self.paused_tasks: List[str] = []

        # 注册的回调函数
        self.on_pause_callbacks: List[Callable] = []
        self.on_resume_callbacks: List[Callable] = []

    def register_callbacks(self, on_pause: Callable = None, on_resume: Callable = None):
        """注册暂停/恢复回调"""
        if on_pause:
            self.on_pause_callbacks.append(on_pause)
        if on_resume:
            self.on_resume_callbacks.append(on_resume)

    async def pause(self, task_id: str = None) -> float:
        """
        暂停任务
        性能要求: <1ms
        """
        start_time = datetime.now()

        if not self.pause_event.is_set():
            return 0.0  # 已经暂停

        self.pause_event.clear()
        self.paused_at = datetime.now()

        if task_id:
            self.paused_tasks.append(task_id)

        # 执行暂停回调
        for callback in self.on_pause_callbacks:
            try:
                if asyncio.iscoroutinefunction(callback):
                    await callback()
                else:
                    callback()
            except Exception as e:
                print(f"[错误] 暂停回调执行失败: {e}")

        duration_ms = (datetime.now() - start_time).total_seconds() * 1000

        if duration_ms >= 1.0:
            print(f"[警告] 暂停耗时: {duration_ms:.3f}ms (超过1ms阈值)")
        else:
            print(f"[暂停管理] 暂停完成: {duration_ms:.3f}ms")

        return duration_ms

    async def resume(self, task_id: str = None) -> float:
        """恢复任务"""
        start_time = datetime.now()

        if task_id and task_id in self.paused_tasks:
            self.paused_tasks.remove(task_id)

        if self.paused_tasks:
            return 0.0  # 还有任务暂停中

        self.pause_event.set()
        self.paused_at = None

        # 执行恢复回调
        for callback in self.on_resume_callbacks:
            try:
                if asyncio.iscoroutinefunction(callback):
                    await callback()
                else:
                    callback()
            except Exception as e:
                print(f"[错误] 恢复回调执行失败: {e}")

        duration_ms = (datetime.now() - start_time).total_seconds() * 1000
        print(f"[暂停管理] 恢复完成: {duration_ms:.3f}ms")

        return duration_ms

    async def wait_for_resume(self):
        """等待恢复"""
        await self.pause_event.wait()

    def is_paused(self) -> bool:
        """是否暂停状态"""
        return not self.pause_event.is_set()

    def get_status(self) -> dict:
        """获取状态"""
        return {
            "is_paused": self.is_paused(),
            "paused_at": self.paused_at.isoformat() if self.paused_at else None,
            "paused_tasks": len(self.paused_tasks),
            "paused_task_ids": self.paused_tasks.copy()
        }
