"""进度条组件 - 显示进度信息"""

import logging
import pygame
from typing import List, Tuple, Optional

logger = logging.getLogger(__name__)


class ProgressBar:
    """进度条组件，支持刻度显示"""

    # 颜色配置
    COLOR_BG = (50, 50, 50)
    COLOR_FILL = (100, 200, 100)
    COLOR_BORDER = (150, 150, 150)
    COLOR_TICK = (200, 200, 200)
    COLOR_TEXT = (255, 255, 255)

    def __init__(self, x: int, y: int, width: int, height: int,
                 max_value: float = 1.0, show_text: bool = True):
        """初始化进度条

        Args:
            x: X坐标
            y: Y坐标
            width: 宽度
            height: 高度
            max_value: 最大值
            show_text: 是否显示文字
        """
        self.rect = pygame.Rect(x, y, width, height)
        self.max_value = max_value
        self.current_value = 0.0
        self.show_text = show_text

        # 刻度列表：[(位置百分比, 颜色), ...]
        self.ticks: List[Tuple[float, Tuple[int, int, int]]] = []

        # 字体
        from src.utils.font_manager import get_font
        self.font = get_font(16)

        logger.debug(f"创建进度条: ({x}, {y})")

    def set_value(self, value: float) -> None:
        """设置当前值

        Args:
            value: 当前值
        """
        self.current_value = max(0, min(value, self.max_value))

    def set_max_value(self, max_value: float) -> None:
        """设置最大值

        Args:
            max_value: 最大值
        """
        self.max_value = max_value
        self.current_value = min(self.current_value, self.max_value)

    def add_tick(self, position: float, color: Tuple[int, int, int] = None) -> None:
        """添加刻度

        Args:
            position: 位置百分比 (0.0 - 1.0)
            color: 刻度颜色
        """
        if color is None:
            color = self.COLOR_TICK
        self.ticks.append((position, color))

    def clear_ticks(self) -> None:
        """清除所有刻度"""
        self.ticks.clear()

    @property
    def progress(self) -> float:
        """获取进度百分比"""
        if self.max_value <= 0:
            return 0.0
        return self.current_value / self.max_value

    def render(self, surface: pygame.Surface) -> None:
        """渲染进度条

        Args:
            surface: 渲染表面
        """
        # 绘制背景
        pygame.draw.rect(surface, self.COLOR_BG, self.rect)

        # 绘制填充
        fill_width = int(self.rect.width * self.progress)
        if fill_width > 0:
            fill_rect = pygame.Rect(
                self.rect.x, self.rect.y,
                fill_width, self.rect.height
            )
            pygame.draw.rect(surface, self.COLOR_FILL, fill_rect)

        # 绘制刻度
        for tick_pos, tick_color in self.ticks:
            tick_x = self.rect.x + int(self.rect.width * tick_pos)
            pygame.draw.line(
                surface, tick_color,
                (tick_x, self.rect.y),
                (tick_x, self.rect.y + self.rect.height),
                2
            )

        # 绘制边框
        pygame.draw.rect(surface, self.COLOR_BORDER, self.rect, 1)

        # 绘制文字
        if self.show_text:
            text = f"{int(self.progress * 100)}%"
            text_surface = self.font.render(text, True, self.COLOR_TEXT)
            text_rect = text_surface.get_rect(center=self.rect.center)
            surface.blit(text_surface, text_rect)

    def set_position(self, x: int, y: int) -> None:
        """设置位置

        Args:
            x: X坐标
            y: Y坐标
        """
        self.rect.x = x
        self.rect.y = y

    def set_colors(self, bg: Tuple[int, int, int] = None,
                   fill: Tuple[int, int, int] = None,
                   border: Tuple[int, int, int] = None) -> None:
        """设置颜色

        Args:
            bg: 背景色
            fill: 填充色
            border: 边框色
        """
        if bg:
            self.COLOR_BG = bg
        if fill:
            self.COLOR_FILL = fill
        if border:
            self.COLOR_BORDER = border
