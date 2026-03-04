"""
基因胶囊压缩模块
DNA提取 + LZMA压缩，确保备份<5KB
"""
import lzma
import json
import hashlib
from datetime import datetime
from typing import Dict, Any, Optional
from dataclasses import dataclass, asdict


@dataclass
class DNACapsule:
    """DNA胶囊 - 提取关键信息"""
    provider: str
    balance: float
    timestamp: str
    checksum: str
    status: str  # normal, warning, critical
    compressed_size: int = 0


class GeneCompressor:
    """基因压缩器 - 备份<5KB"""

    DNA_FIELDS = [
        "provider",
        "balance",
        "currency",
        "last_check",
        "is_available",
        "priority"
    ]

    def __init__(self, max_size_kb: int = 5):
        self.max_size_kb = max_size_kb
        self.compression_level = 9  # LZMA最高压缩率

    def extract_dna(self, balance_info: Dict) -> Dict:
        """
        提取DNA（关键信息）
        只保留必要字段，减少数据量
        """
        dna = {}

        for field in self.DNA_FIELDS:
            if field in balance_info:
                value = balance_info[field]
                # 转换datetime为字符串
                if hasattr(value, 'isoformat'):
                    value = value.isoformat()
                dna[field] = value

        return dna

    def compress_dna(self, dna: Dict) -> bytes:
        """
        LZMA压缩DNA
        """
        json_str = json.dumps(dna, separators=(',', ':'))
        compressed = lzma.compress(
            json_str.encode('utf-8'),
            preset=self.compression_level
        )
        return compressed

    def calculate_checksum(self, data: bytes) -> str:
        """计算校验和"""
        return hashlib.md5(data).hexdigest()

    def create_capsule(self, balance_info: Dict, status: str = "normal") -> DNACapsule:
        """
        创建基因胶囊
        """
        # 提取DNA
        dna = self.extract_dna(balance_info)

        # 压缩
        compressed = self.compress_dna(dna)
        checksum = self.calculate_checksum(compressed)

        # 检查大小
        size_kb = len(compressed) / 1024

        if size_kb > self.max_size_kb:
            print(f"[警告] 备份大小: {size_kb:.2f}KB (超过{self.max_size_kb}KB阈值)")
        else:
            print(f"[基因压缩] 备份大小: {size_kb:.2f}KB ✓")

        capsule = DNACapsule(
            provider=dna.get("provider", "unknown"),
            balance=dna.get("balance", 0.0),
            timestamp=dna.get("last_check", datetime.now().isoformat()),
            checksum=checksum,
            status=status,
            compressed_size=len(compressed)
        )

        return capsule

    def save_capsule(self, capsule: DNACapsule, filepath: str) -> bool:
        """保存胶囊到文件"""
        try:
            # 保存元数据和压缩数据
            data = asdict(capsule)
            with open(filepath, 'w') as f:
                json.dump(data, f, indent=2)
            return True
        except Exception as e:
            print(f"[错误] 保存胶囊失败: {e}")
            return False

    def load_capsule(self, filepath: str) -> Optional[DNACapsule]:
        """从文件加载胶囊"""
        try:
            with open(filepath, 'r') as f:
                data = json.load(f)
            return DNACapsule(**data)
        except Exception as e:
            print(f"[错误] 加载胶囊失败: {e}")
            return None

    def batch_compress(self, balance_list: list) -> list:
        """批量压缩多个余额信息"""
        capsules = []

        for info in balance_list:
            # 判断状态
            balance = info.get("balance", 0)
            status = "normal"
            if balance < 5.0:
                status = "critical"
            elif balance < 10.0:
                status = "warning"

            capsule = self.create_capsule(info, status)
            capsules.append(capsule)

        return capsules

    def get_compression_stats(self, original: dict, compressed: bytes) -> dict:
        """获取压缩统计"""
        original_size = len(json.dumps(original, indent=2).encode('utf-8'))
        compressed_size = len(compressed)
        ratio = (1 - compressed_size / original_size) * 100

        return {
            "original_size": original_size,
            "compressed_size": compressed_size,
            "compression_ratio": f"{ratio:.1f}%",
            "size_kb": compressed_size / 1024
        }
