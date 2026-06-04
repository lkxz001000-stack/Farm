"""网格单元组件 - 用于显示地块和仓库物品"""

import logging
import pygame
from typing import Optional, Callable, Tuple

logger = logging.getLogger(__name__)


class GridCell:
    """网格单元组件"""

    # 颜色配置
    COLOR_EMPTY = (80, 60, 40)        # 空地颜色（土壤色）
    COLOR_LOCKED = (60, 60, 60)       # 未解锁颜色（灰色）
    COLOR_PLANTED = (60, 100, 60)     # 已种植颜色
    COLOR_HOVER = (100, 80, 60)       # 悬停颜色
    COLOR_BORDER = (150, 150, 150)    # 边框颜色
    COLOR_TEXT = (255, 255, 255)      # 文字颜色

    def __init__(self, x: int, y: int, size: int = 50, cell_id: int = 0):
        """初始化网格单元

        Args:
            x: X坐标
            y: Y坐标
            size: 单元大小
            cell_id: 单元ID
        """
        self.rect = pygame.Rect(x, y, size, size)
        self.cell_id = cell_id
        self.size = size

        # 状态
        self.is_locked = True
        self.is_hovered = False
        self.display_text = ""
        self.text_color = self.COLOR_TEXT

        # 点击回调
        self.on_click: Optional[Callable] = None
        self.on_hover: Optional[Callable] = None

        # 字体
        self.font = pygame.font.SysFont("microsoftyahei", 16)

        logger.debug(f"创建网格单元: ID={cell_id}, 位置=({x}, {y})")

    def set_locked(self, locked: bool) -> None:
        """设置锁定状态

        Args:
            locked: 是否锁定
        """
        self.is_locked = locked

    def set_text(self, text: str, color: Tuple[int, int, int] = None) -> None:
        """设置显示文字

        Args:
            text: 显示文字
            color: 文字颜色
        """
        self.display_text = text
        if color:
            self.text_color = color
        else:
            self.text_color = self.COLOR_TEXT

    def handle_event(self, event: pygame.event.Event) -> bool:
        """处理事件

        Args:
            event: Pygame事件

        Returns:
            是否处理了事件
        """
        if event.type == pygame.MOUSEMOTION:
            was_hovered = self.is_hovered
            self.is_hovered = self.rect.collidepoint(event.pos)

            if self.is_hovered and not was_hovered:
                if self.on_hover:
                    self.on_hover(self)

        if event.type == pygame.MOUSEBUTTONDOWN:
            if event.button == 1 and self.is_hovered:
                if self.on_click:
                    self.on_click(self)
                    return True

        return False

    def render(self, surface: pygame.Surface) -> None:
        """渲染网格单元

        Args:
            surface: 渲染表面
        """
        # 选择背景颜色
        if self.is_locked:
            bg_color = self.COLOR_LOCKED
        elif self.display_text:
            bg_color = self.COLOR_PLANTED
        elif self.is_hovered:
            bg_color = self.COLOR_HOVER
        else:
            bg_color = self.COLOR_EMPTY

        # 绘制背景
        pygame.draw.rect(surface, bg_color, self.rect)

        # 绘制边框
        pygame.draw.rect(surface, self.COLOR_BORDER, self.rect, 1)

        # 绘制文字
        if self.display_text:
            text_surface = self.font.render(self.display_text, True, self.text_color)
            text_rect = text_surface.get_rect(center=self.rect.center)
            surface.blit(text_surface, text_rect)
        elif self.is_locked:
            # 绘制锁定标记
            lock_text = self.font.render("锁", True, (150, 150, 150))
            lock_rect = lock_text.get_rect(center=self.rect.center)
            surface.blit(lock_text, lock_rect)
        else:
            # 绘制空地标记
            empty_text = self.font.render("空", True, (180, 180, 180))
            empty_rect = empty_text.get_rect(center=self.rect.center)
            surface.blit(empty_text, empty_rect)

    def set_position(self, x: int, y: int) -> None:
        """设置位置

        Args:
            x: X坐标
            y: Y坐标
        """
        self.rect.x = x
        self.rect.y = y
