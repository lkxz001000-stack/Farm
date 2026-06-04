"""配置加载器 - 从JSON文件加载游戏配置"""

import json
import logging
import os
from typing import Any, Dict, Optional

logger = logging.getLogger(__name__)


class ConfigLoader:
    """游戏配置加载器"""

    def __init__(self, config_dir: str = "config"):
        """初始化配置加载器

        Args:
            config_dir: 配置文件目录
        """
        self.config_dir = config_dir
        self._configs: Dict[str, Any] = {}
        logger.info(f"配置加载器初始化，目录: {config_dir}")

    def load_config(self, filename: str) -> Optional[Dict[str, Any]]:
        """加载配置文件

        Args:
            filename: 配置文件名（不含扩展名）

        Returns:
            配置字典，加载失败返回None
        """
        filepath = os.path.join(self.config_dir, f"{filename}.json")
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                config = json.load(f)
                self._configs[filename] = config
                logger.info(f"加载配置文件: {filepath}")
                return config
        except FileNotFoundError:
            logger.error(f"配置文件不存在: {filepath}")
            return None
        except json.JSONDecodeError as e:
            logger.error(f"配置文件格式错误: {filepath}, 错误: {e}")
            return None

    def get_config(self, filename: str) -> Optional[Dict[str, Any]]:
        """获取已加载的配置

        Args:
            filename: 配置文件名（不含扩展名）

        Returns:
            配置字典，未加载返回None
        """
        if filename not in self._configs:
            return self.load_config(filename)
        return self._configs[filename]

    def get(self, filename: str, key: str, default: Any = None) -> Any:
        """获取配置项

        Args:
            filename: 配置文件名
            key: 配置键
            default: 默认值

        Returns:
            配置值
        """
        config = self.get_config(filename)
        if config is None:
            return default
        return config.get(key, default)

    def reload_all(self) -> None:
        """重新加载所有配置"""
        for filename in list(self._configs.keys()):
            self.load_config(filename)
        logger.info("重新加载所有配置")


# 全局配置加载器实例
config_loader = ConfigLoader()
