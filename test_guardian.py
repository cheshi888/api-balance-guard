#!/usr/bin/env python3
"""
Guardian完整功能测试
"""
import asyncio
import sys
import os
from datetime import datetime

# 添加项目路径
sys.path.insert(0, os.path.dirname(__file__))

from core import APIGuardian


async def test_guardian_initialization():
    """测试Guardian初始化"""
    print("\n" + "="*50)
    print("测试Guardian初始化")
    print("="*50)

    guardian = APIGuardian(config_dir="config")

    # 加载配置
    guardian.load_config()

    print(f"✓ 加载了 {len(guardian.monitor.providers)} 个提供商")
    print(f"✓ 当前提供商: {guardian.switcher.current_provider}")
    print(f"✓ 警告阈值: {guardian.thresholds['balance']['warning']}")
    print(f"✓ 严重阈值: {guardian.thresholds['balance']['critical']}")

    return True


async def test_balance_check_and_alert():
    """测试余额检查和警报"""
    print("\n" + "="*50)
    print("测试余额检查和警报")
    print("="*50)

    guardian = APIGuardian(config_dir="config")
    guardian.load_config()

    # 测试正常余额
    print("\n[测试] 正常余额 (15.00 USD)")
    balance_info = {
        "provider": "claude_primary",
        "balance": 15.00,
        "currency": "USD",
        "last_check": datetime.now(),
        "is_available": True
    }

    alerted = await guardian.check_and_alert(balance_info)
    print(f"  需要警报: {alerted}")
    assert not alerted, "正常余额不应触发警报"

    # 测试警告余额
    print("\n[测试] 警告余额 (7.00 USD)")
    balance_info["balance"] = 7.00
    alerted = await guardian.check_and_alert(balance_info)
    print(f"  需要警报: {alerted}")
    assert alerted, "警告余额应该触发警报"

    # 测试严重余额
    print("\n[测试] 严重余额 (3.00 USD)")
    balance_info["balance"] = 3.00
    alerted = await guardian.check_and_alert(balance_info)
    print(f"  需要警报: {alerted}")
    assert alerted, "严重余额应该触发警报"

    print("\n✓ 余额检查和警报测试通过")
    return True


async def test_backup():
    """测试备份功能"""
    print("\n" + "="*50)
    print("测试备份功能")
    print("="*50)

    guardian = APIGuardian(config_dir="config")
    guardian.load_config()

    # 创建测试数据
    balance_list = [
        {
            "provider": "claude_primary",
            "balance": 10.50,
            "currency": "USD",
            "last_check": datetime.now(),
            "is_available": True,
            "priority": 1
        },
        {
            "provider": "claude_backup",
            "balance": 5.25,
            "currency": "USD",
            "last_check": datetime.now(),
            "is_available": True,
            "priority": 2
        }
    ]

    # 执行备份
    await guardian.backup_balance_state(balance_list)

    # 检查备份文件
    import glob
    backup_files = glob.glob("backup/*.json")

    print(f"  创建了 {len(backup_files)} 个备份文件")

    if backup_files:
        # 读取一个备份文件验证
        with open(backup_files[0], 'r') as f:
            import json
            backup_data = json.load(f)

        size_kb = os.path.getsize(backup_files[0]) / 1024
        print(f"  备份大小: {size_kb:.2f} KB")

        # 验证大小<5KB
        assert size_kb < 5.0, f"备份大小 {size_kb}KB 超过5KB阈值"

    print("✓ 备份功能测试通过")
    return True


async def test_pause_resume_integration():
    """测试暂停/恢复集成"""
    print("\n" + "="*50)
    print("测试暂停/恢复集成")
    print("="*50)

    guardian = APIGuardian(config_dir="config")
    guardian.load_config()

    # 测试暂停
    duration = await guardian.pause_manager.pause("test")
    print(f"  暂停耗时: {duration:.3f}ms")
    assert duration < 1.0, "暂停应该<1ms"

    # 测试恢复
    duration = await guardian.pause_manager.resume("test")
    print(f"  恢复耗时: {duration:.3f}ms")
    assert duration < 1.0, "恢复应该<1ms"

    print("✓ 暂停/恢复集成测试通过")
    return True


async def test_status_report():
    """测试状态报告"""
    print("\n" + "="*50)
    print("测试状态报告")
    print("="*50)

    guardian = APIGuardian(config_dir="config")
    guardian.load_config()

    status = guardian.get_status()

    print("\n状态报告:")
    print(f"  运行中: {status['running']}")
    print(f"  监控统计: {status['monitor']}")
    print(f"  暂停管理器: {status['pause_manager']}")
    print(f"  当前提供商: {status['current_provider']}")
    print(f"  切换器状态: {status['switcher']}")
    print(f"  通知器统计: {status['notifier']}")

    print("✓ 状态报告测试通过")
    return True


async def main():
    """主测试函数"""
    print("\n" + "="*50)
    print("Guardian完整功能测试")
    print("="*50)

    try:
        # 运行测试
        results = []

        results.append(("Guardian初始化", await test_guardian_initialization()))
        results.append(("余额检查和警报", await test_balance_check_and_alert()))
        results.append(("备份功能", await test_backup()))
        results.append(("暂停/恢复集成", await test_pause_resume_integration()))
        results.append(("状态报告", await test_status_report()))

        # 生成报告
        print("\n" + "="*50)
        print("Guardian功能测试报告")
        print("="*50)

        for name, passed in results:
            status = "✅ PASS" if passed else "❌ FAIL"
            print(f"{status} {name}")

        all_passed = all(r[1] for r in results)

        print("\n" + "="*50)
        if all_passed:
            print("✅ 所有Guardian测试通过")
        else:
            print("❌ 部分测试失败")
        print("="*50 + "\n")

        return 0 if all_passed else 1

    except Exception as e:
        print(f"\n❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
