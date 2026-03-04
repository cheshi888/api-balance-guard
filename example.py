#!/usr/bin/env python3
"""
API余额监控守护进程 - 使用示例
"""
import asyncio
import signal
import sys
from datetime import datetime

from core import APIGuardian


async def main():
    """主函数"""
    print("="*60)
    print("API余额监控守护进程 - 示例运行")
    print("="*60)
    print(f"启动时间: {datetime.now()}")
    print("按 Ctrl+C 停止，或发送 SIGUSR1 暂停/恢复")
    print("")

    # 创建守护进程实例
    guardian = APIGuardian(config_dir="config")

    # 加载配置
    guardian.load_config()

    # 打印状态
    print("当前状态:")
    status = guardian.get_status()
    print(f"  当前提供商: {status['current_provider']}")
    print(f"  运行状态: {'运行中' if status['running'] else '已停止'}")
    print(f"  已检测次数: {status['monitor']['total_checks']}")
    print("")

    print("="*60)
    print("开始监控...")
    print("="*60)

    try:
        # 启动守护进程
        await guardian.start()
    except KeyboardInterrupt:
        print("\n\n收到中断信号，正在关闭...")
    except Exception as e:
        print(f"\n\n错误: {e}")
        import traceback
        traceback.print_exc()
    finally:
        print("\n守护进程已停止")


if __name__ == "__main__":
    asyncio.run(main())
