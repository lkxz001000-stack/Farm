"""玩家类 - 管理玩家的属性和状态"""

import logging
import random
from typing import Dict, Any, List, Optional

from src.models.inventory import Inventory
from src.models.plot import Plot
from src.utils.config_loader import config_loader

logger = logging.getLogger(__name__)


class Player:
    """玩家类，管理玩家的游戏状态"""

    def __init__(self):
        """初始化玩家"""
        # 加载配置
        game_config = config_loader.get_config("game")
        player_config = game_config.get("player", {})
        inventory_config = game_config.get("inventory", {})
        plots_config = game_config.get("plots", {})

        # 基础属性
        self.gold = player_config.get("initial_gold", 100)
        self.farming_level = player_config.get("initial_farming_level", 1)
        self.farming_exp = 0
        self.max_farming_level = player_config.get("max_farming_level", 99)

        # 仓库
        self.inventory = Inventory(inventory_config.get("initial_slots", 10))

        # 地块列表
        self.plots: List[Plot] = []

        # 解锁的作物列表
        self.unlocked_crops: List[str] = ["wheat"]  # 默认解锁小麦

        # 精通数据：{crop_id: {"exp": int, "level": int}}
        self.mastery_data: Dict[str, Dict[str, int]] = {}

        logger.info(f"玩家初始化完成，金币: {self.gold}，技能等级: {self.farming_level}")

    def add_gold(self, amount: int) -> None:
        """增加金币

        Args:
            amount: 增加数量
        """
        self.gold += amount
        logger.debug(f"金币增加 {amount}，当前: {self.gold}")

    def spend_gold(self, amount: int) -> bool:
        """花费金币

        Args:
            amount: 花费数量

        Returns:
            是否成功
        """
        if self.gold < amount:
            logger.warning(f"金币不足，需要 {amount}，当前 {self.gold}")
            return False
        self.gold -= amount
        logger.debug(f"金币花费 {amount}，剩余: {self.gold}")
        return True

    def add_farming_exp(self, amount: int) -> bool:
        """添加种植技能经验

        Args:
            amount: 经验数量

        Returns:
            是否升级
        """
        self.farming_exp += amount
        logger.debug(f"种植经验增加 {amount}，当前: {self.farming_exp}")

        # 检查升级
        if self._check_level_up():
            return True
        return False

    def _check_level_up(self) -> bool:
        """检查是否升级

        Returns:
            是否升级
        """
        if self.farming_level >= self.max_farming_level:
            return False

        # 计算升级所需经验（简化公式：每级需要 level * 100 经验）
        required_exp = self.farming_level * 100

        if self.farming_exp >= required_exp:
            self.farming_exp -= required_exp
            self.farming_level += 1
            logger.info(f"种植技能升级至 {self.farming_level} 级")
            return True

        return False

    def get_exp_for_next_level(self) -> int:
        """获取下一级所需经验

        Returns:
            所需经验
        """
        return self.farming_level * 100

    def get_exp_progress(self) -> float:
        """获取经验进度

        Returns:
            进度百分比 (0.0 - 1.0)
        """
        required = self.get_exp_for_next_level()
        if required <= 0:
            return 1.0
        return min(self.farming_exp / required, 1.0)

    def unlock_crop(self, crop_id: str) -> None:
        """解锁作物

        Args:
            crop_id: 作物ID
        """
        if crop_id not in self.unlocked_crops:
            self.unlocked_crops.append(crop_id)
            logger.info(f"解锁新作物: {crop_id}")

    def is_crop_unlocked(self, crop_id: str) -> bool:
        """检查作物是否已解锁

        Args:
            crop_id: 作物ID

        Returns:
            是否已解锁
        """
        return crop_id in self.unlocked_crops

    def add_mastery_exp(self, crop_id: str, amount: int) -> bool:
        """添加精通经验

        Args:
            crop_id: 作物ID
            amount: 经验数量

        Returns:
            是否升级
        """
        if crop_id not in self.mastery_data:
            self.mastery_data[crop_id] = {"exp": 0, "level": 0}
        data = self.mastery_data[crop_id]
        data["exp"] += amount

        # 读取精通配置
        game_config = config_loader.get_config("game")
        mastery_config = game_config.get("mastery", {})
        base = mastery_config.get("exp_per_level_base", 100)
        multiplier = mastery_config.get("exp_multiplier", 1.2)
        max_level = mastery_config.get("max_level", 99)

        # 计算等级：每级需要 base * multiplier^level 经验
        level = 0
        remaining = data["exp"]
        while level < max_level:
            required = int(base * (multiplier ** level))
            if remaining < required:
                break
            remaining -= required
            level += 1

        if level > data["level"]:
            data["level"] = level
            logger.info(f"作物 {crop_id} 精通等级提升至 {level}")
            return True
        return False

    def get_mastery_level(self, crop_id: str) -> int:
        """获取指定作物的精通等级

        Args:
            crop_id: 作物ID

        Returns:
            精通等级
        """
        return self.mastery_data.get(crop_id, {}).get("level", 0)

    def get_mastery_exp(self, crop_id: str) -> int:
        """获取指定作物的精通经验

        Args:
            crop_id: 作物ID

        Returns:
            精通经验
        """
        return self.mastery_data.get(crop_id, {}).get("exp", 0)

    def get_mastery_progress(self, crop_id: str) -> float:
        """获取当前精通等级内的经验进度

        Args:
            crop_id: 作物ID

        Returns:
            进度百分比 (0.0 - 1.0)
        """
        data = self.mastery_data.get(crop_id)
        if not data:
            return 0.0

        game_config = config_loader.get_config("game")
        mastery_config = game_config.get("mastery", {})
        base = mastery_config.get("exp_per_level_base", 100)
        multiplier = mastery_config.get("exp_multiplier", 1.2)

        # 计算当前等级已消耗的总经验
        level = data["level"]
        total_used = 0
        for i in range(level):
            total_used += int(base * (multiplier ** i))

        # 当前等级内已获得的经验
        current_level_exp = data["exp"] - total_used
        # 当前等级升级所需经验
        required = int(base * (multiplier ** level))

        if required <= 0:
            return 1.0
        return min(current_level_exp / required, 1.0)

    def get_harvest_quantity(self, crop_id: str) -> int:
        """根据精通等级计算收获果实数量

        精通等级越高，收获数量越多。
        基础范围 1~3，精通20级时提升到上限 3~6。

        Args:
            crop_id: 作物ID

        Returns:
            收获的果实数量
        """
        harvest_config = config_loader.get_config("game").get("harvest", {})
        base_min = harvest_config.get("base_min", 1)
        base_max = harvest_config.get("base_max", 3)
        max_min = harvest_config.get("max_min", 3)
        max_max = harvest_config.get("max_max", 6)
        levels_to_max = harvest_config.get("mastery_levels_to_max", 20)

        mastery_level = self.get_mastery_level(crop_id)
        # 计算精通进度比例，上限为1.0
        progress = min(mastery_level / levels_to_max, 1.0)

        # 线性插值计算当前范围
        current_min = base_min + (max_min - base_min) * progress
        current_max = base_max + (max_max - base_max) * progress

        # 取整后随机
        min_qty = int(current_min)
        max_qty = int(current_max)
        if max_qty < min_qty:
            max_qty = min_qty

        return random.randint(min_qty, max_qty)

    def get_gold_bonus(self) -> float:
        """获取种植等级带来的金币加成倍率

        Returns:
            金币加成倍率（如 1.5 表示 +50%）
        """
        level_bonus = config_loader.get_config("game").get("player", {}).get("level_bonus", {})
        per_level = level_bonus.get("gold_per_level", 0.01)
        return 1.0 + self.farming_level * per_level

    def get_exp_bonus(self) -> float:
        """获取种植等级带来的经验加成倍率

        Returns:
            经验加成倍率（如 1.5 表示 +50%）
        """
        level_bonus = config_loader.get_config("game").get("player", {}).get("level_bonus", {})
        per_level = level_bonus.get("exp_per_level", 0.01)
        return 1.0 + self.farming_level * per_level

    def get_growth_speed_bonus(self) -> float:
        """获取种植等级带来的生长速度加成倍率

        Returns:
            生长速度加成倍率（如 1.3 表示 +30%）
        """
        level_bonus = config_loader.get_config("game").get("player", {}).get("level_bonus", {})
        per_level = level_bonus.get("growth_speed_per_level", 0.005)
        return 1.0 + self.farming_level * per_level

    def add_plot(self, plot: Plot) -> None:
        """添加地块

        Args:
            plot: 地块实例
        """
        self.plots.append(plot)
        logger.debug(f"添加地块: ID={plot.plot_id}")

    def get_plot(self, plot_id: int) -> Optional[Plot]:
        """获取地块

        Args:
            plot_id: 地块ID

        Returns:
            地块实例
        """
        for plot in self.plots:
            if plot.plot_id == plot_id:
                return plot
        return None

    def get_unlocked_plots(self) -> List[Plot]:
        """获取已解锁的地块

        Returns:
            已解锁的地块列表
        """
        return [plot for plot in self.plots if plot.is_unlocked]

    def get_empty_plots(self) -> List[Plot]:
        """获取空闲地块

        Returns:
            空闲地块列表
        """
        return [plot for plot in self.plots
                if plot.is_unlocked and plot.crop is None]

    def to_dict(self) -> Dict[str, Any]:
        """序列化为字典

        Returns:
            玩家数据字典
        """
        return {
            "gold": self.gold,
            "farming_level": self.farming_level,
            "farming_exp": self.farming_exp,
            "unlocked_crops": self.unlocked_crops,
            "mastery_data": self.mastery_data,
            "inventory": self.inventory.to_dict(),
            "plots": [plot.to_dict() for plot in self.plots]
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Player':
        """从字典反序列化

        Args:
            data: 玩家数据字典

        Returns:
            玩家实例
        """
        player = cls()
        player.gold = data["gold"]
        player.farming_level = data["farming_level"]
        player.farming_exp = data["farming_exp"]
        player.unlocked_crops = data.get("unlocked_crops", ["wheat"])
        player.mastery_data = data.get("mastery_data", {})
        player.inventory = Inventory.from_dict(data["inventory"])

        # 地块需要从配置重建
        plots_config = config_loader.get_config("plots")
        crops_config = config_loader.get_config("crops")
        for plot_data in data.get("plots", []):
            plot = Plot.from_dict(plot_data, plots_config, crops_config)
            player.plots.append(plot)

        return player
