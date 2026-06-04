"""UI管理器 - 管理游戏界面的切换和渲染"""

import logging
import pygame
from typing import Dict, Optional

logger = logging.getLogger(__name__)


class UIManager:
    """UI管理器，管理所有游戏界面"""

    def __init__(self, game):
        """初始化UI管理器

        Args:
            game: 游戏实例
        """
        self.game = game
        self.screens: Dict[str, object] = {}
        self.current_screen = None
        self.current_screen_name = ""

        logger.info("UI管理器初始化完成")

    def register_screen(self, name: str, screen) -> None:
        """注册界面

        Args:
            name: 界面名称
            screen: 界面实例
        """
        self.screens[name] = screen
        logger.debug(f"注册界面: {name}")

    def switch_screen(self, name: str) -> None:
        """切换界面

        Args:
            name: 界面名称
        """
        if name not in self.screens:
            logger.error(f"界面不存在: {name}")
            return

        # 退出当前界面
        if self.current_screen and hasattr(self.current_screen, 'on_exit'):
            self.current_screen.on_exit()

        # 切换到新界面
        self.current_screen = self.screens[name]
        self.current_screen_name = name

        # 进入新界面
        if hasattr(self.current_screen, 'on_enter'):
            self.current_screen.on_enter()

        logger.info(f"切换界面: {name}")

    def handle_event(self, event: pygame.event.Event) -> None:
        """处理事件

        Args:
            event: Pygame事件
        """
        if self.current_screen and hasattr(self.current_screen, 'handle_event'):
            self.current_screen.handle_event(event)

    def update(self, delta_time: float) -> None:
        """更新界面

        Args:
            delta_time: 帧间隔时间
        """
        if self.current_screen and hasattr(self.current_screen, 'update'):
            self.current_screen.update(delta_time)

    def render(self, surface: pygame.Surface) -> None:
        """渲染界面

        Args:
            surface: 渲染表面
        """
        if self.current_screen and hasattr(self.current_screen, 'render'):
            self.current_screen.render(surface)
