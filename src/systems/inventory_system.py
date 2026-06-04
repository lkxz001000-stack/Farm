"""仓库系统 - 管理物品存储和使用"""

import logging
from typing import Dict, Any, Optional, List

from src.models.player import Player
from src.models.inventory import InventoryItem
from src.utils.config_loader import config_loader
from src.utils.logger import game_logger

logger = logging.getLogger(__name__)


class InventorySystem:
    """仓库系统，管理物品的存储和使用"""

    def __init__(self, player: Player):
        """初始化仓库系统

        Args:
            player: 玩家实例
        """
        self.player = player
        self.crops_config = config_loader.get_config("crops")
        logger.info("仓库系统初始化完成")

    def get_all_items(self) -> List[InventoryItem]:
        """获取所有物品

        Returns:
            物品列表
        """
        return self.player.inventory.get_all_items()

    def get_seeds(self) -> List[InventoryItem]:
        """获取所有种子

        Returns:
            种子列表
        """
        return self.player.inventory.get_items_by_type("seed")

    def get_crops(self) -> List[InventoryItem]:
        """获取所有作物果实

        Returns:
            作物果实列表
        """
        return self.player.inventory.get_items_by_type("crop")

    def plant_all_seeds(self, crop_id: str) -> tuple[int, str]:
        """一键播种

        Args:
            crop_id: 作物ID

        Returns:
            (种植数量, 消息)
        """
        crop_config = self.crops_config.get(crop_id)
        if not crop_config:
            return 0, "作物配置不存在"

        crop_level = crop_config["level"]
        seed_id = f"seed_{crop_id}"

        # 获取空闲地块
        empty_plots = [
            plot for plot in self.player.plots
            if plot.is_unlocked and plot.crop is None and plot.level >= crop_level
        ]

        if not empty_plots:
            return 0, "没有可播种的空闲地块"

        # 获取种子数量
        seed_count = self.player.inventory.get_item_quantity(seed_id)
        if seed_count <= 0:
            return 0, "种子不足"

        # 计算可种植数量
        plant_count = min(seed_count, len(empty_plots))

        # 种植作物
        from src.models.crop import Crop
        from src.systems.farming_system import FarmingSystem
        farming_system = FarmingSystem(self.player)

        planted = 0
        for i in range(plant_count):
            plot = empty_plots[i]
            success, _ = farming_system.plant_crop(plot, crop_id)
            if success:
                planted += 1

        if planted > 0:
            game_logger.add_game_log(
                f"一键播种了{crop_config['name']}，"
                f"{crop_config['name']}种子 -{planted}",
                "info"
            )
            return planted, f"成功种植 {planted} 个{crop_config['name']}"

        return 0, "播种失败"

    def get_item_info(self, item_id: str) -> Optional[Dict[str, Any]]:
        """获取物品信息

        Args:
            item_id: 物品ID

        Returns:
            物品信息字典
        """
        item = self.player.inventory.get_item(item_id)
        if not item:
            return None

        info = {
            "item_id": item.item_id,
            "name": item.name,
            "type": item.item_type,
            "quantity": item.quantity
        }

        # 如果是种子，添加作物信息
        if item.item_type == "seed":
            crop_id = item.item_id.replace("seed_", "")
            crop_config = self.crops_config.get(crop_id)
            if crop_config:
                info["crop_level"] = crop_config["level"]
                info["crop_name"] = crop_config["name"]
                info["description"] = crop_config.get("description", "")

        return info

    def get_inventory_status(self) -> Dict[str, Any]:
        """获取仓库状态

        Returns:
            仓库状态字典
        """
        return {
            "used_slots": self.player.inventory.used_slots,
            "max_slots": self.player.inventory.max_slots,
            "available_slots": self.player.inventory.available_slots
        }
