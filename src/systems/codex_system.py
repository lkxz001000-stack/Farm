"""图鉴系统 - 管理作物图鉴"""

import logging
from typing import Dict, Any, Optional, List

from src.models.player import Player
from src.utils.config_loader import config_loader

logger = logging.getLogger(__name__)


class CodexEntry:
    """图鉴条目"""

    def __init__(self, crop_id: str, config: Dict[str, Any]):
        """初始化图鉴条目

        Args:
            crop_id: 作物ID
            config: 作物配置
        """
        self.crop_id = crop_id
        self.name = config["name"]
        self.display_name = config["display_name"]
        self.level = config["level"]
        self.growth_stages = config["growth_stages"]
        self.rewards = config["rewards"]
        self.description = config.get("description", "")

        # 精通信息
        self.mastery_level = 0
        self.mastery_exp = 0


class CodexSystem:
    """图鉴系统，管理作物图鉴"""

    def __init__(self, player: Player):
        """初始化图鉴系统

        Args:
            player: 玩家实例
        """
        self.player = player
        self.crops_config = config_loader.get_config("crops")

        # 图鉴条目
        self.entries: Dict[str, CodexEntry] = {}
        self._init_entries()

        logger.info("图鉴系统初始化完成")

    def _init_entries(self) -> None:
        """初始化图鉴条目"""
        for crop_id, crop_config in self.crops_config.items():
            self.entries[crop_id] = CodexEntry(crop_id, crop_config)

    def is_crop_unlocked(self, crop_id: str) -> bool:
        """检查作物是否已解锁

        Args:
            crop_id: 作物ID

        Returns:
            是否已解锁
        """
        return self.player.is_crop_unlocked(crop_id)

    def get_entry(self, crop_id: str) -> Optional[CodexEntry]:
        """获取图鉴条目

        Args:
            crop_id: 作物ID

        Returns:
            图鉴条目，未解锁返回None
        """
        if not self.is_crop_unlocked(crop_id):
            return None
        return self.entries.get(crop_id)

    def get_all_entries(self) -> List[CodexEntry]:
        """获取所有图鉴条目

        Returns:
            图鉴条目列表
        """
        return list(self.entries.values())

    def get_unlocked_entries(self) -> List[CodexEntry]:
        """获取已解锁的图鉴条目

        Returns:
            已解锁的图鉴条目列表
        """
        return [
            entry for entry in self.entries.values()
            if self.is_crop_unlocked(entry.crop_id)
        ]

    def get_locked_entries(self) -> List[CodexEntry]:
        """获取未解锁的图鉴条目

        Returns:
            未解锁的图鉴条目列表
        """
        return [
            entry for entry in self.entries.values()
            if not self.is_crop_unlocked(entry.crop_id)
        ]

    def get_crop_info(self, crop_id: str) -> Optional[Dict[str, Any]]:
        """获取作物详细信息

        Args:
            crop_id: 作物ID

        Returns:
            作物信息字典
        """
        entry = self.entries.get(crop_id)
        if not entry:
            return None

        is_unlocked = self.is_crop_unlocked(crop_id)

        info = {
            "crop_id": crop_id,
            "name": entry.name,
            "display_name": entry.display_name,
            "level": entry.level,
            "is_unlocked": is_unlocked,
            "description": entry.description
        }

        if is_unlocked:
            # 计算总生长时间
            total_time = sum(
                stage["duration"]
                for stage in entry.growth_stages.values()
            )
            info["total_growth_time"] = total_time
            info["growth_stages"] = entry.growth_stages
            info["rewards"] = entry.rewards
            info["mastery_level"] = entry.mastery_level
            info["mastery_exp"] = entry.mastery_exp

        return info

    def update_mastery(self, crop_id: str, mastery_level: int,
                       mastery_exp: int) -> None:
        """更新作物精通信息

        Args:
            crop_id: 作物ID
            mastery_level: 精通等级
            mastery_exp: 精通经验
        """
        entry = self.entries.get(crop_id)
        if entry:
            entry.mastery_level = mastery_level
            entry.mastery_exp = mastery_exp
