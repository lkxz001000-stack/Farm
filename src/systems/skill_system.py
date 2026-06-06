"""技能系统 - 管理种植技能和作物精通"""

import logging
from typing import Dict, Any, Optional

from src.models.player import Player
from src.utils.config_loader import config_loader
from src.utils.logger import game_logger

logger = logging.getLogger(__name__)


class SkillSystem:
    """技能系统，管理种植技能等级和作物精通"""

    def __init__(self, player: Player):
        """初始化技能系统

        Args:
            player: 玩家实例
        """
        self.player = player
        self.game_config = config_loader.get_config("game")
        self.crops_config = config_loader.get_config("crops")

        # 精通配置
        mastery_config = self.game_config.get("mastery", {})
        self.max_mastery_level = mastery_config.get("max_level", 99)
        self.exp_per_level_base = mastery_config.get("exp_per_level_base", 100)
        self.exp_multiplier = mastery_config.get("exp_multiplier", 1.2)

        # 初始化时检查当前等级可解锁的作物（兼容旧存档）
        self._check_crop_unlocks(self.player.farming_level)

        logger.info("技能系统初始化完成")

    def add_farming_exp(self, amount: int) -> bool:
        """添加种植技能经验

        Args:
            amount: 经验数量

        Returns:
            是否升级
        """
        old_level = self.player.farming_level
        upgraded = self.player.add_farming_exp(amount)

        if upgraded:
            new_level = self.player.farming_level
            game_logger.add_game_log(
                f"种植技能升级至 {new_level} 级",
                "success"
            )
            self._check_crop_unlocks(new_level)

        return upgraded

    def _check_crop_unlocks(self, level: int) -> None:
        """检查并解锁新作物

        Args:
            level: 当前技能等级
        """
        # 根据等级解锁作物
        crop_unlock_levels = {
            "wheat": 1,
            "rice": 5,
            "corn": 10
        }

        for crop_id, unlock_level in crop_unlock_levels.items():
            if level >= unlock_level and not self.player.is_crop_unlocked(crop_id):
                self.player.unlock_crop(crop_id)
                crop_config = self.crops_config.get(crop_id)
                if crop_config:
                    game_logger.add_game_log(
                        f"解锁新作物: {crop_config['name']}",
                        "success"
                    )

    def get_mastery_info(self, crop_id: str) -> Dict[str, Any]:
        """获取作物精通信息

        Args:
            crop_id: 作物ID

        Returns:
            精通信息字典
        """
        # TODO: 从作物实例获取精通信息
        return {
            "crop_id": crop_id,
            "mastery_level": 0,
            "mastery_exp": 0,
            "mastery_bonus": 1.0
        }

    def get_farming_info(self) -> Dict[str, Any]:
        """获取种植技能信息

        Returns:
            技能信息字典
        """
        return {
            "level": self.player.farming_level,
            "exp": self.player.farming_exp,
            "exp_to_next": self.player.get_exp_for_next_level(),
            "progress": self.player.get_exp_progress()
        }

    def get_exp_for_level(self, level: int) -> int:
        """获取指定等级所需的经验

        Args:
            level: 目标等级

        Returns:
            所需经验
        """
        return level * self.exp_per_level_base

    def get_mastery_exp_for_level(self, level: int) -> int:
        """获取精通指定等级所需的经验

        Args:
            level: 目标等级

        Returns:
            所需经验
        """
        return int(self.exp_per_level_base * (self.exp_multiplier ** (level - 1)))
