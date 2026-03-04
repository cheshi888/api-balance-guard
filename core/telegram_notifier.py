"""
Telegram通知模块
支持inline buttons交互
"""
import asyncio
from datetime import datetime
from typing import Dict, List, Optional
from dataclasses import dataclass


@dataclass
class Notification:
    """通知数据"""
    level: str  # info, warning, critical
    title: str
    message: str
    provider: str
    balance: float
    timestamp: datetime
    action_url: Optional[str] = None


class TelegramNotifier:
    """Telegram通知器 - 支持inline buttons"""

    def __init__(self, bot_token: str = None, chat_id: str = None):
        self.bot_token = bot_token
        self.chat_id = chat_id
        self.last_notification_time: Dict[str, datetime] = {}
        self.cooldown = 300  # 5分钟冷却
        self.critical_cooldown = 60  # 1分钟严重级冷却

    def set_credentials(self, bot_token: str, chat_id: str):
        """设置Telegram凭据"""
        self.bot_token = bot_token
        self.chat_id = chat_id

    def _check_cooldown(self, level: str) -> bool:
        """检查冷却时间"""
        now = datetime.now()
        last_time = self.last_notification_time.get(level)

        if not last_time:
            return True

        cooldown = self.critical_cooldown if level == "critical" else self.cooldown
        elapsed = (now - last_time).total_seconds()

        return elapsed >= cooldown

    def _create_inline_buttons(self, action_type: str, provider: str) -> List[Dict]:
        """
        创建inline buttons
        """
        buttons = []

        if action_type == "low_balance":
            buttons = [
                [
                    {"text": f"🔁 切换备用", "callback_data": f"switch_{provider}"},
                    {"text": f"⏸ 暂停监控", "callback_data": f"pause_{provider}"}
                ],
                [
                    {"text": f"📊 查看详情", "callback_data": f"detail_{provider}"},
                    {"text": f"✅ 忽略", "callback_data": f"ignore_{provider}"}
                ]
            ]
        elif action_type == "critical":
            buttons = [
                [
                    {"text": f"🚨 立即切换", "callback_data": f"emergency_{provider}"},
                    {"text": f"⏸ 暂停所有", "callback_data": "pause_all"}
                ]
            ]
        elif action_type == "recovered":
            buttons = [
                [
                    {"text": f"📊 查看状态", "callback_data": f"status_{provider}"},
                    {"text": f"▶ 恢复监控", "callback_data": "resume_all"}
                ]
            ]

        return buttons

    def _format_message(self, notification: Notification) -> str:
        """格式化消息"""
        emoji = {
            "info": "ℹ️",
            "warning": "⚠️",
            "critical": "🚨"
        }.get(notification.level, "📢")

        message = f"""{emoji} *{notification.title}*

{notification.message}

• 提供商: `{notification.provider}`
• 余额: *{notification.balance:.2f} USD*
• 时间: {notification.timestamp.strftime('%Y-%m-%d %H:%M:%S')}
"""
        return message

    async def send_notification(self, notification: Notification) -> bool:
        """
        发送通知
        """
        if not self.bot_token or not self.chat_id:
            print("[通知] 未配置Telegram凭据，跳过发送")
            return False

        # 检查冷却
        if not self._check_cooldown(notification.level):
            print(f"[通知] 冷却中，跳过 {notification.level} 级通知")
            return False

        # 格式化消息
        message = self._format_message(notification)

        # 创建inline keyboard
        buttons = self._create_inline_buttons(
            notification.level,
            notification.provider
        )

        # 实际项目中应该调用Telegram API
        # 这里模拟发送
        print(f"[通知] 发送 {notification.level} 级通知:")
        print(f"  {message}")
        print(f"  Buttons: {len(buttons)} 组")

        # 更新最后通知时间
        self.last_notification_time[notification.level] = datetime.now()

        return True

    async def send_low_balance_alert(self, provider: str, balance: float):
        """发送低余额警告"""
        notification = Notification(
            level="warning" if balance >= 5.0 else "critical",
            title="API余额警告" if balance >= 5.0 else "API余额严重",
            message=f"余额低于阈值，请及时充值或切换备用提供商" if balance >= 5.0 else "余额严重不足！请立即切换或充值！",
            provider=provider,
            balance=balance,
            timestamp=datetime.now()
        )

        await self.send_notification(notification)

    async def send_recovered_alert(self, provider: str, balance: float):
        """发送恢复通知"""
        notification = Notification(
            level="info",
            title="余额已恢复",
            message="余额已恢复正常，可以继续使用",
            provider=provider,
            balance=balance,
            timestamp=datetime.now()
        )

        await self.send_notification(notification)

    async def send_switch_alert(self, from_provider: str, to_provider: str):
        """发送切换通知"""
        notification = Notification(
            level="warning",
            title="提供商已切换",
            message=f"已从 {from_provider} 切换到 {to_provider}",
            provider=to_provider,
            balance=0.0,
            timestamp=datetime.now()
        )

        await self.send_notification(notification)

    async def handle_callback(self, callback_data: str) -> str:
        """
        处理inline button回调
        返回响应消息
        """
        parts = callback_data.split('_')
        action = parts[0]
        provider = '_'.join(parts[1:]) if len(parts) > 1 else None

        responses = {
            "switch": f"已切换到备用提供商: {provider}",
            "pause": f"已暂停 {provider} 监控",
            "resume": f"已恢复 {provider} 监控",
            "detail": f"查看 {provider} 详情",
            "ignore": f"已忽略 {provider} 警告",
            "emergency": f"已紧急切换到: {provider}",
            "pause_all": "已暂停所有监控",
            "resume_all": "已恢复所有监控"
        }

        return responses.get(action, "未知操作")

    def get_notification_stats(self) -> Dict:
        """获取通知统计"""
        return {
            "last_notifications": {
                level: time.isoformat()
                for level, time in self.last_notification_time.items()
            },
            "cooldown": self.cooldown,
            "critical_cooldown": self.critical_cooldown
        }
