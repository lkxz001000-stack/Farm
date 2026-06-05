"""图鉴界面 - 显示已解锁的作物信息"""

import logging
import pygame
from typing import TYPE_CHECKING, List, Dict, Any

from src.ui.widgets.button import Button
from src.ui.widgets.progress_bar import ProgressBar
from src.utils.config_loader import config_loader

if TYPE_CHECKING:
    from src.ui.ui_manager import UIManager

logger = logging.getLogger(__name__)


class CodexScreen:
    """图鉴界面"""

    def __init__(self, ui_manager: 'UIManager'):
        """初始化图鉴界面

        Args:
            ui_manager: UI管理器
        """
        self.ui_manager = ui_manager

        # 加载配置
        self.crops_config = config_loader.get_config("crops")

        # 字体
        from src.utils.font_manager import get_font
        self.font = get_font(18)
        self.title_font = get_font(26, bold=True)
        self.small_font = get_font(16)

        # 创建UI元素
        self._create_ui_elements()

        logger.info("图鉴界面初始化完成")

    def _create_ui_elements(self) -> None:
        """创建UI元素"""
        # 返回按钮（右上角）
        self.back_btn = Button(874, 20, 100, 40, "返回", self._on_back)

        # 作物条目
        self.crop_entries: List[Dict[str, Any]] = []
        start_x = 100
        start_y = 120
        entry_width = 250
        entry_height = 160
        gap = 20

        for i, (crop_id, crop_config) in enumerate(self.crops_config.items()):
            x = start_x + (i % 3) * (entry_width + gap)
            y = start_y + (i // 3) * (entry_height + gap)

            entry = {
                "crop_id": crop_id,
                "config": crop_config,
                "rect": pygame.Rect(x, y, entry_width, entry_height),
                "mastery_bar": ProgressBar(
                    x + 10, y + 100, entry_width - 20, 15,
                    1.0, show_text=True
                )
            }
            self.crop_entries.append(entry)

    def _on_back(self) -> None:
        """返回按钮回调"""
        self.ui_manager.switch_screen("game")

    def on_enter(self) -> None:
        """进入界面"""
        logger.info("进入图鉴界面")

    def on_exit(self) -> None:
        """退出界面"""
        logger.info("退出图鉴界面")

    def handle_event(self, event: pygame.event.Event) -> None:
        """处理事件

        Args:
            event: Pygame事件
        """
        self.back_btn.handle_event(event)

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
        title_text = self.title_font.render("作物图鉴", True, (255, 220, 100))
        surface.blit(title_text, (50, 30))

        # 绘制返回按钮
        self.back_btn.render(surface)

        # 获取玩家数据
        game_screen = self.ui_manager.screens.get("game")
        if not game_screen:
            return

        player = game_screen.player

        # 绘制作物条目
        for entry in self.crop_entries:
            crop_id = entry["crop_id"]
            crop_config = entry["config"]
            rect = entry["rect"]

            # 检查是否已解锁
            is_unlocked = player.is_crop_unlocked(crop_id)

            # 绘制背景
            bg_color = (60, 60, 60) if is_unlocked else (40, 40, 40)
            pygame.draw.rect(surface, bg_color, rect)
            pygame.draw.rect(surface, (150, 150, 150), rect, 1)

            if is_unlocked:
                # 绘制作物名称
                name_text = self.font.render(
                    crop_config["name"], True, (255, 255, 255)
                )
                surface.blit(name_text, (rect.x + 10, rect.y + 10))

                # 绘制作物等级
                level_text = self.small_font.render(
                    f"等级: {crop_config['level']}", True, (200, 200, 200)
                )
                surface.blit(level_text, (rect.x + 10, rect.y + 35))

                # 绘制生长时间
                total_time = sum(
                    stage["duration"]
                    for stage in crop_config["growth_stages"].values()
                )
                time_text = self.small_font.render(
                    f"生长时间: {total_time}秒", True, (200, 200, 200)
                )
                surface.blit(time_text, (rect.x + 10, rect.y + 55))

                # 绘制精通等级
                mastery_level = player.get_mastery_level(crop_id)
                mastery_text = self.small_font.render(
                    f"精通等级: {mastery_level}", True, (200, 200, 200)
                )
                surface.blit(mastery_text, (rect.x + 10, rect.y + 78))

                # 绘制精通进度条（当前等级内的经验进度）
                mastery_progress = player.get_mastery_progress(crop_id)
                entry["mastery_bar"].set_value(mastery_progress)
                entry["mastery_bar"].render(surface)

                # 作物说明（预留区域，后续填充）
                desc = crop_config.get("description", "")
                if desc:
                    desc_text = self.small_font.render(desc, True, (180, 180, 180))
                    surface.blit(desc_text, (rect.x + 10, rect.y + 125))
            else:
                # 绘制未解锁提示
                lock_text = self.font.render("未解锁", True, (150, 150, 150))
                lock_rect = lock_text.get_rect(center=rect.center)
                surface.blit(lock_text, lock_rect)
