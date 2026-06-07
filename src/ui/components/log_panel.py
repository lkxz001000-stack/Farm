"""日志面板 - 显示游戏日志"""

import logging
import pygame
from typing import List, Dict, Any

from src.utils.logger import game_logger

logger = logging.getLogger(__name__)


class LogPanel:
    """日志面板组件"""

    # 颜色配置
    COLOR_BG = (40, 40, 40, 230)
    COLOR_BORDER = (150, 150, 150)
    COLOR_TEXT = (255, 255, 255)
    COLOR_INFO = (200, 200, 200)
    COLOR_SUCCESS = (100, 255, 100)
    COLOR_WARNING = (255, 255, 100)
    COLOR_ERROR = (255, 100, 100)

    def __init__(self, x: int, y: int, width: int, height: int):
        """初始化日志面板

        Args:
            x: X坐标
            y: Y坐标
            width: 宽度
            height: 高度
        """
        self.rect = pygame.Rect(x, y, width, height)
        self.visible = False

        # 字体
        from src.utils.font_manager import get_font
        self.font = get_font(16)

        # 滚动位置
        self.scroll_offset = 0
        self.line_height = 20
        self.max_visible_lines = height // self.line_height

        # 关闭按钮区域（面板右上角）
        self.close_btn_size = 30
        self.close_btn_rect = pygame.Rect(
            x + width - self.close_btn_size - 10,
            y + 10,
            self.close_btn_size,
            self.close_btn_size
        )

        logger.debug(f"创建日志面板: ({x}, {y})")

    def show(self) -> None:
        """显示日志面板"""
        self.visible = True
        self.scroll_offset = 0

    def hide(self) -> None:
        """隐藏日志面板"""
        self.visible = False

    def toggle(self) -> None:
        """切换显示状态"""
        self.visible = not self.visible
        if self.visible:
            self.scroll_offset = 0

    def scroll_up(self) -> None:
        """向上滚动"""
        self.scroll_offset = max(0, self.scroll_offset - 1)

    def scroll_down(self) -> None:
        """向下滚动"""
        logs = game_logger.get_game_logs(100)
        max_offset = max(0, len(logs) - self.max_visible_lines)
        self.scroll_offset = min(max_offset, self.scroll_offset + 1)

    def handle_event(self, event: pygame.event.Event) -> bool:
        """处理事件

        Args:
            event: Pygame事件

        Returns:
            是否处理了事件
        """
        if not self.visible:
            return False

        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self.hide()
                return True
            elif event.key == pygame.K_UP:
                self.scroll_up()
                return True
            elif event.key == pygame.K_DOWN:
                self.scroll_down()
                return True

        if event.type == pygame.MOUSEBUTTONDOWN:
            # 关闭按钮点击检测
            if event.button == 1 and self.close_btn_rect.collidepoint(event.pos):
                self.hide()
                return True
            # 滚轮滚动
            elif event.button == 4:  # 滚轮上
                self.scroll_up()
                return True
            elif event.button == 5:  # 滚轮下
                self.scroll_down()
                return True

        return False

    def render(self, surface: pygame.Surface) -> None:
        """渲染日志面板

        Args:
            surface: 渲染表面
        """
        if not self.visible:
            return

        # 创建透明表面
        panel_surface = pygame.Surface(
            (self.rect.width, self.rect.height),
            pygame.SRCALPHA
        )

        # 绘制背景
        panel_surface.fill(self.COLOR_BG)

        # 绘制标题
        title = self.font.render("游戏日志", True, self.COLOR_TEXT)
        panel_surface.blit(title, (10, 10))

        # 绘制右上角X按钮
        close_btn_local_rect = pygame.Rect(
            self.rect.width - self.close_btn_size - 10,
            10,
            self.close_btn_size,
            self.close_btn_size
        )
        pygame.draw.rect(panel_surface, (200, 50, 50), close_btn_local_rect)
        pygame.draw.rect(panel_surface, (255, 255, 255), close_btn_local_rect, 1)
        x_text = self.font.render("X", True, (255, 255, 255))
        x_rect = x_text.get_rect(center=close_btn_local_rect.center)
        panel_surface.blit(x_text, x_rect)

        # 获取日志
        logs = game_logger.get_game_logs(100)

        # 计算显示范围
        start_idx = self.scroll_offset
        end_idx = min(start_idx + self.max_visible_lines, len(logs))

        # 绘制日志
        y = 40
        for i in range(start_idx, end_idx):
            log = logs[i]
            timestamp = log.get("timestamp", "")
            message = log.get("message", "")
            log_type = log.get("type", "info")

            # 选择颜色
            if log_type == "success":
                color = self.COLOR_SUCCESS
            elif log_type == "warning":
                color = self.COLOR_WARNING
            elif log_type == "error":
                color = self.COLOR_ERROR
            else:
                color = self.COLOR_INFO

            # 绘制日志行
            text = f"[{timestamp}] {message}"
            text_surface = self.font.render(text, True, color)
            panel_surface.blit(text_surface, (10, y))
            y += self.line_height

        # 绘制边框
        pygame.draw.rect(
            panel_surface,
            self.COLOR_BORDER,
            panel_surface.get_rect(),
            1
        )

        # 绘制到屏幕
        surface.blit(panel_surface, self.rect)
