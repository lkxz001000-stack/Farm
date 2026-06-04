"""提示框组件 - 显示详细信息"""

import logging
import pygame
from typing import List, Tuple, Optional

logger = logging.getLogger(__name__)


class Tooltip:
    """提示框组件，用于显示详细信息"""

    # 颜色配置
    COLOR_BG = (40, 40, 40, 230)
    COLOR_BORDER = (150, 150, 150)
    COLOR_TEXT = (255, 255, 255)
    COLOR_TITLE = (255, 255, 200)

    def __init__(self, width: int = 200, padding: int = 10):
        """初始化提示框

        Args:
            width: 宽度
            padding: 内边距
        """
        self.width = width
        self.padding = padding
        self.visible = False
        self.x = 0
        self.y = 0

        # 内容
        self.title = ""
        self.lines: List[str] = []

        # 字体
        self.title_font = pygame.font.SysFont("microsoftyahei", 14, bold=True)
        self.text_font = pygame.font.SysFont("microsoftyahei", 12)

        logger.debug("创建提示框")

    def show(self, x: int, y: int, title: str, lines: List[str]) -> None:
        """显示提示框

        Args:
            x: X坐标
            y: Y坐标
            title: 标题
            lines: 内容行
        """
        self.x = x
        self.y = y
        self.title = title
        self.lines = lines
        self.visible = True

    def hide(self) -> None:
        """隐藏提示框"""
        self.visible = False

    def render(self, surface: pygame.Surface) -> None:
        """渲染提示框

        Args:
            surface: 渲染表面
        """
        if not self.visible:
            return

        # 计算高度
        line_height = 18
        title_height = 25
        total_height = self.padding * 2 + title_height + len(self.lines) * line_height

        # 确保提示框在屏幕内
        screen_width, screen_height = surface.get_size()
        x = min(self.x, screen_width - self.width - 10)
        y = min(self.y, screen_height - total_height - 10)

        # 创建透明表面
        tooltip_surface = pygame.Surface(
            (self.width, total_height),
            pygame.SRCALPHA
        )

        # 绘制背景
        tooltip_surface.fill(self.COLOR_BG)

        # 绘制标题
        if self.title:
            title_surface = self.title_font.render(self.title, True, self.COLOR_TITLE)
            tooltip_surface.blit(
                title_surface,
                (self.padding, self.padding)
            )

        # 绘制内容
        text_y = self.padding + title_height
        for line in self.lines:
            text_surface = self.text_font.render(line, True, self.COLOR_TEXT)
            tooltip_surface.blit(
                text_surface,
                (self.padding, text_y)
            )
            text_y += line_height

        # 绘制边框
        pygame.draw.rect(
            tooltip_surface,
            self.COLOR_BORDER,
            tooltip_surface.get_rect(),
            1
        )

        # 绘制到屏幕
        surface.blit(tooltip_surface, (x, y))
