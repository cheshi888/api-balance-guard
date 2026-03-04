"""
提供商切换模块
智能切换备用提供商
"""
from typing import Dict, List, Optional
from datetime import datetime
from dataclasses import dataclass


@dataclass
class SwitchDecision:
    """切换决策"""
    should_switch: bool
    current_provider: str
    target_provider: Optional[str]
    reason: str
    priority: int


class ProviderSwitcher:
    """提供商切换器"""

    def __init__(self):
        self.providers: Dict[str, Dict] = {}
        self.current_provider: Optional[str] = None
        self.switch_history: List[Dict] = []
        self.auto_switch_enabled = True

    def load_providers(self, providers: List[Dict]):
        """加载提供商配置"""
        self.providers = {}
        for provider in providers:
            self.providers[provider["name"]] = provider

        # 设置当前提供商为优先级最高的启用提供商
        enabled_providers = [
            (p["name"], p["priority"])
            for p in providers
            if p.get("enabled", False)
        ]

        if enabled_providers:
            enabled_providers.sort(key=lambda x: x[1])
            self.current_provider = enabled_providers[0][0]
            print(f"[切换器] 当前提供商: {self.current_provider}")

    def make_switch_decision(
        self,
        provider: str,
        balance: float,
        warning_threshold: float = 10.0,
        critical_threshold: float = 5.0
    ) -> SwitchDecision:
        """
        做出切换决策
        """
        if not self.auto_switch_enabled:
            return SwitchDecision(
                should_switch=False,
                current_provider=provider,
                target_provider=None,
                reason="自动切换已禁用",
                priority=0
            )

        if provider not in self.providers:
            return SwitchDecision(
                should_switch=False,
                current_provider=provider,
                target_provider=None,
                reason="提供商不存在",
                priority=0
            )

        # 查找最佳备用提供商
        target = self._find_best_backup(provider)

        if not target:
            return SwitchDecision(
                should_switch=False,
                current_provider=provider,
                target_provider=None,
                reason="无可用备用提供商",
                priority=0
            )

        # 根据余额决定
        if balance < critical_threshold:
            return SwitchDecision(
                should_switch=True,
                current_provider=provider,
                target_provider=target,
                reason=f"余额严重不足 ({balance:.2f} < {critical_threshold})",
                priority=3
            )
        elif balance < warning_threshold:
            return SwitchDecision(
                should_switch=True,
                current_provider=provider,
                target_provider=target,
                reason=f"余额低于警告阈值 ({balance:.2f} < {warning_threshold})",
                priority=2
            )

        return SwitchDecision(
            should_switch=False,
            current_provider=provider,
            target_provider=None,
            reason="余额正常",
            priority=0
        )

    def _find_best_backup(self, current_provider: str) -> Optional[str]:
        """查找最佳备用提供商"""
        current_priority = self.providers[current_provider]["priority"]

        candidates = []
        for name, provider in self.providers.items():
            if name == current_provider:
                continue

            # 必须启用或可以启用
            if provider.get("enabled", False) or provider.get("api_key"):
                candidates.append((name, provider["priority"]))

        # 按优先级排序，选择优先级最接近的
        candidates.sort(key=lambda x: abs(x[1] - current_priority))

        return candidates[0][0] if candidates else None

    async def switch_to(self, target_provider: str) -> bool:
        """
        切换到指定提供商
        """
        if target_provider not in self.providers:
            print(f"[错误] 提供商不存在: {target_provider}")
            return False

        old_provider = self.current_provider

        # 更新提供商状态
        if old_provider:
            self.providers[old_provider]["enabled"] = False
        self.providers[target_provider]["enabled"] = True
        self.current_provider = target_provider

        # 记录切换历史
        record = {
            "from": old_provider,
            "to": target_provider,
            "timestamp": datetime.now().isoformat()
        }
        self.switch_history.append(record)

        print(f"[切换器] 已从 {old_provider} 切换到 {target_provider}")
        return True

    async def auto_switch(self, decision: SwitchDecision) -> bool:
        """
        自动切换
        """
        if not decision.should_switch:
            return False

        print(f"[切换器] {decision.reason}")
        print(f"[切换器] 切换到: {decision.target_provider}")

        return await self.switch_to(decision.target_provider)

    def get_current_provider(self) -> Optional[Dict]:
        """获取当前提供商信息"""
        if not self.current_provider:
            return None

        return self.providers.get(self.current_provider)

    def get_status(self) -> Dict:
        """获取状态"""
        return {
            "current_provider": self.current_provider,
            "auto_switch_enabled": self.auto_switch_enabled,
            "total_switches": len(self.switch_history),
            "last_switch": self.switch_history[-1] if self.switch_history else None,
            "providers": {
                name: {
                    "enabled": p.get("enabled", False),
                    "priority": p["priority"]
                }
                for name, p in self.providers.items()
            }
        }

    def enable_auto_switch(self):
        """启用自动切换"""
        self.auto_switch_enabled = True
        print("[切换器] 自动切换已启用")

    def disable_auto_switch(self):
        """禁用自动切换"""
        self.auto_switch_enabled = False
        print("[切换器] 自动切换已禁用")

    def clear_history(self):
        """清空切换历史"""
        self.switch_history = []
        print("[切换器] 切换历史已清空")
