"""主游戏界面 - 游戏主界面"""

import logging
import pygame
from typing import TYPE_CHECKING, Optional, List

from src.ui.widgets.button import Button
from src.ui.widgets.progress_bar import ProgressBar
from src.ui.widgets.grid_cell import GridCell
from src.ui.widgets.tooltip import Tooltip
from src.ui.components.log_panel import LogPanel
from src.models.player import Player
from src.models.plot import Plot
from src.models.crop import Crop
from src.utils.config_loader import config_loader
from src.utils.logger import game_logger

if TYPE_CHECKING:
    from src.ui.ui_manager import UIManager

logger = logging.getLogger(__name__)


class GameScreen:
    """主游戏界面"""

    def __init__(self, ui_manager: 'UIManager'):
        """初始化主游戏界面

        Args:
            ui_manager: UI管理器
        """
        self.ui_manager = ui_manager

        # 玩家数据
        self.player = Player()

        # 加载配置
        self.game_config = config_loader.get_config("game")
        self.crops_config = config_loader.get_config("crops")
        self.plots_config = config_loader.get_config("plots")

        # 初始化地块
        self._init_plots()

        # UI元素
        self.grid_cells: List[GridCell] = []
        self.tooltip = Tooltip(200, 10)

        # 字体
        self.font = pygame.font.SysFont("microsoftyahei", 16)
        self.title_font = pygame.font.SysFont("microsoftyahei", 20, bold=True)

        # 创建UI元素
        self._create_ui_elements()

        logger.info("主游戏界面初始化完成")

    def _init_plots(self) -> None:
        """初始化地块"""
        plots_config = self.game_config.get("plots", {})
        initial_count = plots_config.get("initial_count", 3)
        grid_rows = plots_config.get("grid_rows", 8)
        grid_cols = plots_config.get("grid_cols", 8)

        # 创建地块列表（8x8=64个）
        for i in range(grid_rows * grid_cols):
            row = i // grid_cols
            col = i % grid_cols
            plot = Plot(i, col, row, self.plots_config)

            # 前几个地块默认解锁
            if i < initial_count:
                plot.is_unlocked = True

            self.player.add_plot(plot)

    def _create_ui_elements(self) -> None:
        """创建UI元素"""
        plots_config = self.game_config.get("plots", {})
        cell_size = plots_config.get("cell_size", 50)
        grid_start_x = 50
        grid_start_y = 100

        # 创建地块网格
        for plot in self.player.plots:
            x = grid_start_x + plot.x * (cell_size + 5)
            y = grid_start_y + plot.y * (cell_size + 5)
            cell = GridCell(x, y, cell_size, plot.plot_id)

            # 设置状态
            cell.set_locked(not plot.is_unlocked)
            if plot.crop:
                cell.set_text(plot.crop.display_name)

            # 设置回调
            cell.on_click = self._on_plot_click
            cell.on_hover = self._on_plot_hover

            self.grid_cells.append(cell)

        # 创建按钮
        button_x = 600
        self.shop_btn = Button(button_x, 100, 120, 40, "商店", self._on_shop)
        self.inventory_btn = Button(button_x, 160, 120, 40, "仓库", self._on_inventory)
        self.codex_btn = Button(button_x, 220, 120, 40, "图鉴", self._on_codex)
        self.log_btn = Button(button_x, 280, 120, 40, "日志", self._on_log)

        self.buttons = [
            self.shop_btn, self.inventory_btn,
            self.codex_btn, self.log_btn
        ]

        # 创建技能进度条
        self.exp_bar = ProgressBar(
            button_x, 350, 200, 20,
            self.player.get_exp_for_next_level(),
            show_text=True
        )

        # 创建日志面板
        self.log_panel = LogPanel(200, 100, 600, 400)

    def _on_plot_click(self, cell: GridCell) -> None:
        """地块点击回调

        Args:
            cell: 被点击的网格单元
        """
        plot = self.player.get_plot(cell.cell_id)
        if not plot:
            return

        if not plot.is_unlocked:
            # 尝试解锁地块
            success, message = plot.unlock(
                self.player.farming_level,
                self.player.gold
            )
            if success:
                self.player.spend_gold(
                    self.plots_config.get("unlock_requirements", {})
                    .get(str(plot.plot_id), {})
                    .get("cost", 0)
                )
                cell.set_locked(False)
                logger.info(f"解锁地块 {plot.plot_id}")
            else:
                logger.info(f"无法解锁地块 {plot.plot_id}: {message}")
        elif plot.crop and plot.crop.current_stage.value == "harvestable":
            # 收获作物
            rewards = plot.harvest()
            if rewards:
                self.player.add_gold(rewards["gold"])
                self.player.add_farming_exp(rewards["exp"])
                plot.crop.add_mastery_exp(rewards["mastery_exp"])
                cell.set_text("")
                logger.info(f"收获作物，获得: {rewards}")

    def _on_plot_hover(self, cell: GridCell) -> None:
        """地块悬停回调

        Args:
            cell: 悬停的网格单元
        """
        plot = self.player.get_plot(cell.cell_id)
        if not plot:
            return

        # 构建提示信息
        title = f"地块 {plot.plot_id + 1}"
        lines = []

        if not plot.is_unlocked:
            req = self.plots_config.get("unlock_requirements", {})
            plot_req = req.get(str(plot.plot_id), {})
            lines.append(f"状态: 未解锁")
            lines.append(f"需要等级: {plot_req.get('level', '?')}")
            lines.append(f"需要金币: {plot_req.get('cost', '?')}")
        else:
            lines.append(f"等级: {plot.level}")
            lines.append(f"状态: {'已种植' if plot.crop else '空闲'}")
            if plot.crop:
                lines.append(f"作物: {plot.crop.name}")
                lines.append(f"阶段: {plot.crop.current_stage_name}")
                lines.append(f"进度: {int(plot.crop.progress_percentage * 100)}%")

        # 显示提示框
        mouse_pos = pygame.mouse.get_pos()
        self.tooltip.show(mouse_pos[0] + 20, mouse_pos[1], title, lines)

    def _on_shop(self) -> None:
        """商店按钮回调"""
        self.ui_manager.switch_screen("shop")

    def _on_inventory(self) -> None:
        """仓库按钮回调"""
        self.ui_manager.switch_screen("inventory")

    def _on_codex(self) -> None:
        """图鉴按钮回调"""
        self.ui_manager.switch_screen("codex")

    def _on_log(self) -> None:
        """日志按钮回调"""
        self.log_panel.toggle()

    def on_enter(self) -> None:
        """进入界面"""
        logger.info("进入主游戏界面")

    def on_exit(self) -> None:
        """退出界面"""
        logger.info("退出主游戏界面")

    def handle_event(self, event: pygame.event.Event) -> None:
        """处理事件

        Args:
            event: Pygame事件
        """
        # 处理日志面板事件
        if self.log_panel.handle_event(event):
            return

        # 处理按钮事件
        for button in self.buttons:
            button.handle_event(event)

        # 处理地块事件
        for cell in self.grid_cells:
            cell.handle_event(event)

        # 处理鼠标移动（更新提示框）
        if event.type == pygame.MOUSEMOTION:
            # 检查是否悬停在地块上
            hovered = False
            for cell in self.grid_cells:
                if cell.rect.collidepoint(event.pos):
                    hovered = True
                    break
            if not hovered:
                self.tooltip.hide()

    def update(self, delta_time: float) -> None:
        """更新界面

        Args:
            delta_time: 帧间隔时间
        """
        # 更新地块状态
        for plot in self.player.plots:
            plot.update(delta_time)

        # 更新网格显示
        for i, plot in enumerate(self.player.plots):
            if i < len(self.grid_cells):
                cell = self.grid_cells[i]
                cell.set_locked(not plot.is_unlocked)
                if plot.crop:
                    cell.set_text(plot.crop.display_name)
                else:
                    cell.set_text("")

        # 更新经验进度条
        self.exp_bar.set_max_value(self.player.get_exp_for_next_level())
        self.exp_bar.set_value(self.player.farming_exp)

    def render(self, surface: pygame.Surface) -> None:
        """渲染界面

        Args:
            surface: 渲染表面
        """
        # 绘制背景
        surface.fill((40, 30, 20))

        # 绘制标题
        title_text = self.title_font.render("放置农场", True, (255, 220, 100))
        surface.blit(title_text, (50, 30))

        # 绘制玩家信息
        info_lines = [
            f"金币: {self.player.gold}",
            f"种植等级: {self.player.farming_level}",
            f"经验: {self.player.farming_exp}/{self.player.get_exp_for_next_level()}"
        ]
        for i, line in enumerate(info_lines):
            text = self.font.render(line, True, (255, 255, 255))
            surface.blit(text, (600, 350 + i * 25))

        # 绘制地块网格
        for cell in self.grid_cells:
            cell.render(surface)

        # 绘制按钮
        for button in self.buttons:
            button.render(surface)

        # 绘制经验进度条
        self.exp_bar.render(surface)

        # 绘制提示框
        self.tooltip.render(surface)

        # 绘制日志面板
        self.log_panel.render(surface)
