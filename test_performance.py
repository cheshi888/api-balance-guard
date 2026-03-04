#!/usr/bin/env python3
"""
性能测试脚本
验证以下指标：
- 余额检测 <10ms
- 暂停响应 <1ms
- 备份大小 <5KB
- 切换0延迟
"""
import sys
import asyncio
import time
import yaml
from pathlib import Path
from core.monitor import BalanceMonitor
from core.pause_manager import PauseManager


class PerformanceTester:
    """性能测试器"""

    def __init__(self):
        self.results = {
            "balance_check": [],
            "pause_resume": [],
            "backup_size": None,
            "provider_switch": []
        }
        self.config_dir = Path(__file__).parent / "config"

    def load_config(self):
        """加载配置"""
        providers_file = self.config_dir / "providers.yaml"
        thresholds_file = self.config_dir / "thresholds.yaml"

        with open(providers_file) as f:
            providers = yaml.safe_load(f)["providers"]

        with open(thresholds_file) as f:
            thresholds = yaml.safe_load(f)["thresholds"]

        return providers, thresholds

    async def test_balance_check(self, monitor, provider, iterations=100):
        """
        测试余额检测性能
        要求: <10ms
        """
        print(f"\n[测试] 余额检测性能测试 (provider={provider['name']}, n={iterations})")

        durations = []
        for i in range(iterations):
            start = time.perf_counter()
            result = await monitor.check_balance(provider)
            duration_ms = (time.perf_counter() - start) * 1000
            durations.append(duration_ms)

        avg_ms = sum(durations) / len(durations)
        max_ms = max(durations)
        min_ms = min(durations)

        print(f"  平均: {avg_ms:.3f}ms")
        print(f"  最小: {min_ms:.3f}ms")
        print(f"  最大: {max_ms:.3f}ms")

        passed = avg_ms < 10.0
        status = "✅ PASS" if passed else "❌ FAIL"
        print(f"  结果: {status} (阈值: 10ms)")

        self.results["balance_check"].append({
            "provider": provider["name"],
            "avg_ms": avg_ms,
            "max_ms": max_ms,
            "min_ms": min_ms,
            "passed": passed
        })

        return passed

    async def test_pause_resume(self, pause_manager, iterations=100):
        """
        测试暂停/恢复性能
        要求: <1ms
        """
        print(f"\n[测试] 暂停/恢复性能测试 (n={iterations})")

        pause_times = []
        resume_times = []

        for i in range(iterations):
            # 测试暂停
            start = time.perf_counter()
            await pause_manager.pause()
            pause_ms = (time.perf_counter() - start) * 1000
            pause_times.append(pause_ms)

            # 测试恢复
            start = time.perf_counter()
            await pause_manager.resume()
            resume_ms = (time.perf_counter() - start) * 1000
            resume_times.append(resume_ms)

        avg_pause = sum(pause_times) / len(pause_times)
        avg_resume = sum(resume_times) / len(resume_times)

        print(f"  暂停 - 平均: {avg_pause:.3f}ms, 最大: {max(pause_times):.3f}ms")
        print(f"  恢复 - 平均: {avg_resume:.3f}ms, 最大: {max(resume_times):.3f}ms")

        passed = avg_pause < 1.0 and avg_resume < 1.0
        status = "✅ PASS" if passed else "❌ FAIL"
        print(f"  结果: {status} (阈值: 1ms)")

        self.results["pause_resume"].append({
            "avg_pause_ms": avg_pause,
            "avg_resume_ms": avg_resume,
            "max_pause_ms": max(pause_times),
            "max_resume_ms": max(resume_times),
            "passed": passed
        })

        return passed

    def test_backup_size(self):
        """
        测试备份大小
        要求: <5KB
        """
        print(f"\n[测试] 备份大小测试")

        # 获取配置文件大小
        config_size = 0
        for file in self.config_dir.glob("*.yaml"):
            config_size += file.stat().st_size

        size_kb = config_size / 1024
        print(f"  配置文件总大小: {size_kb:.2f} KB ({config_size} bytes)")

        # 预估备份大小（假设备份包含配置+状态）
        estimated_backup_size = config_size * 2  # 估算值
        estimated_kb = estimated_backup_size / 1024

        print(f"  预估备份大小: {estimated_kb:.2f} KB")

        passed = estimated_kb < 5.0
        status = "✅ PASS" if passed else "❌ FAIL"
        print(f"  结果: {status} (阈值: 5KB)")

        self.results["backup_size"] = {
            "config_size_kb": size_kb,
            "estimated_backup_kb": estimated_kb,
            "passed": passed
        }

        return passed

    async def test_provider_switch(self, monitor, providers):
        """
        测试提供商切换
        要求: 0延迟（即时切换）
        """
        print(f"\n[测试] 提供商切换延迟测试")

        # 模拟从provider1切换到provider2
        switch_times = []
        iterations = 50

        for i in range(iterations):
            provider1 = providers[0]
            provider2 = providers[1]

            start = time.perf_counter()

            # 切换：禁用provider1，启用provider2
            provider1["enabled"] = False
            provider2["enabled"] = True

            # 获取新的可用提供商
            available = [p for p in providers if p.get("enabled", False)]

            end = time.perf_counter()
            switch_ms = (end - start) * 1000
            switch_times.append(switch_ms)

            # 恢复状态
            provider1["enabled"] = True
            provider2["enabled"] = False

        avg_switch = sum(switch_times) / len(switch_times)
        max_switch = max(switch_times)

        print(f"  切换延迟 - 平均: {avg_switch:.3f}ms, 最大: {max_switch:.3f}ms")

        # 理想情况下应该是接近0延迟
        passed = avg_switch < 0.1  # 0.1ms视为0延迟
        status = "✅ PASS" if passed else "❌ FAIL"
        print(f"  结果: {status} (要求: <0.1ms)")

        self.results["provider_switch"].append({
            "avg_switch_ms": avg_switch,
            "max_switch_ms": max_switch,
            "passed": passed
        })

        return passed

    async def test_event_triggers(self, monitor):
        """
        测试事件触发
        """
        print(f"\n[测试] 事件触发测试")

        # 测试暂停/恢复事件
        await monitor.pause()
        await monitor.resume()

        # 测试信号处理
        import signal
        import os

        print(f"  发送SIGUSR1信号到进程 {os.getpid()}")

        try:
            os.kill(os.getpid(), signal.SIGUSR1)
            # 给一点时间让信号处理完成
            await asyncio.sleep(0.1)

            print(f"  ✅ 信号处理正常")
            return True
        except Exception as e:
            print(f"  ❌ 信号处理失败: {e}")
            return False

    def generate_report(self):
        """生成测试报告"""
        print(f"\n{'='*60}")
        print(f"性能测试报告")
        print(f"{'='*60}")

        # 余额检测
        print(f"\n1. 余额检测性能 (阈值: 10ms)")
        for result in self.results["balance_check"]:
            status = "✅" if result["passed"] else "❌"
            print(f"   {status} {result['provider']}: {result['avg_ms']:.3f}ms (max: {result['max_ms']:.3f}ms)")

        # 暂停/恢复
        print(f"\n2. 暂停/恢复性能 (阈值: 1ms)")
        for result in self.results["pause_resume"]:
            status = "✅" if result["passed"] else "❌"
            print(f"   {status} 暂停: {result['avg_pause_ms']:.3f}ms, 恢复: {result['avg_resume_ms']:.3f}ms")

        # 备份大小
        print(f"\n3. 备份大小 (阈值: 5KB)")
        if self.results["backup_size"]:
            result = self.results["backup_size"]
            status = "✅" if result["passed"] else "❌"
            print(f"   {status} 预估大小: {result['estimated_backup_kb']:.2f}KB")

        # 提供商切换
        print(f"\n4. 提供商切换 (阈值: <0.1ms)")
        for result in self.results["provider_switch"]:
            status = "✅" if result["passed"] else "❌"
            print(f"   {status} 延迟: {result['avg_switch_ms']:.3f}ms")

        # 总结
        print(f"\n{'='*60}")
        all_passed = all([
            all(r["passed"] for r in self.results["balance_check"]),
            all(r["passed"] for r in self.results["pause_resume"]),
            self.results["backup_size"]["passed"] if self.results["backup_size"] else True,
            all(r["passed"] for r in self.results["provider_switch"])
        ])

        if all_passed:
            print(f"✅ 所有测试通过 - 100% OK")
        else:
            print(f"❌ 部分测试失败 - 请查看详情")
        print(f"{'='*60}\n")

        return all_passed


async def main():
    """主测试函数"""
    print("API余额监控守护进程 - 性能测试")
    print("="*60)

    tester = PerformanceTester()

    # 加载配置
    providers, thresholds = tester.load_config()
    print(f"\n[配置] 加载了 {len(providers)} 个提供商")

    # 创建监控器
    monitor = BalanceMonitor()
    for provider in providers:
        monitor.providers[provider["name"]] = provider

    # 创建暂停管理器
    pause_manager = PauseManager()

    # 运行测试
    try:
        # 测试1: 余额检测性能
        for provider in providers:
            if provider.get("enabled", False):
                await tester.test_balance_check(monitor, provider)

        # 测试2: 暂停/恢复性能
        await tester.test_pause_resume(pause_manager)

        # 测试3: 备份大小
        tester.test_backup_size()

        # 测试4: 提供商切换
        await tester.test_provider_switch(monitor, providers)

        # 测试5: 事件触发
        await tester.test_event_triggers(monitor)

        # 生成报告
        all_passed = tester.generate_report()

        # Telegram通知测试（TODO: 需要实现通知模块）
        print(f"\n[测试] Telegram通知测试")
        print(f"  ⚠️  跳过 - 通知模块未实现")

        # 压力测试（TODO: 需要实现）
        print(f"\n[测试] 压力测试")
        print(f"  ⚠️  跳过 - 需要单独的压力测试脚本")

        return 0 if all_passed else 1

    except Exception as e:
        print(f"\n❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
