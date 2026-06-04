"""欢迎界面 - 游戏启动界面"""

import logging
import pygame
from typing import TYPE_CHECKING

from src.ui.widgets.button import Button

if TYPE_CHECKING:
    from src.ui.ui_manager import UIManager

logger = logging.getLogger(__name__)


class WelcomeScreen:
    """欢迎界面"""

    def __init__(self, ui_manager: 'UIManager'):
        """初始化欢迎界面

        Args:
            ui_manager: UI管理器
        """
        self.ui_manager = ui_manager

        # 标题字体
        from src.utils.font_manager import get_font
        self.title_font = get_font(80, bold=True)
        self.subtitle_font = get_font(60)

        # 创建按钮
        screen_width, screen_height = 1024, 952
        button_width = 400
        button_height = 130
        button_x = (screen_width - button_width) // 2

        self.new_game_btn = Button(
            button_x, 410, button_width, button_height,
            "新游戏",
            self._on_new_game,
            font_size=50
        )

        self.load_game_btn = Button(
            button_x, 580, button_width, button_height,
            "载入游戏",
            self._on_load_game,
            font_size=50
        )

        self.quit_btn = Button(
            button_x, 750, button_width, button_height,
            "退出游戏",
            self._on_quit,
            font_size=50
        )

        self.buttons = [self.new_game_btn, self.load_game_btn, self.quit_btn]

        logger.info("欢迎界面初始化完成")

    def _on_new_game(self) -> None:
        """新游戏按钮回调"""
        logger.info("开始新游戏")
        # 重置存档栏位，确保新游戏不会沿用之前的栏位
        game_screen = self.ui_manager.screens.get("game")
        if game_screen:
            game_screen.current_save_slot = None
        self.ui_manager.switch_screen("game")

    def _on_load_game(self) -> None:
        """载入游戏按钮回调"""
        logger.info("载入游戏")
        save_slot_screen = self.ui_manager.screens.get("save_slot")
        save_slot_screen.set_mode("load")
        self.ui_manager.switch_screen("save_slot")

    def _on_quit(self) -> None:
        """退出游戏按钮回调"""
        logger.info("退出游戏")
        self.ui_manager.game.running = False

    def on_enter(self) -> None:
        """进入界面"""
        logger.info("进入欢迎界面")

    def on_exit(self) -> None:
        """退出界面"""
        logger.info("退出欢迎界面")

    def handle_event(self, event: pygame.event.Event) -> None:
        """处理事件

        Args:
            event: Pygame事件
        """
        for button in self.buttons:
            button.handle_event(event)

    def update(self, delta_time: float) -> None:
        """更新界面

        Args:
            delta_time: 帧间隔时间
        """
        pass

    def render(self, surface: pygame.Surface) -> None:
        """渲染界面

        Args:
            surface: 渲染表面
        """
        # 绘制背景
        surface.fill((40, 30, 20))

        # 绘制标题
        title_text = self.title_font.render("放置农场", True, (255, 220, 100))
        title_rect = title_text.get_rect(center=(surface.get_width() // 2, 150))
        surface.blit(title_text, title_rect)

        # 绘制副标题
        subtitle_text = self.subtitle_font.render("放置挂机种田游戏", True, (200, 200, 200))
        subtitle_rect = subtitle_text.get_rect(center=(surface.get_width() // 2, 220))
        surface.blit(subtitle_text, subtitle_rect)

        # 绘制按钮
        for button in self.buttons:
            button.render(surface)
