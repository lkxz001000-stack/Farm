"""仓库类 - 管理玩家的物品存储"""

import logging
from typing import Dict, Any, Optional, List

logger = logging.getLogger(__name__)


class InventoryItem:
    """仓库物品"""

    def __init__(self, item_id: str, name: str, item_type: str, quantity: int = 1):
        """初始化物品

        Args:
            item_id: 物品ID
            name: 物品名称
            item_type: 物品类型 (seed, crop, etc.)
            quantity: 数量
        """
        self.item_id = item_id
        self.name = name
        self.item_type = item_type
        self.quantity = quantity

    def add(self, amount: int = 1) -> None:
        """增加数量"""
        self.quantity += amount

    def remove(self, amount: int = 1) -> bool:
        """减少数量

        Args:
            amount: 减少数量

        Returns:
            是否成功
        """
        if self.quantity < amount:
            return False
        self.quantity -= amount
        return True

    def to_dict(self) -> Dict[str, Any]:
        """序列化为字典"""
        return {
            "item_id": self.item_id,
            "name": self.name,
            "item_type": self.item_type,
            "quantity": self.quantity
        }


class Inventory:
    """仓库类，管理物品存储"""

    def __init__(self, max_slots: int = 10):
        """初始化仓库

        Args:
            max_slots: 最大栏位数
        """
        self.max_slots = max_slots
        # 物品字典：{item_id: InventoryItem}
        self.items: Dict[str, InventoryItem] = {}
        logger.debug(f"仓库初始化，最大栏位: {max_slots}")

    @property
    def used_slots(self) -> int:
        """已使用的栏位数"""
        return len(self.items)

    @property
    def available_slots(self) -> int:
        """可用的栏位数"""
        return self.max_slots - self.used_slots

    def add_item(self, item_id: str, name: str, item_type: str,
                 quantity: int = 1) -> tuple[bool, str]:
        """添加物品

        Args:
            item_id: 物品ID
            name: 物品名称
            item_type: 物品类型
            quantity: 数量

        Returns:
            (是否成功, 消息)
        """
        # 如果物品已存在，直接增加数量
        if item_id in self.items:
            self.items[item_id].add(quantity)
            logger.debug(f"仓库添加物品: {name} x{quantity} (已有)")
            return True, f"添加 {name} x{quantity}"

        # 检查是否有空闲栏位
        if self.available_slots <= 0:
            logger.warning("仓库已满，无法添加新物品")
            return False, "仓库已满"

        # 添加新物品
        self.items[item_id] = InventoryItem(item_id, name, item_type, quantity)
        logger.debug(f"仓库添加新物品: {name} x{quantity}")
        return True, f"添加 {name} x{quantity}"

    def remove_item(self, item_id: str, quantity: int = 1) -> tuple[bool, str]:
        """移除物品

        Args:
            item_id: 物品ID
            quantity: 数量

        Returns:
            (是否成功, 消息)
        """
        if item_id not in self.items:
            return False, "物品不存在"

        item = self.items[item_id]
        if item.quantity < quantity:
            return False, f"{item.name} 数量不足"

        item.remove(quantity)

        # 如果数量为0，移除该物品
        if item.quantity <= 0:
            del self.items[item_id]

        logger.debug(f"仓库移除物品: {item.name} x{quantity}")
        return True, f"移除 {item.name} x{quantity}"

    def get_item(self, item_id: str) -> Optional[InventoryItem]:
        """获取物品

        Args:
            item_id: 物品ID

        Returns:
            物品实例，不存在返回None
        """
        return self.items.get(item_id)

    def get_item_quantity(self, item_id: str) -> int:
        """获取物品数量

        Args:
            item_id: 物品ID

        Returns:
            物品数量
        """
        item = self.items.get(item_id)
        return item.quantity if item else 0

    def has_item(self, item_id: str, quantity: int = 1) -> bool:
        """检查是否有足够的物品

        Args:
            item_id: 物品ID
            quantity: 需要的数量

        Returns:
            是否有足够的物品
        """
        return self.get_item_quantity(item_id) >= quantity

    def get_all_items(self) -> List[InventoryItem]:
        """获取所有物品

        Returns:
            物品列表
        """
        return list(self.items.values())

    def get_items_by_type(self, item_type: str) -> List[InventoryItem]:
        """按类型获取物品

        Args:
            item_type: 物品类型

        Returns:
            物品列表
        """
        return [item for item in self.items.values() if item.item_type == item_type]

    def expand_slots(self, additional_slots: int) -> None:
        """扩展仓库栏位

        Args:
            additional_slots: 增加的栏位数
        """
        self.max_slots += additional_slots
        logger.info(f"仓库扩展 {additional_slots} 个栏位，总计 {self.max_slots}")

    def to_dict(self) -> Dict[str, Any]:
        """序列化为字典

        Returns:
            仓库数据字典
        """
        return {
            "max_slots": self.max_slots,
            "items": {k: v.to_dict() for k, v in self.items.items()}
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Inventory':
        """从字典反序列化

        Args:
            data: 仓库数据字典

        Returns:
            仓库实例
        """
        inventory = cls(data["max_slots"])
        for item_id, item_data in data.get("items", {}).items():
            inventory.items[item_id] = InventoryItem(
                item_data["item_id"],
                item_data["name"],
                item_data["item_type"],
                item_data["quantity"]
            )
        return inventory
