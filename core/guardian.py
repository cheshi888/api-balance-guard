"""
API余额监控守护进程主模块
整合所有核心功能
"""
import asyncio
import signal
import yaml
from datetime import datetime
from typing import Dict, List, Optional

from .monitor import BalanceMonitor
from .pause_manager import PauseManager
from .gene_capsule import GeneCompressor
from .telegram_notifier import TelegramNotifier
from .provider_switcher import ProviderSwitcher


class APIGuardian:
    """API余额守护进程"""

    def __init__(self, config_dir: str = "config"):
        self.config_dir = config_dir

        # 核心模块
        self.monitor = BalanceMonitor()
        self.pause_manager = PauseManager()
        self.compressor = GeneCompressor(max_size_kb=5)
        self.notifier = TelegramNotifier()
        self.switcher = ProviderSwitcher()

        # 配置
        self.config: Dict = {}
        self.thresholds: Dict = {}

        # 运行状态
        self.running = False
        self.last_alerts: Dict[str, datetime] = {}

        # 设置信号处理
        self._setup_signals()

    def _setup_signals(self):
        """设置信号处理"""
        try:
            signal.signal(signal.SIGTERM, self._handle_shutdown)
            signal.signal(signal.SIGINT, self._handle_shutdown)
        except ValueError:
            pass

    def _handle_shutdown(self, signum, frame):
        """处理关闭信号"""
        print(f"\n[{datetime.now()}] 收到关闭信号，正在优雅关闭...")
        self.running = False

    def load_config(self):
        """加载配置文件"""
        import os

        # 加载providers配置
        providers_path = os.path.join(self.config_dir, "providers.yaml")
        with open(providers_path, 'r') as f:
            providers_config = yaml.safe_load(f)

        # 加载thresholds配置
        thresholds_path = os.path.join(self.config_dir, "thresholds.yaml")
        with open(thresholds_path, 'r') as f:
            self.thresholds = yaml.safe_load(f)["thresholds"]

        # 初始化各模块
        self.monitor.providers = {
            p["name"]: p for p in providers_config["providers"]
        }
        self.switcher.load_providers(providers_config["providers"])

        # 设置压缩器参数
        backup_size = self.thresholds["performance"]["backup_max_size"]
        self.compressor.max_size_kb = backup_size

        # 设置通知器冷却
        self.notifier.cooldown = self.thresholds["notifications"]["cooldown"]
        self.notifier.critical_cooldown = self.thresholds["notifications"]["critical_cooldown"]

        print(f"[配置] 已加载 {len(self.monitor.providers)} 个提供商")
        print(f"[配置] 警告阈值: {self.thresholds['balance']['warning']}, 严重阈值: {self.thresholds['balance']['critical']}")

    async def check_and_alert(self, balance_info: Dict) -> bool:
        """检查余额并发送警报"""
        provider = balance_info["provider"]
        balance = balance_info["balance"]

        warning_threshold = self.thresholds["balance"]["warning"]
        critical_threshold = self.thresholds["balance"]["critical"]

        # 判断是否需要警报
        if balance < critical_threshold:
            await self.notifier.send_low_balance_alert(provider, balance)

            # 自动切换
            decision = self.switcher.make_switch_decision(
                provider, balance, warning_threshold, critical_threshold
            )
            if decision.should_switch:
                await self.switcher.auto_switch(decision)
                await self.notifier.send_switch_alert(
                    decision.current_provider,
                    decision.target_provider
                )

            return True

        elif balance < warning_threshold:
            await self.notifier.send_low_balance_alert(provider, balance)

            decision = self.switcher.make_switch_decision(
                provider, balance, warning_threshold, critical_threshold
            )
            if decision.should_switch:
                await self.switcher.auto_switch(decision)
                await self.notifier.send_switch_alert(
                    decision.current_provider,
                    decision.target_provider
                )

            return True

        return False

    async def backup_balance_state(self, balance_list: List[Dict]):
        """备份余额状态"""
        capsules = self.compressor.batch_compress(balance_list)

        for capsule in capsules:
            # 保存备份
            backup_path = f"backup/{capsule.provider}_{capsule.timestamp}.json"
            import os
            os.makedirs("backup", exist_ok=True)

            self.compressor.save_capsule(capsule, backup_path)

    async def monitor_loop(self):
        """主监控循环"""
        interval = self.thresholds["balance"]["check_interval"]
        print(f"\n[守护] 启动监控循环，间隔: {interval}秒\n")

        while self.running:
            await self.pause_manager.wait_for_resume()

            # 检查余额
            results = await self.monitor.check_all_providers()

            if results:
                # 转换为字典格式
                balance_list = [
                    {
                        "provider": r.provider,
                        "balance": r.balance,
                        "currency": r.currency,
                        "last_check": r.last_check,
                        "is_available": r.is_available
                    }
                    for r in results
                ]

                # 检查并警报
                for info in balance_list:
                    await self.check_and_alert(info)

                # 备份
                await self.backup_balance_state(balance_list)

            await asyncio.sleep(interval)

    async def start(self):
        """启动守护进程"""
        print(f"[{datetime.now()}] API余额守护进程启动")
        print("=" * 50)

        # 加载配置
        self.load_config()

        # 启动
        self.running = True

        try:
            await self.monitor_loop()
        except asyncio.CancelledError:
            print(f"[{datetime.now()}] 监控循环已取消")
        except Exception as e:
            print(f"[错误] 监控循环异常: {e}")
            raise
        finally:
            print(f"[{datetime.now()}] 守护进程已停止")

    def get_status(self) -> Dict:
        """获取完整状态"""
        return {
            "running": self.running,
            "monitor": self.monitor.get_stats(),
            "pause_manager": self.pause_manager.get_status(),
            "switcher": self.switcher.get_status(),
            "notifier": self.notifier.get_notification_stats(),
            "current_provider": self.switcher.current_provider
        }


async def main():
    """主函数"""
    import sys
    import os

    # 确保在正确的工作目录
    script_dir = os.path.dirname(os.path.abspath(__file__))
    os.chdir(os.path.join(script_dir, ".."))

    guardian = APIGuardian(config_dir="config")
    await guardian.start()


if __name__ == "__main__":
    asyncio.run(main())
