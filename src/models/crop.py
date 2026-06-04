"""作物类 - 管理作物的生长状态和属性"""

import logging
from enum import Enum
from typing import Dict, Any, Optional

logger = logging.getLogger(__name__)


class CropStage(Enum):
    """作物生长阶段"""
    SPROUT = "sprout"       # 发芽期
    GROWING = "growing"     # 生长期
    MATURE = "mature"       # 成熟期
    HARVESTABLE = "harvestable"  # 可收获


class Crop:
    """作物类，管理作物的生长和状态"""

    def __init__(self, crop_id: str, config: Dict[str, Any]):
        """初始化作物

        Args:
            crop_id: 作物ID
            config: 作物配置数据
        """
        self.crop_id = crop_id
        self.name = config["name"]
        self.display_name = config["display_name"]
        self.level = config["level"]
        self.description = config.get("description", "")

        # 生长阶段配置
        self.growth_stages = config["growth_stages"]
        self.stage_order = [CropStage.SPROUT, CropStage.GROWING, CropStage.MATURE]

        # 当前生长状态
        self.current_stage = CropStage.SPROUT
        self.stage_timer = 0.0  # 当前阶段已过时间
        self.total_grown_time = 0.0  # 总生长时间

        # 精通经验
        self.mastery_exp = 0
        self.mastery_level = 0

        # 奖励配置
        self.rewards = config["rewards"]
        self.seed_cost = config["seed_cost"]

        logger.debug(f"创建作物: {self.name} (ID: {self.crop_id})")

    @property
    def current_stage_duration(self) -> float:
        """获取当前阶段的持续时间"""
        stage_key = self.current_stage.value
        if stage_key in self.growth_stages:
            return self.growth_stages[stage_key]["duration"]
        return 0

    @property
    def current_stage_name(self) -> str:
        """获取当前阶段名称"""
        if self.current_stage == CropStage.HARVESTABLE:
            return "可收获"
        stage_key = self.current_stage.value
        if stage_key in self.growth_stages:
            return self.growth_stages[stage_key]["name"]
        return "未知"

    @property
    def progress_percentage(self) -> float:
        """获取当前阶段的进度百分比"""
        if self.current_stage == CropStage.HARVESTABLE:
            return 1.0
        duration = self.current_stage_duration
        if duration <= 0:
            return 1.0
        return min(self.stage_timer / duration, 1.0)

    @property
    def total_progress(self) -> float:
        """获取总体生长进度"""
        if self.current_stage == CropStage.HARVESTABLE:
            return 1.0

        total_duration = sum(
            stage["duration"] for stage in self.growth_stages.values()
        )
        return min(self.total_grown_time / total_duration, 1.0)

    def update(self, delta_time: float, speed_bonus: float = 1.0) -> None:
        """更新作物生长状态

        Args:
            delta_time: 帧间隔时间（秒）
            speed_bonus: 生长速度加成
        """
        if self.current_stage == CropStage.HARVESTABLE:
            return

        # 应用速度加成
        effective_time = delta_time * speed_bonus
        self.stage_timer += effective_time
        self.total_grown_time += effective_time

        # 检查是否进入下一阶段
        if self.stage_timer >= self.current_stage_duration:
            self._advance_stage()

    def _advance_stage(self) -> None:
        """进入下一生长阶段"""
        current_index = self.stage_order.index(self.current_stage)

        if current_index < len(self.stage_order) - 1:
            # 进入下一阶段
            self.current_stage = self.stage_order[current_index + 1]
            self.stage_timer = 0.0
            logger.info(f"作物 {self.name} 进入 {self.current_stage_name} 阶段")
        else:
            # 进入可收获状态
            self.current_stage = CropStage.HARVESTABLE
            logger.info(f"作物 {self.name} 已成熟，可以收获")

    def harvest(self, reward_bonus: float = 1.0) -> Dict[str, int]:
        """收获作物

        Args:
            reward_bonus: 奖励加成

        Returns:
            收获的奖励字典
        """
        if self.current_stage != CropStage.HARVESTABLE:
            logger.warning(f"作物 {self.name} 未成熟，无法收获")
            return {}

        # 计算奖励
        rewards = {
            "gold": int(self.rewards["gold"] * reward_bonus),
            "exp": int(self.rewards["exp"] * reward_bonus),
            "mastery_exp": self.rewards["mastery_exp"]
        }

        logger.info(f"收获作物 {self.name}: {rewards}")
        return rewards

    def add_mastery_exp(self, amount: int) -> bool:
        """添加精通经验

        Args:
            amount: 经验数量

        Returns:
            是否升级
        """
        self.mastery_exp += amount

        # 检查升级（简化版，每100点经验升一级）
        new_level = min(self.mastery_exp // 100, 99)
        if new_level > self.mastery_level:
            self.mastery_level = new_level
            logger.info(f"作物 {self.name} 精通等级提升至 {self.mastery_level}")
            return True
        return False

    def get_mastery_bonus(self) -> float:
        """获取精通等级带来的加成

        Returns:
            加成倍率
        """
        # 每级精通增加1%加成
        return 1.0 + (self.mastery_level * 0.01)

    def to_dict(self) -> Dict[str, Any]:
        """序列化为字典

        Returns:
            作物数据字典
        """
        return {
            "crop_id": self.crop_id,
            "current_stage": self.current_stage.value,
            "stage_timer": self.stage_timer,
            "total_grown_time": self.total_grown_time,
            "mastery_exp": self.mastery_exp,
            "mastery_level": self.mastery_level
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any], config: Dict[str, Any]) -> 'Crop':
        """从字典反序列化

        Args:
            data: 作物数据字典
            config: 作物配置数据

        Returns:
            作物实例
        """
        crop = cls(data["crop_id"], config)
        crop.current_stage = CropStage(data["current_stage"])
        crop.stage_timer = data["stage_timer"]
        crop.total_grown_time = data["total_grown_time"]
        crop.mastery_exp = data["mastery_exp"]
        crop.mastery_level = data["mastery_level"]
        return crop
