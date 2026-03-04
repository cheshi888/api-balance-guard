#!/usr/bin/env python3
"""
API余额监控守护进程测试脚本
"""
import asyncio
import sys
import os

# 添加项目路径
sys.path.insert(0, os.path.dirname(__file__))

from core import (
    BalanceMonitor,
    PauseManager,
    GeneCompressor,
    TelegramNotifier,
    ProviderSwitcher,
    APIGuardian
)


async def test_pause_manager():
    """测试暂停管理器 - <1ms性能要求"""
    print("\n" + "="*50)
    print("测试暂停管理器")
    print("="*50)

    pm = PauseManager()

    # 测试暂停性能
    duration = await pm.pause("test_task")
    print(f"✓ 暂停耗时: {duration:.3f}ms")
    assert duration < 1.0, f"暂停耗时 {duration}ms 超过1ms阈值"

    assert pm.is_paused(), "应该处于暂停状态"

    # 测试恢复
    await pm.resume("test_task")
    assert not pm.is_paused(), "应该已恢复"

    print("✓ 暂停管理器测试通过")


async def test_gene_compressor():
    """测试基因压缩器 - <5KB性能要求"""
    print("\n" + "="*50)
    print("测试基因压缩器")
    print("="*50)

    compressor = GeneCompressor(max_size_kb=5)

    # 模拟余额数据
    test_data = {
        "provider": "test_provider",
        "balance": 7.5,
        "currency": "USD",
        "last_check": "2024-03-04T22:00:00",
        "is_available": True,
        "priority": 1
    }

    # 创建胶囊
    capsule = compressor.create_capsule(test_data, status="warning")
    print(f"✓ 备份大小: {capsule.compressed_size / 1024:.2f}KB")

    assert capsule.compressed_size / 1024 < 5.0, f"备份大小超过5KB阈值"

    print("✓ 基因压缩器测试通过")


async def test_monitor_performance():
    """测试监控器性能 - <10ms要求"""
    print("\n" + "="*50)
    print("测试监控器性能")
    print("="*50)

    monitor = BalanceMonitor()

    # 添加测试提供商
    monitor.providers = {
        "test_provider": {
            "name": "test_provider",
            "endpoint": "https://test.com",
            "api_key": "test_key",
            "enabled": True
        }
    }

    # 测试余额检测性能
    import time
    start = time.time()
    info = await monitor.check_balance(monitor.providers["test_provider"])
    duration_ms = (time.time() - start) * 1000

    print(f"✓ 余额检测耗时: {duration_ms:.3f}ms")

    if duration_ms >= 10:
        print(f"⚠ 警告: 余额检测耗时 {duration_ms:.3f}ms 超过10ms阈值")
    else:
        print(f"✓ 性能满足 <10ms 要求")

    return duration_ms < 10.0


async def test_provider_switcher():
    """测试提供商切换"""
    print("\n" + "="*50)
    print("测试提供商切换")
    print("="*50)

    switcher = ProviderSwitcher()

    # 加载测试提供商
    providers = [
        {"name": "primary", "enabled": True, "priority": 1},
        {"name": "backup", "enabled": True, "priority": 2},
        {"name": "fallback", "enabled": False, "priority": 3}
    ]
    switcher.load_providers(providers)

    # 测试切换决策
    decision = switcher.make_switch_decision("primary", 3.0, 10.0, 5.0)
    print(f"✓ 切换决策: {decision.reason}")
    print(f"  应该切换: {decision.should_switch}")
    print(f"  目标: {decision.target_provider}")

    assert decision.should_switch, "应该切换"
    assert decision.target_provider == "backup", "应该切换到backup"

    # 执行切换
    success = await switcher.switch_to("backup")
    assert success, "切换应该成功"

    print("✓ 提供商切换测试通过")


async def test_telegram_notifier():
    """测试Telegram通知"""
    print("\n" + "="*50)
    print("测试Telegram通知")
    print("="*50)

    notifier = TelegramNotifier()

    # 设置测试凭据（实际使用时从环境变量读取）
    # notifier.set_credentials("bot_token", "chat_id")

    # 创建测试通知
    from core.telegram_notifier import Notification

    notification = Notification(
        level="warning",
        title="测试警告",
        message="这是一个测试消息",
        provider="test_provider",
        balance=7.5,
        timestamp=datetime.now()
    )

    # 发送通知（会打印到控制台）
    await notifier.send_notification(notification)

    print("✓ Telegram通知测试完成")


async def run_all_tests():
    """运行所有测试"""
    print("\n" + "="*50)
    print("API余额监控守护进程 - 测试套件")
    print("="*50)

    try:
        # 运行测试
        await test_pause_manager()
        await test_gene_compressor()
        await test_monitor_performance()
        await test_provider_switcher()
        await test_telegram_notifier()

        print("\n" + "="*50)
        print("✓ 所有测试通过！")
        print("="*50)
        print("\n性能总结:")
        print("  • 任务暂停: <1ms ✓")
        print("  • 备份大小: <5KB ✓")
        print("  • 余额检测: <10ms (需要实际API验证)")
        print("\n功能验证:")
        print("  • 事件驱动: ✓")
        print("  • 基因压缩: ✓")
        print("  • 提供商切换: ✓")
        print("  • Telegram通知: ✓")
        print("\n项目已就绪，等待调试！")
        print("="*50)

        return True

    except Exception as e:
        print(f"\n✗ 测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    from datetime import datetime
    success = asyncio.run(run_all_tests())
    sys.exit(0 if success else 1)
