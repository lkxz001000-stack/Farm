"""地块类 - 管理农田地块的属性和状态"""

import logging
from typing import Dict, Any, Optional

from src.models.crop import Crop

logger = logging.getLogger(__name__)


class Plot:
    """地块类，管理单个农田地块"""

    MAX_LEVEL = 10

    def __init__(self, plot_id: int, x: int, y: int, config: Dict[str, Any]):
        """初始化地块

        Args:
            plot_id: 地块ID
            x: 网格X坐标
            y: 网格Y坐标
            config: 地块配置数据
        """
        self.plot_id = plot_id
        self.x = x
        self.y = y
        self.level = 1
        self.is_unlocked = False
        self.crop: Optional[Crop] = None

        # 解锁要求
        self.unlock_requirements = config.get("unlock_requirements", {})

        # 地块等级配置
        self.level_config = config.get("plot_levels", {})

        logger.debug(f"创建地块: ID={plot_id}, 位置=({x}, {y})")

    def unlock(self, farming_level: int, gold: int) -> tuple[bool, str]:
        """解锁地块

        Args:
            farming_level: 当前种植技能等级
            gold: 当前金币

        Returns:
            (是否成功, 消息)
        """
        if self.is_unlocked:
            return True, "地块已解锁"

        req = self.unlock_requirements.get(str(self.plot_id), {})
        required_level = req.get("level", 1)
        cost = req.get("cost", 0)

        if farming_level < required_level:
            return False, f"需要种植技能等级 {required_level}"

        if gold < cost:
            return False, f"需要 {cost} 金币"

        self.is_unlocked = True
        logger.info(f"地块 {self.plot_id} 解锁成功")
        return True, "解锁成功"

    def can_plant(self, crop_level: int) -> bool:
        """检查是否可以种植指定等级的作物

        Args:
            crop_level: 作物等级

        Returns:
            是否可以种植
        """
        if not self.is_unlocked:
            return False
        if self.crop is not None:
            return False
        return crop_level <= self.level

    def plant(self, crop: Crop) -> bool:
        """种植作物

        Args:
            crop: 作物实例

        Returns:
            是否种植成功
        """
        if not self.can_plant(crop.level):
            logger.warning(f"无法在地块 {self.plot_id} 种植 {crop.name}")
            return False

        self.crop = crop
        logger.info(f"在地块 {self.plot_id} 种植 {crop.name}")
        return True

    def harvest(self) -> Optional[Dict[str, int]]:
        """收获作物

        Returns:
            收获的奖励，如果没有可收获的作物则返回None
        """
        if self.crop is None:
            return None

        # 获取地块加成
        growth_bonus = self.get_growth_speed_bonus()
        reward_bonus = self.get_reward_bonus()

        # 收获作物
        rewards = self.crop.harvest(reward_bonus)
        if rewards:
            self.crop = None
            logger.info(f"地块 {self.plot_id} 收获完成")
            return rewards

        return None

    def update(self, delta_time: float, extra_speed_bonus: float = 1.0) -> None:
        """更新地块状态

        Args:
            delta_time: 帧间隔时间（秒）
            extra_speed_bonus: 额外的速度加成（如种植等级加成），与地块等级加成相乘
        """
        if self.crop is not None:
            speed_bonus = self.get_growth_speed_bonus() * extra_speed_bonus
            self.crop.update(delta_time, speed_bonus)

    def upgrade(self, gold: int) -> tuple[bool, str]:
        """升级地块

        Args:
            gold: 当前金币

        Returns:
            (是否成功, 消息)
        """
        if self.level >= self.MAX_LEVEL:
            return False, "地块已达最大等级"

        next_level = self.level + 1
        level_config = self.level_config.get(str(next_level), {})
        cost = level_config.get("upgrade_cost", 0)

        if gold < cost:
            return False, f"需要 {cost} 金币"

        self.level = next_level
        logger.info(f"地块 {self.plot_id} 升级至 {self.level} 级")
        return True, f"升级至 {self.level} 级"

    def get_growth_speed_bonus(self) -> float:
        """获取生长速度加成

        Returns:
            速度加成倍率
        """
        level_config = self.level_config.get(str(self.level), {})
        return level_config.get("growth_speed_bonus", 1.0)

    def get_reward_bonus(self) -> float:
        """获取奖励加成

        Returns:
            奖励加成倍率
        """
        level_config = self.level_config.get(str(self.level), {})
        return level_config.get("reward_bonus", 1.0)

    def get_upgrade_cost(self) -> int:
        """获取升级费用

        Returns:
            升级所需金币
        """
        if self.level >= self.MAX_LEVEL:
            return 0
        next_level = self.level + 1
        level_config = self.level_config.get(str(next_level), {})
        return level_config.get("upgrade_cost", 0)

    def to_dict(self) -> Dict[str, Any]:
        """序列化为字典

        Returns:
            地块数据字典
        """
        return {
            "plot_id": self.plot_id,
            "x": self.x,
            "y": self.y,
            "level": self.level,
            "is_unlocked": self.is_unlocked,
            "crop": self.crop.to_dict() if self.crop else None
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any], config: Dict[str, Any],
                  crop_configs: Dict[str, Any]) -> 'Plot':
        """从字典反序列化

        Args:
            data: 地块数据字典
            config: 地块配置数据
            crop_configs: 作物配置数据

        Returns:
            地块实例
        """
        plot = cls(data["plot_id"], data["x"], data["y"], config)
        plot.level = data["level"]
        plot.is_unlocked = data["is_unlocked"]

        if data.get("crop"):
            crop_data = data["crop"]
            crop_id = crop_data["crop_id"]
            if crop_id in crop_configs:
                plot.crop = Crop.from_dict(crop_data, crop_configs[crop_id])

        return plot
