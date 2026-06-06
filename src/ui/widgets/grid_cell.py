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
    COLOR_PLANTED = (60, 100, 60)     # 已种植颜色（默认）
    COLOR_HOVER = (100, 80, 60)       # 悬停颜色
    COLOR_BORDER = (150, 150, 150)    # 边框颜色
    COLOR_TEXT = (255, 255, 255)      # 文字颜色

    # 生长阶段颜色
    COLOR_STAGE_SPROUT = (80, 180, 80)      # 发芽期（嫩绿色）
    COLOR_STAGE_GROWING = (40, 120, 40)     # 生长期（深绿色）
    COLOR_STAGE_MATURE = (200, 200, 120)    # 成熟期（浅黄色）
    COLOR_STAGE_HARVESTABLE = (220, 180, 40)  # 可收获（金黄色）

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
        self.crop_stage: Optional[str] = None  # 生长阶段名称
        self.level: int = 0  # 地块等级，0表示不显示

        # 点击回调
        self.on_click: Optional[Callable] = None
        self.on_hover: Optional[Callable] = None

        # 字体
        from src.utils.font_manager import get_font
        self.font = get_font(18)
        self.level_font = get_font(12)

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

    def set_crop_stage(self, stage: Optional[str]) -> None:
        """设置作物生长阶段（用于地块颜色变化）

        Args:
            stage: 生长阶段名称，None表示无作物
        """
        self.crop_stage = stage

    def set_level(self, level: int) -> None:
        """设置地块等级

        Args:
            level: 地块等级，0表示不显示
        """
        self.level = level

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
        elif self.crop_stage:
            # 根据生长阶段选择颜色
            stage_colors = {
                "sprout": self.COLOR_STAGE_SPROUT,
                "growing": self.COLOR_STAGE_GROWING,
                "mature": self.COLOR_STAGE_MATURE,
                "harvestable": self.COLOR_STAGE_HARVESTABLE,
            }
            bg_color = stage_colors.get(self.crop_stage, self.COLOR_PLANTED)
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

        # 绘制等级角标（右上角）
        if self.level > 0 and not self.is_locked:
            level_text = str(self.level)
            # 阴影
            shadow_surface = self.level_font.render(level_text, True, (0, 0, 0))
            shadow_rect = shadow_surface.get_rect(
                top=self.rect.top + 2,
                right=self.rect.right - 1
            )
            surface.blit(shadow_surface, shadow_rect)
            # 正文
            level_surface = self.level_font.render(level_text, True, (255, 255, 255))
            level_rect = level_surface.get_rect(
                top=self.rect.top + 1,
                right=self.rect.right - 2
            )
            surface.blit(level_surface, level_rect)

    def set_position(self, x: int, y: int) -> None:
        """设置位置

        Args:
            x: X坐标
            y: Y坐标
        """
        self.rect.x = x
        self.rect.y = y
