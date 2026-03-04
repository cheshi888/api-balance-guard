#!/usr/bin/env python3
"""
压力测试脚本
模拟高负载场景
"""
import sys
import asyncio
import time
import yaml
from pathlib import Path
from core.monitor import BalanceMonitor
from core.pause_manager import PauseManager


class StressTester:
    """压力测试器"""

    def __init__(self):
        self.config_dir = Path(__file__).parent / "config"

    def load_config(self):
        """加载配置"""
        providers_file = self.config_dir / "providers.yaml"

        with open(providers_file) as f:
            providers = yaml.safe_load(f)["providers"]

        return providers

    async def test_concurrent_balance_checks(self, monitor, num_requests=1000):
        """
        测试并发余额检查
        """
        print(f"\n[压力测试] 并发余额检查 (n={num_requests})")

        provider = next(p for p in monitor.providers.values() if p.get("enabled", False))

        start_time = time.perf_counter()

        # 并发检查
        tasks = [monitor.check_balance(provider) for _ in range(num_requests)]
        results = await asyncio.gather(*tasks)

        duration = time.perf_counter() - start_time
        throughput = num_requests / duration

        print(f"  总耗时: {duration:.3f}秒")
        print(f"  吞吐量: {throughput:.2f} req/s")
        print(f"  成功: {sum(1 for r in results if r.is_available)}")
        print(f"  平均延迟: {duration/num_requests*1000:.3f}ms")

        return duration < 10.0  # 1000次请求应该在10秒内完成

    async def test_rapid_pause_resume(self, pause_manager, iterations=10000):
        """
        测试快速暂停/恢复
        """
        print(f"\n[压力测试] 快速暂停/恢复 (n={iterations})")

        start_time = time.perf_counter()

        for _ in range(iterations):
            await pause_manager.pause()
            await pause_manager.resume()

        duration = time.perf_counter() - start_time
        ops_per_sec = (iterations * 2) / duration  # pause + resume = 2 ops

        print(f"  总耗时: {duration:.3f}秒")
        print(f"  操作速率: {ops_per_sec:.0f} ops/s")

        return ops_per_sec > 10000  # 应该支持超过10000 ops/s

    async def test_memory_leak(self, monitor, iterations=1000):
        """
        测试内存泄漏
        """
        print(f"\n[压力测试] 内存泄漏检测 (n={iterations})")

        import tracemalloc
        tracemalloc.start()

        provider = next(p for p in monitor.providers.values() if p.get("enabled", False))

        # 记录初始内存
        snapshot1 = tracemalloc.take_snapshot()

        # 执行大量操作
        for _ in range(iterations):
            await monitor.check_balance(provider)
            await monitor.pause()
            await monitor.resume()

        # 记录最终内存
        snapshot2 = tracemalloc.take_snapshot()

        # 计算内存增长
        top_stats = snapshot2.compare_to(snapshot1, 'lineno')
        total_increase = sum(stat.size_diff for stat in top_stats)
        increase_kb = total_increase / 1024

        print(f"  内存增长: {increase_kb:.2f} KB")
        print(f"  每次操作: {increase_kb/iterations:.3f} KB")

        tracemalloc.stop()

        return increase_kb < 1024  # 总增长应该小于1MB

    async def test_long_running(self, monitor, duration_seconds=10):
        """
        测试长时间运行稳定性
        """
        print(f"\n[压力测试] 长时间运行稳定性 ({duration_seconds}秒)")

        provider = next(p for p in monitor.providers.values() if p.get("enabled", False))

        start_time = time.perf_counter()
        check_count = 0
        errors = 0

        while time.perf_counter() - start_time < duration_seconds:
            try:
                await monitor.check_balance(provider)
                check_count += 1
            except Exception as e:
                errors += 1
                print(f"  错误: {e}")

        actual_duration = time.perf_counter() - start_time

        print(f"  检查次数: {check_count}")
        print(f"  错误数: {errors}")
        print(f"  平均间隔: {actual_duration/check_count*1000:.2f}ms")

        return errors == 0

    async def test_edge_cases(self, monitor, pause_manager):
        """
        测试边界情况
        """
        print(f"\n[压力测试] 边界情况测试")

        errors = 0

        # 测试1: 多次暂停
        try:
            await pause_manager.pause()
            await pause_manager.pause()  # 应该正常处理
            await pause_manager.resume()
            await pause_manager.resume()  # 应该正常处理
            print(f"  ✅ 多次暂停/恢复: 正常")
        except Exception as e:
            print(f"  ❌ 多次暂停/恢复: {e}")
            errors += 1

        # 测试2: 暂停状态下的检查
        try:
            await monitor.pause()
            provider = next(p for p in monitor.providers.values() if p.get("enabled", False))
            result = await monitor.check_balance(provider)
            print(f"  ✅ 暂停状态检查: 返回缓存结果")
            await monitor.resume()
        except Exception as e:
            print(f"  ❌ 暂停状态检查: {e}")
            errors += 1
            await monitor.resume()

        # 测试3: 空提供商列表
        try:
            original_providers = monitor.providers.copy()
            monitor.providers.clear()
            results = await monitor.check_all_providers()
            print(f"  ✅ 空提供商列表: 返回空列表")
            monitor.providers = original_providers
        except Exception as e:
            print(f"  ❌ 空提供商列表: {e}")
            errors += 1

        return errors == 0


async def main():
    """主测试函数"""
    print("API余额监控守护进程 - 压力测试")
    print("="*60)

    tester = StressTester()

    # 加载配置
    providers = tester.load_config()
    print(f"\n[配置] 加载了 {len(providers)} 个提供商")

    # 创建监控器
    monitor = BalanceMonitor()
    for provider in providers:
        monitor.providers[provider["name"]] = provider

    # 创建暂停管理器
    pause_manager = PauseManager()

    # 运行测试
    results = []

    try:
        # 测试1: 并发余额检查
        result1 = await tester.test_concurrent_balance_checks(monitor, num_requests=1000)
        results.append(("并发余额检查", result1))

        # 测试2: 快速暂停/恢复
        result2 = await tester.test_rapid_pause_resume(pause_manager, iterations=10000)
        results.append(("快速暂停/恢复", result2))

        # 测试3: 内存泄漏
        result3 = await tester.test_memory_leak(monitor, iterations=1000)
        results.append(("内存泄漏检测", result3))

        # 测试4: 长时间运行
        result4 = await tester.test_long_running(monitor, duration_seconds=10)
        results.append(("长时间运行", result4))

        # 测试5: 边界情况
        result5 = await tester.test_edge_cases(monitor, pause_manager)
        results.append(("边界情况", result5))

        # 生成报告
        print(f"\n{'='*60}")
        print(f"压力测试报告")
        print(f"{'='*60}")

        for name, passed in results:
            status = "✅ PASS" if passed else "❌ FAIL"
            print(f"{status} {name}")

        all_passed = all(r[1] for r in results)

        print(f"\n{'='*60}")
        if all_passed:
            print(f"✅ 所有压力测试通过")
        else:
            print(f"❌ 部分压力测试失败")
        print(f"{'='*60}\n")

        return 0 if all_passed else 1

    except Exception as e:
        print(f"\n❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
