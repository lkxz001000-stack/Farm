"""商店系统 - 管理商品购买"""

import logging
from typing import Dict, Any, Optional, List

from src.models.player import Player
from src.utils.config_loader import config_loader
from src.utils.logger import game_logger

logger = logging.getLogger(__name__)


class ShopItem:
    """商店物品"""

    def __init__(self, item_id: str, name: str, item_type: str,
                 price: int, description: str = "",
                 level_req: int = 1, **kwargs):
        """初始化商店物品

        Args:
            item_id: 物品ID
            name: 物品名称
            item_type: 物品类型
            price: 价格
            description: 描述
            level_req: 等级要求
        """
        self.item_id = item_id
        self.name = name
        self.item_type = item_type
        self.price = price
        self.description = description
        self.level_req = level_req
        self.extra = kwargs


class ShopSystem:
    """商店系统，管理商品购买"""

    def __init__(self, player: Player):
        """初始化商店系统

        Args:
            player: 玩家实例
        """
        self.player = player
        self.crops_config = config_loader.get_config("crops")
        self.game_config = config_loader.get_config("game")

        # 商店物品列表
        self.items: List[ShopItem] = []
        self._init_shop_items()

        logger.info("商店系统初始化完成")

    def _init_shop_items(self) -> None:
        """初始化商店物品"""
        # 种子商品
        for crop_id, crop_config in self.crops_config.items():
            self.items.append(ShopItem(
                item_id=f"seed_{crop_id}",
                name=f"{crop_config['name']}种子",
                item_type="seed",
                price=crop_config["seed_cost"],
                description=crop_config.get("description", ""),
                level_req=crop_config["level"],
                crop_id=crop_id
            ))

        # 仓库扩容
        inventory_config = self.game_config.get("inventory", {})
        self.items.append(ShopItem(
            item_id="expand_inventory",
            name="仓库扩容",
            item_type="expand",
            price=inventory_config.get("slot_cost_base", 100),
            description="增加5个仓库栏位"
        ))

    def get_available_items(self) -> List[ShopItem]:
        """获取可购买的物品

        Returns:
            可购买的物品列表
        """
        available = []
        for item in self.items:
            if self._is_item_available(item):
                available.append(item)
        return available

    def _is_item_available(self, item: ShopItem) -> bool:
        """检查物品是否可购买

        Args:
            item: 商店物品

        Returns:
            是否可购买
        """
        # 检查等级要求
        if self.player.farming_level < item.level_req:
            return False

        # 如果是种子，检查是否解锁
        if item.item_type == "seed":
            crop_id = item.extra.get("crop_id")
            if crop_id and not self.player.is_crop_unlocked(crop_id):
                return False

        return True

    def buy_item(self, item_id: str) -> tuple[bool, str]:
        """购买物品

        Args:
            item_id: 物品ID

        Returns:
            (是否成功, 消息)
        """
        # 查找商品
        item = next((i for i in self.items if i.item_id == item_id), None)
        if not item:
            return False, "商品不存在"

        # 检查是否可购买
        if not self._is_item_available(item):
            return False, "不满足购买条件"

        # 检查金币
        if self.player.gold < item.price:
            return False, "金币不足"

        # 购买物品
        if item.item_type == "seed":
            crop_id = item.extra.get("crop_id")
            crop_config = self.crops_config.get(crop_id)
            if not crop_config:
                return False, "作物配置不存在"

            success, message = self.player.inventory.add_item(
                f"seed_{crop_id}",
                f"{crop_config['name']}种子",
                "seed",
                1
            )
            if success:
                self.player.spend_gold(item.price)
                game_logger.add_game_log(
                    f"购买了{crop_config['name']}种子，花费 {item.price} 金币",
                    "info"
                )
                return True, "购买成功"
            return False, message

        elif item.item_type == "expand":
            inventory_config = self.game_config.get("inventory", {})
            max_slots = inventory_config.get("max_slots", 50)
            if self.player.inventory.max_slots >= max_slots:
                return False, "仓库已达最大容量"

            self.player.spend_gold(item.price)
            self.player.inventory.expand_slots(5)
            game_logger.add_game_log(
                f"仓库扩容5个栏位，花费 {item.price} 金币",
                "info"
            )
            return True, "扩容成功"

        return False, "未知物品类型"

    def get_item_price(self, item_id: str) -> int:
        """获取物品价格

        Args:
            item_id: 物品ID

        Returns:
            物品价格，不存在返回-1
        """
        item = next((i for i in self.items if i.item_id == item_id), None)
        return item.price if item else -1
