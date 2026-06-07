"""仓库界面 - 管理物品"""

import logging
import pygame
from typing import TYPE_CHECKING, List

from src.ui.widgets.button import Button
from src.ui.widgets.grid_cell import GridCell
from src.ui.widgets.tooltip import Tooltip
from src.ui.widgets.toast import Toast
from src.utils.config_loader import config_loader
from src.utils.logger import game_logger

if TYPE_CHECKING:
    from src.ui.ui_manager import UIManager

logger = logging.getLogger(__name__)


class InventoryScreen:
    """仓库界面"""

    def __init__(self, ui_manager: 'UIManager'):
        """初始化仓库界面

        Args:
            ui_manager: UI管理器
        """
        self.ui_manager = ui_manager

        # 加载配置
        self.crops_config = config_loader.get_config("crops")
        self.game_config = config_loader.get_config("game")

        # 字体
        from src.utils.font_manager import get_font
        self.font = get_font(18)
        self.title_font = get_font(26, bold=True)

        # 提示框
        self.tooltip = Tooltip(250, 10)

        # 浮动提示
        self.toast = Toast()

        # 选中的物品
        self.selected_item = None

        # 创建UI元素
        self._create_ui_elements()

        logger.info("仓库界面初始化完成")

    def _create_ui_elements(self) -> None:
        """创建UI元素"""
        # 返回按钮（右上角）
        self.back_btn = Button(874, 20, 100, 40, "返回", self._on_back)

        # 一键播种按钮
        self.plant_all_btn = Button(
            400, 500, 120, 40, "一键播种",
            self._on_plant_all
        )
        self.plant_all_btn.set_visible(False)

        # 出售按钮（选中作物时显示）
        self.sell_btn = Button(
            400, 500, 120, 40, "出售",
            self._on_sell
        )
        self.sell_btn.set_visible(False)

        # 一键出售按钮
        self.sell_all_btn = Button(
            540, 500, 120, 40, "一键出售",
            self._on_sell_all
        )
        self.sell_all_btn.set_visible(False)

        # 物品格子
        self.item_cells: List[GridCell] = []
        start_x = 100
        start_y = 120
        cell_size = 50
        gap = 10
        cols = 8

        for i in range(48):  # 最大48个栏位（去掉最后两个避免与文字重叠）
            x = start_x + (i % cols) * (cell_size + gap)
            y = start_y + (i // cols) * (cell_size + gap)
            cell = GridCell(x, y, cell_size, i)
            cell.on_click = self._on_item_click
            cell.on_hover = self._on_item_hover
            self.item_cells.append(cell)

    def _on_back(self) -> None:
        """返回按钮回调"""
        self.ui_manager.switch_screen("game")

    def _on_item_click(self, cell: GridCell) -> None:
        """物品点击回调

        Args:
            cell: 被点击的网格单元
        """
        game_screen = self.ui_manager.screens.get("game")
        if not game_screen:
            return

        player = game_screen.player
        items = player.inventory.get_all_items()

        if cell.cell_id < len(items):
            self.selected_item = items[cell.cell_id]
            is_seed = self.selected_item.item_type == "seed"
            is_crop = self.selected_item.item_type == "crop"
            self.plant_all_btn.set_visible(is_seed)
            self.sell_btn.set_visible(is_crop)
            self.sell_all_btn.set_visible(is_crop)
        else:
            self.selected_item = None
            self.plant_all_btn.set_visible(False)
            self.sell_btn.set_visible(False)
            self.sell_all_btn.set_visible(False)

    def _on_item_hover(self, cell: GridCell) -> None:
        """物品悬停回调

        Args:
            cell: 悬停的网格单元
        """
        game_screen = self.ui_manager.screens.get("game")
        if not game_screen:
            return

        player = game_screen.player
        items = player.inventory.get_all_items()

        if cell.cell_id < len(items):
            item = items[cell.cell_id]
            title = item.name
            lines = [
                f"类型: {item.item_type}",
                f"数量: {item.quantity}"
            ]

            # 作物类型显示售价
            if item.item_type == "crop":
                crop_config = self.crops_config.get(item.item_id)
                if crop_config:
                    sell_price = crop_config.get("sell_price", 0)
                    lines.append(f"售价: {sell_price} 金币/个")

            # 显示提示框
            mouse_pos = pygame.mouse.get_pos()
            self.tooltip.show(mouse_pos[0] + 20, mouse_pos[1], title, lines)
        else:
            self.tooltip.hide()

    def _on_plant_all(self) -> None:
        """一键播种"""
        if not self.selected_item or self.selected_item.item_type != "seed":
            return

        game_screen = self.ui_manager.screens.get("game")
        if not game_screen:
            return

        player = game_screen.player
        crop_id = self.selected_item.item_id.replace("seed_", "")
        crop_config = self.crops_config.get(crop_id)

        if not crop_config:
            return

        # 检查作物等级
        crop_level = crop_config["level"]

        # 获取空闲地块
        empty_plots = player.get_empty_plots()
        planted_count = 0

        for plot in empty_plots:
            # 检查地块等级是否足够
            if plot.level < crop_level:
                continue

            # 检查种子数量
            if player.inventory.get_item_quantity(self.selected_item.item_id) <= 0:
                break

            # 种植作物
            from src.models.crop import Crop
            crop = Crop(crop_id, crop_config)
            if plot.plant(crop):
                player.inventory.remove_item(self.selected_item.item_id, 1)
                planted_count += 1

        if planted_count > 0:
            game_logger.add_game_log(
                f"一键播种了{crop_config['name']}，{crop_config['name']}种子 -{planted_count}",
                "info"
            )
        else:
            game_logger.add_game_log("没有可播种的空闲地块", "warning")

    def _on_sell(self) -> None:
        """出售选中的作物果实"""
        if not self.selected_item or self.selected_item.item_type != "crop":
            return

        game_screen = self.ui_manager.screens.get("game")
        if not game_screen:
            return

        player = game_screen.player
        item = self.selected_item
        crop_config = self.crops_config.get(item.item_id)
        if not crop_config:
            return

        sell_price = crop_config.get("sell_price", 0)
        if sell_price <= 0:
            self.toast.show("该物品无法出售")
            return

        # 出售全部数量
        qty = item.quantity
        total_gold = sell_price * qty
        success, _ = player.inventory.remove_item(item.item_id, qty)
        if success:
            player.add_gold(total_gold)
            msg = f"出售 {item.name} x{qty}，获得 {total_gold} 金币"
            game_logger.add_game_log(msg, "success")
            self.toast.show(msg)
            # 清除选中状态
            self.selected_item = None
            self.sell_btn.set_visible(False)
            self.sell_all_btn.set_visible(False)

    def _on_sell_all(self) -> None:
        """一键出售所有作物果实"""
        game_screen = self.ui_manager.screens.get("game")
        if not game_screen:
            return

        player = game_screen.player
        crop_items = player.inventory.get_items_by_type("crop")
        if not crop_items:
            self.toast.show("没有可出售的作物")
            return

        total_gold = 0
        total_count = 0
        detail_parts = []

        for item in crop_items:
            crop_config = self.crops_config.get(item.item_id)
            if not crop_config:
                continue
            sell_price = crop_config.get("sell_price", 0)
            if sell_price <= 0:
                continue

            qty = item.quantity
            gold = sell_price * qty
            total_gold += gold
            total_count += qty
            detail_parts.append(f"{item.name}x{qty}")
            player.inventory.remove_item(item.item_id, qty)

        if total_count == 0:
            self.toast.show("没有可出售的作物")
            return

        player.add_gold(total_gold)
        detail = " ".join(detail_parts)
        msg = f"出售 {total_count}个({detail})，获得 {total_gold} 金币"
        game_logger.add_game_log(msg, "success")
        self.toast.show(msg)
        # 清除选中状态
        self.selected_item = None
        self.sell_btn.set_visible(False)
        self.sell_all_btn.set_visible(False)

    def on_enter(self) -> None:
        """进入界面"""
        logger.info("进入仓库界面")
        self.selected_item = None
        self.plant_all_btn.set_visible(False)
        self.sell_btn.set_visible(False)
        self.sell_all_btn.set_visible(False)

    def on_exit(self) -> None:
        """退出界面"""
        logger.info("退出仓库界面")

    def handle_event(self, event: pygame.event.Event) -> None:
        """处理事件

        Args:
            event: Pygame事件
        """
        self.back_btn.handle_event(event)
        self.plant_all_btn.handle_event(event)
        self.sell_btn.handle_event(event)
        self.sell_all_btn.handle_event(event)

        for cell in self.item_cells:
            cell.handle_event(event)

    def update(self, delta_time: float) -> None:
        """更新界面

        Args:
            delta_time: 帧间隔时间
        """
        self.toast.update(delta_time)

    def render(self, surface: pygame.Surface) -> None:
        """渲染界面

        Args:
            surface: 渲染表面
        """
        # 绘制背景
        surface.fill((40, 30, 20))

        # 绘制标题
        title_text = self.title_font.render("仓库", True, (255, 220, 100))
        surface.blit(title_text, (50, 30))

        # 绘制返回按钮
        self.back_btn.render(surface)

        # 获取玩家物品
        game_screen = self.ui_manager.screens.get("game")
        if not game_screen:
            return

        player = game_screen.player
        items = player.inventory.get_all_items()

        # 更新格子显示
        for i, cell in enumerate(self.item_cells):
            if i < len(items):
                item = items[i]
                # 显示物品名称第一个字
                cell.set_text(item.name[0] if item.name else "")
                # 如果数量大于1，显示数量
                if item.quantity > 1:
                    # TODO: 在右下角显示数量
                    pass
            else:
                cell.set_text("")
            cell.render(surface)

        # 绘制选中物品信息
        if self.selected_item:
            info_lines = [
                f"物品: {self.selected_item.name}",
                f"类型: {self.selected_item.item_type}",
                f"数量: {self.selected_item.quantity}"
            ]
            for i, line in enumerate(info_lines):
                text = self.font.render(line, True, (255, 255, 255))
                surface.blit(text, (100, 500 + i * 25))

        # 绘制一键播种按钮
        self.plant_all_btn.render(surface)

        # 绘制出售按钮
        self.sell_btn.render(surface)
        self.sell_all_btn.render(surface)

        # 绘制提示框
        self.tooltip.render(surface)

        # 绘制浮动提示
        self.toast.render(surface)
