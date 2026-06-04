"""存档管理器 - 管理游戏存档"""

import json
import logging
import os
from datetime import datetime
from typing import Dict, Any, Optional

from src.models.player import Player
from src.utils.logger import game_logger

logger = logging.getLogger(__name__)


class SaveManager:
    """存档管理器，负责游戏存档的保存和加载"""

    def __init__(self, save_dir: str = "save"):
        """初始化存档管理器

        Args:
            save_dir: 存档目录
        """
        self.save_dir = save_dir
        self._ensure_save_dir()
        logger.info(f"存档管理器初始化，目录: {save_dir}")

    def _ensure_save_dir(self) -> None:
        """确保存档目录存在"""
        if not os.path.exists(self.save_dir):
            os.makedirs(self.save_dir)
            logger.info(f"创建存档目录: {self.save_dir}")

    def save_game(self, player: Player, slot: int = 1) -> bool:
        """保存游戏

        Args:
            player: 玩家实例
            slot: 存档槽位

        Returns:
            是否保存成功
        """
        try:
            # 构建存档数据
            save_data = {
                "version": "1.0",
                "timestamp": datetime.now().isoformat(),
                "player": player.to_dict()
            }

            # 生成文件路径
            filename = f"save_{slot}.json"
            filepath = os.path.join(self.save_dir, filename)

            # 保存到文件
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(save_data, f, ensure_ascii=False, indent=2)

            logger.info(f"游戏保存成功: {filepath}")
            game_logger.add_game_log("游戏已保存", "info")
            return True

        except Exception as e:
            logger.error(f"保存游戏失败: {e}")
            game_logger.add_game_log(f"保存失败: {e}", "error")
            return False

    def load_game(self, slot: int = 1) -> Optional[Player]:
        """加载游戏

        Args:
            slot: 存档槽位

        Returns:
            玩家实例，加载失败返回None
        """
        try:
            # 生成文件路径
            filename = f"save_{slot}.json"
            filepath = os.path.join(self.save_dir, filename)

            # 检查文件是否存在
            if not os.path.exists(filepath):
                logger.warning(f"存档文件不存在: {filepath}")
                return None

            # 读取存档
            with open(filepath, 'r', encoding='utf-8') as f:
                save_data = json.load(f)

            # 验证版本
            version = save_data.get("version")
            if version != "1.0":
                logger.warning(f"存档版本不匹配: {version}")
                return None

            # 加载玩家数据
            player_data = save_data.get("player")
            if not player_data:
                logger.error("存档数据格式错误")
                return None

            player = Player.from_dict(player_data)

            logger.info(f"游戏加载成功: {filepath}")
            game_logger.add_game_log("游戏已加载", "info")
            return player

        except Exception as e:
            logger.error(f"加载游戏失败: {e}")
            game_logger.add_game_log(f"加载失败: {e}", "error")
            return None

    def get_save_info(self, slot: int = 1) -> Optional[Dict[str, Any]]:
        """获取存档信息

        Args:
            slot: 存档槽位

        Returns:
            存档信息字典
        """
        try:
            filename = f"save_{slot}.json"
            filepath = os.path.join(self.save_dir, filename)

            if not os.path.exists(filepath):
                return None

            with open(filepath, 'r', encoding='utf-8') as f:
                save_data = json.load(f)

            return {
                "slot": slot,
                "version": save_data.get("version"),
                "timestamp": save_data.get("timestamp"),
                "player_gold": save_data.get("player", {}).get("gold", 0),
                "player_level": save_data.get("player", {}).get("farming_level", 1)
            }

        except Exception as e:
            logger.error(f"获取存档信息失败: {e}")
            return None

    def delete_save(self, slot: int = 1) -> bool:
        """删除存档

        Args:
            slot: 存档槽位

        Returns:
            是否删除成功
        """
        try:
            filename = f"save_{slot}.json"
            filepath = os.path.join(self.save_dir, filename)

            if os.path.exists(filepath):
                os.remove(filepath)
                logger.info(f"删除存档: {filepath}")
                return True

            return False

        except Exception as e:
            logger.error(f"删除存档失败: {e}")
            return False

    def get_all_saves(self) -> list:
        """获取所有存档信息

        Returns:
            存档信息列表
        """
        saves = []
        try:
            for filename in os.listdir(self.save_dir):
                if filename.startswith("save_") and filename.endswith(".json"):
                    slot = int(filename.split("_")[1].split(".")[0])
                    info = self.get_save_info(slot)
                    if info:
                        saves.append(info)
        except Exception as e:
            logger.error(f"获取存档列表失败: {e}")

        return saves
