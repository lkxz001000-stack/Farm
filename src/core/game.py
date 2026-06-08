"""游戏主循环 - 管理游戏状态和主循环"""

import logging
import pygame
import sys
from typing import Optional

from src.core.event_manager import EventManager
from src.core.save_manager import SaveManager
from src.ui.ui_manager import UIManager
from src.ui.screens.welcome_screen import WelcomeScreen
from src.ui.screens.game_screen import GameScreen
from src.ui.screens.shop_screen import ShopScreen
from src.ui.screens.inventory_screen import InventoryScreen
from src.ui.screens.codex_screen import CodexScreen
from src.ui.screens.save_slot_screen import SaveSlotScreen
from src.utils.logger import game_logger
from src.utils.config_loader import config_loader

logger = logging.getLogger(__name__)


class Game:
    """游戏主类，管理游戏生命周期"""

    # 游戏状态常量
    STATE_WELCOME = "welcome"      # 欢迎界面：显示新游戏/载入/退出选项
    STATE_PLAYING = "playing"      # 游戏进行中：主游戏界面，玩家可操作地块
    STATE_SHOP = "shop"            # 商店界面：购买种子和道具
    STATE_INVENTORY = "inventory"  # 仓库界面：查看和管理已收获的作物
    STATE_CODEX = "codex"          # 图鉴界面：查看已解锁的作物信息
    STATE_PAUSED = "paused"        # 游戏暂停：暂停游戏更新和自动保存

    def __init__(self, width: int = 1024, height: int = 952):
        """初始化游戏

        Args:
            width: 窗口宽度
            height: 窗口高度
        """
        logger.info("初始化游戏...")

        # 初始化Pygame
        pygame.init()
        pygame.display.set_caption("放置农场")

        # 创建窗口
        self.width = width
        self.height = height
        self.screen = pygame.display.set_mode((width, height))

        # 游戏时钟
        self.clock = pygame.time.Clock()
        self.fps = 60

        # 游戏状态
        self.state = self.STATE_WELCOME
        self.running = True
        self.paused = False

        # 自动保存计时器（秒）
        self.auto_save_interval = 60
        self.auto_save_timer = 0.0

        # 事件管理器
        self.event_manager = EventManager()

        # 存档管理器
        self.save_manager = SaveManager()

        # UI管理器
        self.ui_manager = UIManager(self)

        # 加载配置
        self._load_configs()

        # 初始化界面
        self._init_screens()

        logger.info("游戏初始化完成")
        game_logger.add_game_log("游戏启动", "info")

    def _load_configs(self) -> None:
        """加载游戏配置"""
        config_loader.load_config("crops")
        config_loader.load_config("plots")
        config_loader.load_config("game")
        logger.info("游戏配置加载完成")

    def _init_screens(self) -> None:
        """初始化游戏界面"""
        # 注册界面
        self.ui_manager.register_screen("welcome", WelcomeScreen(self.ui_manager))
        self.ui_manager.register_screen("game", GameScreen(self.ui_manager))
        self.ui_manager.register_screen("shop", ShopScreen(self.ui_manager))
        self.ui_manager.register_screen("inventory", InventoryScreen(self.ui_manager))
        self.ui_manager.register_screen("codex", CodexScreen(self.ui_manager))
        self.ui_manager.register_screen("save_slot", SaveSlotScreen(self.ui_manager))

        # 初始显示欢迎界面
        self.ui_manager.switch_screen("welcome")

    def change_state(self, new_state: str) -> None:
        """改变游戏状态

        Args:
            new_state: 新的游戏状态
        """
        old_state = self.state
        self.state = new_state
        logger.info(f"游戏状态变更: {old_state} -> {new_state}")
        self.event_manager.emit("state_changed", {
            "old_state": old_state,
            "new_state": new_state
        })

    def handle_events(self) -> None:
        """处理游戏事件"""
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                # 检查当前是否在游戏界面，如果是则弹出确认弹窗
                if self.ui_manager.current_screen_name == "game":
                    game_screen = self.ui_manager.screens.get("game")
                    if game_screen and hasattr(game_screen, 'quit_confirm_visible'):
                        game_screen.quit_confirm_visible = True
                        game_screen._layout_quit_dialog()
                else:
                    self._on_quit()
                continue

            # 将事件传递给UI管理器处理
            self.ui_manager.handle_event(event)

            # 触发全局事件
            self.event_manager.emit("event", event)

    def _auto_save(self) -> bool:
        """执行自动保存

        Returns:
            是否保存成功
        """
        game_screen = self.ui_manager.screens.get("game")
        if game_screen and hasattr(game_screen, 'player'):
            # 有存档栏位时自动保存，无栏位时不保存（由 GameScreen 弹出栏位选择）
            if hasattr(game_screen, 'current_save_slot') and game_screen.current_save_slot:
                self.save_manager.save_game(game_screen.player, game_screen.current_save_slot)
                game_logger.add_game_log("游戏已自动保存", "info")
                logger.info("自动保存完成")
                # 显示Toast提示
                if hasattr(game_screen, '_show_toast'):
                    game_screen._show_toast("游戏已自动保存")
                return True
        return False

    def _on_quit(self) -> None:
        """退出游戏处理"""
        self._auto_save()
        self.running = False
        logger.info("收到退出事件")

    def update(self, delta_time: float) -> None:
        """更新游戏状态

        Args:
            delta_time: 帧间隔时间（秒）
        """
        if self.paused:
            return

        # 更新UI
        self.ui_manager.update(delta_time)

        # 触发更新事件
        self.event_manager.emit("update", delta_time)

        # 自动保存计时
        if self.state == self.STATE_PLAYING:
            self.auto_save_timer += delta_time
            if self.auto_save_timer >= self.auto_save_interval:
                self.auto_save_timer = 0.0
                self._auto_save()

    def render(self) -> None:
        """渲染游戏画面"""
        # 清屏
        self.screen.fill((50, 50, 50))  # 深灰色背景

        # 渲染UI
        self.ui_manager.render(self.screen)

        # 更新显示
        pygame.display.flip()

    def run(self) -> None:
        """运行游戏主循环"""
        logger.info("开始游戏主循环")

        while self.running:
            # 计算帧间隔时间
            delta_time = self.clock.tick(self.fps) / 1000.0

            # 处理事件
            self.handle_events()

            # 更新游戏状态
            self.update(delta_time)

            # 渲染画面
            self.render()

        # 游戏退出
        self.quit()

    def quit(self) -> None:
        """退出游戏"""
        logger.info("游戏退出")
        game_logger.add_game_log("游戏退出", "info")
        pygame.quit()
        sys.exit()

    def pause(self) -> None:
        """暂停游戏"""
        self.paused = True
        logger.info("游戏暂停")

    def resume(self) -> None:
        """恢复游戏"""
        self.paused = False
        logger.info("游戏恢复")
