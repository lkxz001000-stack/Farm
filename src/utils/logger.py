"""日志工具 - 配置游戏日志系统"""

import logging
import sys
from datetime import datetime
from typing import List, Dict


class GameLogger:
    """游戏日志管理器，支持控制台输出和游戏内日志显示"""

    def __init__(self, log_level: int = logging.INFO):
        """初始化日志系统

        Args:
            log_level: 日志级别
        """
        # 游戏内日志记录
        self.game_logs: List[Dict[str, str]] = []
        self.max_game_logs = 100  # 最大日志条数

        # 配置根日志器
        self.logger = logging.getLogger()
        self.logger.setLevel(log_level)

        # 控制台处理器
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(log_level)
        console_format = logging.Formatter(
            '%(asctime)s [%(levelname)s] %(name)s: %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        console_handler.setFormatter(console_format)
        self.logger.addHandler(console_handler)

        logger = logging.getLogger(__name__)
        logger.info("日志系统初始化完成")

    def add_game_log(self, message: str, log_type: str = "info") -> None:
        """添加游戏内日志

        Args:
            message: 日志消息
            log_type: 日志类型 (info, warning, error, success)
        """
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M")
        log_entry = {
            "timestamp": timestamp,
            "message": message,
            "type": log_type
        }
        self.game_logs.append(log_entry)

        # 保持日志数量在限制内
        if len(self.game_logs) > self.max_game_logs:
            self.game_logs.pop(0)

        logger = logging.getLogger(__name__)
        logger.info(f"[游戏日志] {message}")

    def get_game_logs(self, count: int = 50) -> List[Dict[str, str]]:
        """获取游戏内日志

        Args:
            count: 获取的日志条数

        Returns:
            日志列表
        """
        return self.game_logs[-count:]

    def clear_game_logs(self) -> None:
        """清除游戏内日志"""
        self.game_logs.clear()
        logger = logging.getLogger(__name__)
        logger.info("清除游戏内日志")


# 全局日志实例
game_logger = GameLogger()
