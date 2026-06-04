"""种植系统 - 管理作物种植和收获"""

import logging
from typing import Dict, Any, Optional, List

from src.models.player import Player
from src.models.crop import Crop, CropStage
from src.models.plot import Plot
from src.utils.config_loader import config_loader
from src.utils.logger import game_logger

logger = logging.getLogger(__name__)


class FarmingSystem:
    """种植系统，管理作物的种植、生长和收获"""

    def __init__(self, player: Player):
        """初始化种植系统

        Args:
            player: 玩家实例
        """
        self.player = player
        self.crops_config = config_loader.get_config("crops")
        logger.info("种植系统初始化完成")

    def plant_crop(self, plot: Plot, crop_id: str) -> tuple[bool, str]:
        """在地块上种植作物

        Args:
            plot: 地块实例
            crop_id: 作物ID

        Returns:
            (是否成功, 消息)
        """
        # 检查作物是否解锁
        if not self.player.is_crop_unlocked(crop_id):
            return False, "作物未解锁"

        # 检查种子
        seed_id = f"seed_{crop_id}"
        if not self.player.inventory.has_item(seed_id, 1):
            return False, "种子不足"

        # 检查地块
        crop_config = self.crops_config.get(crop_id)
        if not crop_config:
            return False, "作物配置不存在"

        crop_level = crop_config["level"]
        if not plot.can_plant(crop_level):
            return False, "地块等级不足"

        # 创建作物并种植
        crop = Crop(crop_id, crop_config)
        if plot.plant(crop):
            # 消耗种子
            self.player.inventory.remove_item(seed_id, 1)
            game_logger.add_game_log(
                f"在地块 {plot.plot_id + 1} 种植了{crop_config['name']}",
                "info"
            )
            return True, "种植成功"

        return False, "种植失败"

    def harvest_plot(self, plot: Plot) -> Optional[Dict[str, int]]:
        """收获地块上的作物

        Args:
            plot: 地块实例

        Returns:
            收获的奖励，如果没有可收获的作物则返回None
        """
        if plot.crop is None:
            return None

        if plot.crop.current_stage != CropStage.HARVESTABLE:
            return None

        # 获取奖励
        rewards = plot.harvest()
        if rewards:
            # 应用精通加成
            mastery_bonus = plot.crop.get_mastery_bonus()
            rewards["gold"] = int(rewards["gold"] * mastery_bonus)
            rewards["exp"] = int(rewards["exp"] * mastery_bonus)

            # 添加奖励到玩家
            self.player.add_gold(rewards["gold"])
            self.player.add_farming_exp(rewards["exp"])

            # 添加精通经验
            crop_id = plot.crop.crop_id
            plot.crop.add_mastery_exp(rewards["mastery_exp"])

            # 添加作物果实到仓库
            crop_config = self.crops_config.get(crop_id)
            if crop_config:
                self.player.inventory.add_item(
                    crop_id,
                    crop_config["name"],
                    "crop",
                    1
                )

            game_logger.add_game_log(
                f"收获了{crop_config['name']}，"
                f"金币 +{rewards['gold']}，"
                f"经验 +{rewards['exp']}",
                "success"
            )

            return rewards

        return None

    def harvest_all(self) -> List[Dict[str, int]]:
        """收获所有可收获的作物

        Returns:
            所有收获的奖励列表
        """
        all_rewards = []
        for plot in self.player.plots:
            if plot.is_unlocked and plot.crop:
                rewards = self.harvest_plot(plot)
                if rewards:
                    all_rewards.append(rewards)
        return all_rewards

    def update(self, delta_time: float) -> None:
        """更新种植系统

        Args:
            delta_time: 帧间隔时间
        """
        # 更新所有地块
        for plot in self.player.plots:
            plot.update(delta_time)

    def get_crop_info(self, crop_id: str) -> Optional[Dict[str, Any]]:
        """获取作物信息

        Args:
            crop_id: 作物ID

        Returns:
            作物信息字典
        """
        crop_config = self.crops_config.get(crop_id)
        if not crop_config:
            return None

        return {
            "id": crop_id,
            "name": crop_config["name"],
            "display_name": crop_config["display_name"],
            "level": crop_config["level"],
            "growth_stages": crop_config["growth_stages"],
            "rewards": crop_config["rewards"],
            "seed_cost": crop_config["seed_cost"],
            "description": crop_config.get("description", "")
        }
