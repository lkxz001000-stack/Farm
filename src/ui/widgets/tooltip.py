"""提示框组件 - 显示详细信息，支持进度条和阶段刻度"""

import logging
import pygame
from typing import List, Tuple, Optional

logger = logging.getLogger(__name__)


class Tooltip:
    """提示框组件，支持文字内容和进度条"""

    # 颜色配置
    COLOR_BG = (40, 40, 40, 230)
    COLOR_BORDER = (150, 150, 150)
    COLOR_TEXT = (255, 255, 255)
    COLOR_TITLE = (255, 255, 200)
    COLOR_BAR_BG = (60, 60, 60)
    COLOR_BAR_FILL = (80, 180, 80)
    COLOR_BAR_BORDER = (120, 120, 120)
    COLOR_TICK = (200, 200, 200)
    COLOR_BAR_HARVESTABLE = (220, 180, 40)  # 可收获时进度条颜色

    def __init__(self, width: int = 200, padding: int = 10):
        self.width = width
        self.padding = padding
        self.visible = False
        self.x = 0
        self.y = 0

        # 文字内容
        self.title = ""
        self.lines: List[str] = []

        # 进度条状态
        self.progress_value = 0.0
        self.progress_visible = False
        self.progress_ticks: List[Tuple[float, str]] = []  # (位置0-1, 标签)
        self.progress_bar_color: Optional[Tuple[int, int, int]] = None  # 自定义进度条颜色
        self.progress_bottom_text: str = ""  # 进度条下方文字

        # 字体
        from src.utils.font_manager import get_font
        self.title_font = get_font(18, bold=True)
        self.text_font = get_font(16)
        self.tick_font = get_font(14)

    def show(self, x: int, y: int, title: str, lines: List[str]) -> None:
        """显示提示框"""
        self.x = x
        self.y = y
        self.title = title
        self.lines = lines
        self.visible = True

    def hide(self) -> None:
        """隐藏提示框"""
        self.visible = False

    def set_progress(self, value: float, ticks: List[Tuple[float, str]] = None,
                     bar_color: Tuple[int, int, int] = None,
                     bottom_text: str = "") -> None:
        """设置进度条

        Args:
            value: 进度值 (0.0 - 1.0)
            ticks: 刻度列表 [(位置, 标签), ...]
            bar_color: 自定义进度条填充颜色
            bottom_text: 进度条下方显示的文字
        """
        self.progress_value = max(0.0, min(1.0, value))
        self.progress_visible = True
        self.progress_ticks = ticks or []
        self.progress_bar_color = bar_color
        self.progress_bottom_text = bottom_text

    def clear_progress(self) -> None:
        """清除进度条"""
        self.progress_visible = False
        self.progress_ticks = []
        self.progress_value = 0.0
        self.progress_bar_color = None
        self.progress_bottom_text = ""

    def render(self, surface: pygame.Surface) -> None:
        """渲染提示框"""
        if not self.visible:
            return

        # 计算尺寸
        line_height = 20
        title_height = 28
        content_height = len(self.lines) * line_height
        bar_section_height = 0

        if self.progress_visible:
            bar_section_height = 50  # 进度条区域高度（含刻度标签）
            if self.progress_bottom_text:
                bar_section_height += 20  # 底部文字额外高度

        total_height = self.padding * 2 + title_height + content_height + bar_section_height

        # 确保在屏幕内
        screen_width, screen_height = surface.get_size()
        x = min(self.x, screen_width - self.width - 10)
        y = min(self.y, screen_height - total_height - 10)

        # 创建透明表面
        tooltip_surface = pygame.Surface(
            (self.width, total_height),
            pygame.SRCALPHA
        )
        tooltip_surface.fill(self.COLOR_BG)

        # 绘制标题
        if self.title:
            title_surface = self.title_font.render(self.title, True, self.COLOR_TITLE)
            tooltip_surface.blit(title_surface, (self.padding, self.padding))

        # 绘制文字内容
        text_y = self.padding + title_height
        for line in self.lines:
            text_surface = self.text_font.render(line, True, self.COLOR_TEXT)
            tooltip_surface.blit(text_surface, (self.padding, text_y))
            text_y += line_height

        # 绘制进度条
        if self.progress_visible:
            self._render_progress_bar(tooltip_surface, text_y)

        # 绘制边框
        pygame.draw.rect(
            tooltip_surface,
            self.COLOR_BORDER,
            tooltip_surface.get_rect(),
            1
        )

        surface.blit(tooltip_surface, (x, y))

    def _render_progress_bar(self, surface: pygame.Surface, start_y: int) -> None:
        """渲染带刻度的进度条

        Args:
            surface: 绘制目标
            start_y: 起始Y坐标
        """
        bar_x = self.padding
        bar_y = start_y + 5
        bar_width = self.width - self.padding * 2
        bar_height = 14

        # 背景
        bar_rect = pygame.Rect(bar_x, bar_y, bar_width, bar_height)
        pygame.draw.rect(surface, self.COLOR_BAR_BG, bar_rect)

        # 填充（支持自定义颜色）
        fill_color = self.progress_bar_color if self.progress_bar_color else self.COLOR_BAR_FILL
        fill_width = int(bar_width * self.progress_value)
        if fill_width > 0:
            fill_rect = pygame.Rect(bar_x, bar_y, fill_width, bar_height)
            pygame.draw.rect(surface, fill_color, fill_rect)

        # 绘制刻度线
        for tick_pos, _ in self.progress_ticks:
            tick_x = bar_x + int(bar_width * tick_pos)
            pygame.draw.line(
                surface, self.COLOR_TICK,
                (tick_x, bar_y - 2),
                (tick_x, bar_y + bar_height + 2),
                1
            )

        # 绘制阶段标签（在刻度之间居中显示）
        sorted_ticks = sorted(self.progress_ticks, key=lambda t: t[0])
        boundaries = [0.0] + [t[0] for t in sorted_ticks]
        for i, (_, label) in enumerate(sorted_ticks):
            left = boundaries[i]
            right = boundaries[i + 1]
            center = (left + right) / 2
            label_x = bar_x + int(bar_width * center)
            label_surface = self.tick_font.render(label, True, self.COLOR_TICK)
            label_rect = label_surface.get_rect(centerx=label_x, top=bar_y + bar_height + 3)
            surface.blit(label_surface, label_rect)

        # 百分比文字（进度条右侧）
        pct_text = f"{int(self.progress_value * 100)}%"
        pct_surface = self.tick_font.render(pct_text, True, self.COLOR_TEXT)
        pct_rect = pct_surface.get_rect(right=self.width - self.padding, top=bar_y - 2)
        surface.blit(pct_surface, pct_rect)

        # 进度条下方文字
        if self.progress_bottom_text:
            bottom_y = bar_y + bar_height + 20
            bottom_surface = self.text_font.render(self.progress_bottom_text, True, self.progress_bar_color or self.COLOR_TEXT)
            bottom_rect = bottom_surface.get_rect(centerx=bar_x + bar_width // 2, top=bottom_y)
            surface.blit(bottom_surface, bottom_rect)

        # 边框
        pygame.draw.rect(surface, self.COLOR_BAR_BORDER, bar_rect, 1)
