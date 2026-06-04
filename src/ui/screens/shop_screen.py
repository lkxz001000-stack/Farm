"""商店界面 - 购买种子和物品"""

import logging
import pygame
from typing import TYPE_CHECKING, List, Dict, Any

from src.ui.widgets.button import Button
from src.ui.widgets.tooltip import Tooltip
from src.ui.widgets.toast import Toast
from src.utils.config_loader import config_loader
from src.utils.logger import game_logger

if TYPE_CHECKING:
    from src.ui.ui_manager import UIManager

logger = logging.getLogger(__name__)


class ShopScreen:
    """商店界面"""

    def __init__(self, ui_manager: 'UIManager'):
        """初始化商店界面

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

        # 商品列表
        self.shop_items: List[Dict[str, Any]] = []
        self._init_shop_items()

        # 创建UI元素
        self._create_ui_elements()

        logger.info("商店界面初始化完成")

    def _init_shop_items(self) -> None:
        """初始化商品列表"""
        # 种子商品
        for crop_id, crop_config in self.crops_config.items():
            self.shop_items.append({
                "id": f"seed_{crop_id}",
                "name": f"{crop_config['name']}种子",
                "type": "seed",
                "crop_id": crop_id,
                "price": crop_config["seed_cost"],
                "level_req": crop_config["level"],
                "description": crop_config.get("description", "")
            })

        # 仓库扩容商品
        inventory_config = self.game_config.get("inventory", {})
        self.shop_items.append({
            "id": "expand_inventory",
            "name": "仓库扩容",
            "type": "expand",
            "price": inventory_config.get("slot_cost_base", 100),
            "description": "增加5个仓库栏位"
        })

    def _create_ui_elements(self) -> None:
        """创建UI元素"""
        # 返回按钮（右上角）
        self.back_btn = Button(874, 20, 100, 40, "返回", self._on_back)

        # 商品按钮
        self.item_buttons: List[Button] = []
        start_x = 100
        start_y = 120
        button_width = 150
        button_height = 60
        gap = 20

        for i, item in enumerate(self.shop_items):
            x = start_x + (i % 4) * (button_width + gap)
            y = start_y + (i // 4) * (button_height + gap)
            btn = Button(
                x, y, button_width, button_height,
                f"{item['name']}\n{item['price']}金",
                lambda item_id=item['id']: self._on_buy_item(item_id)
            )
            self.item_buttons.append(btn)

    def _on_back(self) -> None:
        """返回按钮回调"""
        self.ui_manager.switch_screen("game")

    def _on_buy_item(self, item_id: str) -> None:
        """购买物品

        Args:
            item_id: 物品ID
        """
        game_screen = self.ui_manager.screens.get("game")
        if not game_screen:
            return

        player = game_screen.player

        # 查找商品
        item = next((i for i in self.shop_items if i["id"] == item_id), None)
        if not item:
            return

        # 检查等级要求
        if "level_req" in item:
            if player.farming_level < item["level_req"]:
                msg = f"等级不足，需要 {item['level_req']} 级"
                logger.info(msg)
                game_logger.add_game_log(msg, "warning")
                self.toast.show(msg)
                return

        # 检查金币
        if player.gold < item["price"]:
            logger.info("金币不足")
            game_logger.add_game_log("金币不足", "warning")
            self.toast.show("金币不足")
            return

        # 购买物品
        if item["type"] == "seed":
            # 购买种子
            crop_id = item["crop_id"]
            crop_config = self.crops_config[crop_id]
            success, message = player.inventory.add_item(
                f"seed_{crop_id}",
                f"{crop_config['name']}种子",
                "seed",
                1
            )
            if success:
                player.spend_gold(item["price"])
                msg = f"购买了{crop_config['name']}种子，花费 {item['price']} 金币"
                game_logger.add_game_log(msg, "info")
                self.toast.show(msg)
            else:
                logger.info(f"购买失败: {message}")
                game_logger.add_game_log(f"购买失败: {message}", "warning")
                self.toast.show(f"购买失败: {message}")

        elif item["type"] == "expand":
            # 仓库扩容
            inventory_config = self.game_config.get("inventory", {})
            max_slots = inventory_config.get("max_slots", 50)
            if player.inventory.max_slots >= max_slots:
                logger.info("仓库已达最大容量")
                game_logger.add_game_log("仓库已达最大容量", "warning")
                self.toast.show("仓库已达最大容量")
                return

            player.spend_gold(item["price"])
            player.inventory.expand_slots(5)
            msg = f"仓库扩容5个栏位，花费 {item['price']} 金币"
            game_logger.add_game_log(msg, "info")
            self.toast.show(msg)

    def on_enter(self) -> None:
        """进入界面"""
        logger.info("进入商店界面")

    def on_exit(self) -> None:
        """退出界面"""
        logger.info("退出商店界面")

    def handle_event(self, event: pygame.event.Event) -> None:
        """处理事件

        Args:
            event: Pygame事件
        """
        self.back_btn.handle_event(event)
        for btn in self.item_buttons:
            btn.handle_event(event)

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
        title_text = self.title_font.render("商店", True, (255, 220, 100))
        surface.blit(title_text, (50, 30))

        # 绘制金币信息（标题右侧）
        game_screen = self.ui_manager.screens.get("game")
        if game_screen:
            gold_text = f"金币: {game_screen.player.gold}"
            gold_surface = self.font.render(gold_text, True, (255, 220, 100))
            surface.blit(gold_surface, (200, 35))

        # 绘制返回按钮
        self.back_btn.render(surface)

        # 绘制商品按钮
        for btn in self.item_buttons:
            btn.render(surface)

        # 绘制提示框
        self.tooltip.render(surface)

        # 绘制浮动提示
        self.toast.render(surface)
