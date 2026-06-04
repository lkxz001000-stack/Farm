"""按钮组件 - 游戏中的按钮"""

import logging
import pygame
from typing import Callable, Optional, Tuple

logger = logging.getLogger(__name__)


class Button:
    """按钮组件"""

    # 颜色配置
    COLOR_NORMAL = (100, 100, 100)
    COLOR_HOVER = (130, 130, 130)
    COLOR_PRESSED = (70, 70, 70)
    COLOR_DISABLED = (60, 60, 60)
    COLOR_TEXT = (255, 255, 255)
    COLOR_BORDER = (150, 150, 150)

    def __init__(self, x: int, y: int, width: int, height: int,
                 text: str, callback: Optional[Callable] = None,
                 font_size: int = 22):
        """初始化按钮

        Args:
            x: X坐标
            y: Y坐标
            width: 宽度
            height: 高度
            text: 按钮文字
            callback: 点击回调函数
            font_size: 字体大小
        """
        self.rect = pygame.Rect(x, y, width, height)
        self.text = text
        self.callback = callback
        self.enabled = True
        self.visible = True

        # 状态
        self.hovered = False
        self.pressed = False

        # 字体
        from src.utils.font_manager import get_font
        self.font = get_font(font_size)

        logger.debug(f"创建按钮: {text}")

    def handle_event(self, event: pygame.event.Event) -> bool:
        """处理事件

        Args:
            event: Pygame事件

        Returns:
            是否处理了事件
        """
        if not self.visible or not self.enabled:
            return False

        if event.type == pygame.MOUSEMOTION:
            self.hovered = self.rect.collidepoint(event.pos)
            return False

        if event.type == pygame.MOUSEBUTTONDOWN:
            if event.button == 1 and self.hovered:
                self.pressed = True
                return True

        if event.type == pygame.MOUSEBUTTONUP:
            if event.button == 1 and self.pressed:
                self.pressed = False
                if self.hovered and self.callback:
                    self.callback()
                    return True

        return False

    def render(self, surface: pygame.Surface) -> None:
        """渲染按钮

        Args:
            surface: 渲染表面
        """
        if not self.visible:
            return

        # 选择颜色
        if not self.enabled:
            color = self.COLOR_DISABLED
        elif self.pressed:
            color = self.COLOR_PRESSED
        elif self.hovered:
            color = self.COLOR_HOVER
        else:
            color = self.COLOR_NORMAL

        # 绘制背景
        pygame.draw.rect(surface, color, self.rect)

        # 绘制边框
        pygame.draw.rect(surface, self.COLOR_BORDER, self.rect, 2)

        # 绘制文字（支持多行）
        lines = self.text.split("\n")
        line_height = self.font.size("Tg")[1] + 2
        total_height = line_height * len(lines)
        start_y = self.rect.centery - total_height // 2

        for i, line in enumerate(lines):
            text_surface = self.font.render(line, True, self.COLOR_TEXT)
            text_rect = text_surface.get_rect(
                centerx=self.rect.centerx,
                top=start_y + i * line_height
            )
            surface.blit(text_surface, text_rect)

    def set_position(self, x: int, y: int) -> None:
        """设置位置

        Args:
            x: X坐标
            y: Y坐标
        """
        self.rect.x = x
        self.rect.y = y

    def set_enabled(self, enabled: bool) -> None:
        """设置启用状态

        Args:
            enabled: 是否启用
        """
        self.enabled = enabled

    def set_visible(self, visible: bool) -> None:
        """设置可见状态

        Args:
            visible: 是否可见
        """
        self.visible = visible
