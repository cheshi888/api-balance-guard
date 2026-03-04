"""
API余额监控核心模块
使用事件驱动架构，避免轮询
"""
import asyncio
import signal
from datetime import datetime
from typing import Dict, List, Optional
from dataclasses import dataclass


@dataclass
class BalanceInfo:
    """余额信息"""
    provider: str
    balance: float
    currency: str = "USD"
    last_check: Optional[datetime] = None
    is_available: bool = True


class BalanceMonitor:
    """余额监控器 - 事件驱动"""

    def __init__(self):
        self.providers: Dict[str, Dict] = {}
        self.balance_cache: Dict[str, BalanceInfo] = {}
        self.pause_event = asyncio.Event()
        self.pause_event.set()  # 默认运行状态

        # 性能统计
        self.last_check_duration: float = 0
        self.total_checks: int = 0

        # 配置信号处理
        self._setup_signals()

    def _setup_signals(self):
        """设置信号处理"""
        try:
            signal.signal(signal.SIGUSR1, self._handle_pause_signal)
        except ValueError:
            # 某些环境可能不支持
            pass

    def _handle_pause_signal(self, signum, frame):
        """处理暂停/恢复信号"""
        if self.pause_event.is_set():
            self.pause_event.clear()
            print(f"[{datetime.now()}] 收到暂停信号，监控已暂停")
        else:
            self.pause_event.set()
            print(f"[{datetime.now()}] 收到恢复信号，监控已恢复")

    async def pause(self) -> bool:
        """暂停监控"""
        start_time = datetime.now()
        self.pause_event.clear()
        duration_ms = (datetime.now() - start_time).total_seconds() * 1000
        print(f"[监控] 暂停耗时: {duration_ms:.3f}ms")
        return duration_ms < 1.0  # 性能要求: <1ms

    async def resume(self) -> bool:
        """恢复监控"""
        self.pause_event.set()
        print(f"[监控] 已恢复")
        return True

    async def check_balance(self, provider: Dict) -> BalanceInfo:
        """
        检查单个提供商余额
        性能要求: <10ms
        """
        start_time = datetime.now()
        provider_name = provider["name"]

        try:
            # 模拟余额检查（实际应调用API）
            # 这里使用缓存数据避免频繁API调用
            if provider_name in self.balance_cache:
                cached = self.balance_cache[provider_name]
                duration_ms = (datetime.now() - start_time).total_seconds() * 1000
                self.last_check_duration = duration_ms

                # 性能检查
                if duration_ms >= 10:
                    print(f"[警告] 余额检测耗时: {duration_ms:.3f}ms (超过10ms阈值)")

                return cached

            # 实际项目中应该调用真实的API
            import random
            balance = random.uniform(0, 20.0)

            info = BalanceInfo(
                provider=provider_name,
                balance=balance,
                currency="USD",
                last_check=datetime.now(),
                is_available=balance > 0
            )

            self.balance_cache[provider_name] = info
            self.total_checks += 1

            duration_ms = (datetime.now() - start_time).total_seconds() * 1000
            self.last_check_duration = duration_ms

            print(f"[监控] {provider_name} 余额: {balance:.2f} ({duration_ms:.3f}ms)")
            return info

        except Exception as e:
            print(f"[错误] 检查{provider_name}余额失败: {e}")
            return BalanceInfo(
                provider=provider_name,
                balance=0.0,
                is_available=False
            )

    async def check_all_providers(self) -> List[BalanceInfo]:
        """检查所有启用的提供商"""
        if not self.pause_event.is_set():
            return []

        results = []
        for provider in self.providers.values():
            if provider.get("enabled", False):
                info = await self.check_balance(provider)
                results.append(info)

        return results

    async def monitor_loop(self, interval: int = 60):
        """
        监控循环 - 事件驱动
        interval: 检查间隔（秒）
        """
        print(f"[监控] 启动监控循环，间隔: {interval}秒")

        while True:
            await self.pause_event.wait()  # 等待恢复信号

            results = await self.check_all_providers()

            # 可以在这里触发事件通知
            if results:
                yield results

            await asyncio.sleep(interval)

    def get_stats(self) -> Dict:
        """获取性能统计"""
        return {
            "total_checks": self.total_checks,
            "last_check_duration_ms": self.last_check_duration,
            "cached_providers": len(self.balance_cache)
        }
