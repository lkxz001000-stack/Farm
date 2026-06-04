"""浮动提示组件 - 屏幕内临时消息显示"""

import logging
import pygame

logger = logging.getLogger(__name__)


class Toast:
    """浮动提示，支持渐隐效果"""

    # 颜色配置
    COLOR_BG = (60, 60, 60)
    COLOR_TEXT = (255, 255, 255)
    COLOR_BORDER = (180, 180, 180)

    def __init__(self):
        self.message: str = ""
        self.timer: float = 0.0
        self.duration: float = 3.0

        # 字体
        from src.utils.font_manager import get_font
        self.font = get_font(18)

    def show(self, message: str, duration: float = 3.0) -> None:
        """显示浮动提示

        Args:
            message: 提示内容
            duration: 显示时长（秒）
        """
        self.message = message
        self.timer = duration
        self.duration = duration

    def update(self, delta_time: float) -> None:
        """更新计时

        Args:
            delta_time: 帧间隔时间
        """
        if self.timer > 0:
            self.timer -= delta_time
            if self.timer <= 0:
                self.message = ""

    def render(self, surface: pygame.Surface) -> None:
        """渲染浮动提示

        Args:
            surface: 渲染表面
        """
        if not self.message:
            return

        text_surface = self.font.render(self.message, True, self.COLOR_TEXT)
        text_rect = text_surface.get_rect()
        padding = 12
        bar_width = text_rect.width + padding * 2
        bar_height = text_rect.height + padding * 2
        screen_width = surface.get_width()
        screen_height = surface.get_height()
        bar_x = (screen_width - bar_width) // 2
        bar_y = screen_height - bar_height - 40

        # 渐隐效果：最后0.5秒开始淡出
        alpha = 220
        if self.timer < 0.5:
            alpha = int(220 * max(0, self.timer / 0.5))

        # 半透明背景
        toast_surface = pygame.Surface((bar_width, bar_height), pygame.SRCALPHA)
        toast_surface.fill((*self.COLOR_BG, alpha))

        # 文字
        text_surface = self.font.render(self.message, True, self.COLOR_TEXT)
        toast_surface.blit(text_surface, (padding, padding))

        # 边框
        pygame.draw.rect(
            toast_surface, (*self.COLOR_BORDER, alpha),
            toast_surface.get_rect(), 1
        )

        surface.blit(toast_surface, (bar_x, bar_y))
