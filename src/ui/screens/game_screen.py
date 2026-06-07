"""主游戏界面 - 游戏主界面"""

import logging
import pygame
from typing import TYPE_CHECKING, Optional, List

from src.ui.widgets.button import Button
from src.ui.widgets.progress_bar import ProgressBar
from src.ui.widgets.grid_cell import GridCell
from src.ui.widgets.tooltip import Tooltip
from src.ui.widgets.toast import Toast
from src.ui.components.log_panel import LogPanel
from src.models.player import Player
from src.models.plot import Plot
from src.models.crop import Crop, CropStage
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

        # 当前存档栏位（1/2/3 从存档加载进入，None 从新游戏进入）
        self.current_save_slot: Optional[int] = None

        # 加载配置
        self.game_config = config_loader.get_config("game")
        self.crops_config = config_loader.get_config("crops")
        self.plots_config = config_loader.get_config("plots")

        # 初始化地块
        self._init_plots()

        # UI元素
        self.grid_cells: List[GridCell] = []
        self.tooltip = Tooltip(250, 10)

        # 悬停跟踪
        self.hovered_cell: Optional[GridCell] = None

        # 种子下拉菜单状态
        self.seed_dropdown_visible = False
        self.seed_dropdown_items: list = []
        self.seed_dropdown_rect = pygame.Rect(0, 0, 0, 0)
        self.seed_dropdown_target_plot: int = -1  # -1 表示一键播种，>=0 表示指定地块

        # 地块操作下拉菜单状态
        self.plot_dropdown_visible = False
        self.plot_dropdown_items: list = []  # [{"label": str, "action": str}, ...]
        self.plot_dropdown_rect = pygame.Rect(0, 0, 0, 0)
        self.plot_dropdown_plot_id: int = -1

        # 退出确认弹窗状态
        self.quit_confirm_visible = False

        # 游戏说明弹窗状态
        self.help_visible = False

        # 浮动提示
        self.toast = Toast()

        # 字体
        from src.utils.font_manager import get_font
        self.font = get_font(18)
        self.title_font = get_font(22, bold=True)

        # 创建UI元素
        self._create_ui_elements()

        logger.info("主游戏界面初始化完成")

    def _init_plots(self) -> None:
        """初始化地块"""
        plots_config = self.game_config.get("plots", {})
        initial_count = plots_config.get("initial_count", 3)
        grid_rows = plots_config.get("grid_rows", 8)
        grid_cols = plots_config.get("grid_cols", 8)

        for i in range(grid_rows * grid_cols):
            row = i // grid_cols
            col = i % grid_cols
            plot = Plot(i, col, row, self.plots_config)
            if i < initial_count:
                plot.is_unlocked = True
            self.player.add_plot(plot)

    def _create_ui_elements(self) -> None:
        """创建UI元素"""
        plots_config = self.game_config.get("plots", {})
        cell_size = plots_config.get("cell_size", 50)
        self.grid_start_x = 50
        self.grid_start_y = 192

        # 计算农田右边缘（用于进度条和按钮定位）
        self.grid_right_edge = self.grid_start_x + 7 * (cell_size + 5) + cell_size  # x=640

        # 创建地块网格
        for plot in self.player.plots:
            x = self.grid_start_x + plot.x * (cell_size + 5)
            y = self.grid_start_y + plot.y * (cell_size + 5)
            cell = GridCell(x, y, cell_size, plot.plot_id)
            cell.set_locked(not plot.is_unlocked)
            if plot.crop:
                cell.set_text(plot.crop.display_name)
            cell.on_click = self._on_plot_click
            cell.on_hover = self._on_plot_hover
            self.grid_cells.append(cell)

        # 一键收获/播种按钮（农田上方）
        self.harvest_all_btn = Button(50, 145, 100, 30, "一键收获", self._on_harvest_all, font_size=18)
        self.plant_all_btn = Button(160, 145, 100, 30, "一键播种", self._on_plant_all, font_size=18)

        # 右侧功能按钮（居中于农田右边缘和屏幕右边缘之间）
        button_width = 120
        screen_width = self.game_config.get("ui", {}).get("window_width", 1024)
        button_x = (self.grid_right_edge + screen_width) // 2 - button_width // 2  # x=772
        self.shop_btn = Button(button_x, 175, button_width, 40, "商店", self._on_shop)
        self.inventory_btn = Button(button_x, 225, button_width, 40, "仓库", self._on_inventory)
        self.codex_btn = Button(button_x, 275, button_width, 40, "图鉴", self._on_codex)
        self.help_btn = Button(button_x, 325, button_width, 40, "游戏说明", self._on_help)
        self.log_btn = Button(button_x, 375, button_width, 40, "日志", self._on_log)
        self.save_btn = Button(button_x, 425, button_width, 40, "保存游戏", self._on_save)
        self.quit_btn = Button(button_x, 475, button_width, 40, "退出游戏", self._on_quit)

        self.buttons = [
            self.harvest_all_btn, self.plant_all_btn,
            self.shop_btn, self.inventory_btn,
            self.codex_btn, self.help_btn,
            self.log_btn, self.save_btn, self.quit_btn
        ]

        # 退出确认弹窗按钮
        self.quit_save_btn = Button(0, 0, 130, 40, "保存并退出", self._on_quit_save)
        self.quit_nosave_btn = Button(0, 0, 130, 40, "直接退出", self._on_quit_nosave)
        self.quit_cancel_btn = Button(0, 0, 100, 40, "取消", self._on_quit_cancel)

        # 创建经验进度条（等级信息下方，右端对齐农田右边缘）
        self.exp_bar = ProgressBar(
            50, 108, self.grid_right_edge - 50, 20,
            self.player.get_exp_for_next_level(),
            show_text=True
        )

        # 创建日志面板
        self.log_panel = LogPanel(200, 100, 600, 400)

    # ========== 收获/种植 ==========

    def _on_plot_click(self, cell: GridCell) -> None:
        """地块点击回调"""
        plot = self.player.get_plot(cell.cell_id)
        if not plot:
            return

        if not plot.is_unlocked:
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
                self._show_toast(message)
        else:
            # 已解锁地块，弹出操作菜单
            self._show_plot_dropdown(plot, cell)

    def _on_harvest_all(self) -> None:
        """一键收获"""
        count = 0
        total_gold = 0
        total_exp = 0
        # 按作物类型统计: {crop_id: {"name": str, "count": int, "mastery": int}}
        crop_stats: dict = {}

        for i, plot in enumerate(self.player.plots):
            if not plot.is_unlocked or not plot.crop:
                continue
            if plot.crop.current_stage != CropStage.HARVESTABLE:
                continue

            crop = plot.crop
            rewards = plot.harvest()
            if rewards:
                # 应用种植等级加成
                gold_bonus = self.player.get_gold_bonus()
                exp_bonus = self.player.get_exp_bonus()
                final_gold = int(rewards["gold"] * gold_bonus)
                final_exp = int(rewards["exp"] * exp_bonus)
                self.player.add_gold(final_gold)
                self.player.add_farming_exp(final_exp)
                self.player.add_mastery_exp(crop.crop_id, rewards["mastery_exp"])
                # 解锁作物图鉴（首次解锁时提示）
                was_unlocked = self.player.is_crop_unlocked(crop.crop_id)
                self.player.unlock_crop(crop.crop_id)
                if not was_unlocked:
                    self._show_toast(f"解锁新作物: {crop.name}")
                # 计算收获果实数量并添加到仓库
                fruit_qty = self.player.get_harvest_quantity(crop.crop_id)
                self.player.inventory.add_item(crop.crop_id, crop.name, "crop", fruit_qty)
                total_gold += final_gold
                total_exp += final_exp
                # 按作物类型累加数量和精通经验
                if crop.crop_id not in crop_stats:
                    crop_stats[crop.crop_id] = {"name": crop.name, "count": 0, "mastery": 0, "fruit_qty": 0}
                crop_stats[crop.crop_id]["count"] += 1
                crop_stats[crop.crop_id]["mastery"] += rewards["mastery_exp"]
                crop_stats[crop.crop_id]["fruit_qty"] += fruit_qty
                count += 1

                if i < len(self.grid_cells):
                    self.grid_cells[i].set_text("")

        if count > 0:
            game_logger.add_game_log(
                f"一键收获了 {count} 个作物，获得 {total_gold} 金币、{total_exp} 经验",
                "success"
            )
            # 构建作物明细和精通经验提示
            detail_parts = " ".join(
                f"{info['name']}x{info['count']}"
                for info in crop_stats.values()
            )
            fruit_parts = " ".join(
                f"{info['name']}果实+{info['fruit_qty']}"
                for info in crop_stats.values()
            )
            mastery_parts = " ".join(
                f"+{info['mastery']}{info['name']}精通"
                for info in crop_stats.values()
            )
            self._show_toast(f"收获 {count}个({detail_parts}): {fruit_parts} +{total_gold}金币 +{total_exp}经验 {mastery_parts}")
        else:
            game_logger.add_game_log("没有可收获的作物", "warning")
            self._show_toast("没有可收获的作物")

    def _on_plant_all(self) -> None:
        """一键播种"""
        seed_items = self.player.inventory.get_items_by_type("seed")

        if not seed_items:
            game_logger.add_game_log("仓库中暂无种子", "warning")
            self._show_toast("仓库中暂无种子")
            return

        if len(seed_items) == 1:
            # 只有一种种子，直接播种
            self._execute_plant(seed_items[0])
        else:
            # 多种种子，显示下拉菜单
            self.seed_dropdown_items = seed_items
            self.seed_dropdown_visible = True
            # 下拉菜单位置：按钮下方
            self.seed_dropdown_rect = pygame.Rect(160, 175, 200, len(seed_items) * 30 + 10)

    def _execute_plant(self, seed_item) -> None:
        """执行播种逻辑（一键播种或指定地块播种）"""
        self.seed_dropdown_visible = False

        # 指定地块播种
        if self.seed_dropdown_target_plot >= 0:
            plot = self.player.get_plot(self.seed_dropdown_target_plot)
            self.seed_dropdown_target_plot = -1
            if plot:
                self._execute_single_plant(plot, seed_item)
            return

        # 一键播种
        crop_id = seed_item.item_id.replace("seed_", "")
        crop_config = self.crops_config.get(crop_id)
        if not crop_config:
            return

        crop_level = crop_config["level"]
        empty_plots = self.player.get_empty_plots()
        planted_count = 0
        skipped_low_level = 0

        for plot in empty_plots:
            if plot.level < crop_level:
                skipped_low_level += 1
                continue
            if self.player.inventory.get_item_quantity(seed_item.item_id) <= 0:
                break
            crop = Crop(crop_id, crop_config)
            if plot.plant(crop):
                self.player.inventory.remove_item(seed_item.item_id, 1)
                planted_count += 1

        if planted_count > 0:
            # 解锁作物图鉴（首次解锁时提示）
            was_unlocked = self.player.is_crop_unlocked(crop_id)
            self.player.unlock_crop(crop_id)
            if not was_unlocked:
                self._show_toast(f"解锁新作物: {crop_config['display_name']}")
            game_logger.add_game_log(
                f"一键播种了 {crop_config['name']} x{planted_count}",
                "info"
            )
            self._show_toast(f"已播种: {crop_config['name']} x{planted_count}")
        elif not empty_plots:
            game_logger.add_game_log("没有可播种的空闲地块", "warning")
            self._show_toast("没有可播种的空闲地块")
        elif skipped_low_level > 0:
            msg = f"地块等级不足，需要等级 {crop_level}"
            game_logger.add_game_log(msg, "warning")
            self._show_toast(msg)
        else:
            game_logger.add_game_log("没有可播种的空闲地块", "warning")
            self._show_toast("没有可播种的空闲地块")

    # ========== 地块操作菜单 ==========

    def _show_plot_dropdown(self, plot, cell: GridCell) -> None:
        """显示地块操作下拉菜单

        Args:
            plot: 地块对象
            cell: 对应的网格单元
        """
        items = []
        # 可收获时显示"收获"选项
        if plot.crop and plot.crop.current_stage == CropStage.HARVESTABLE:
            items.append({"label": "收获", "action": "harvest"})
        # 未种植时显示"播种"选项
        elif not plot.crop:
            items.append({"label": "播种", "action": "plant"})
        # 升级选项（未满级时显示）
        upgrade_cost = plot.get_upgrade_cost()
        if upgrade_cost > 0:
            next_level = plot.level + 1
            items.append({"label": f"升级: Lv.{plot.level}→{next_level} ({upgrade_cost}金币)", "action": "upgrade"})

        if not items:
            return

        self.plot_dropdown_items = items
        self.plot_dropdown_plot_id = plot.plot_id
        item_height = 30
        menu_height = len(items) * item_height + 10
        # 计算菜单宽度：取单元格宽度和200px的较大值，确保文字不被截断
        menu_width = max(cell.rect.width, 200)
        self.plot_dropdown_rect = pygame.Rect(
            cell.rect.x, cell.rect.bottom + 2,
            menu_width, menu_height
        )
        self.plot_dropdown_visible = True

    def _execute_plot_action(self, action: str) -> None:
        """执行地块操作

        Args:
            action: 操作类型 "harvest"/"plant"/"upgrade"
        """
        self.plot_dropdown_visible = False
        plot_id = self.plot_dropdown_plot_id
        plot = self.player.get_plot(plot_id)
        if not plot:
            return

        if action == "harvest":
            self._execute_single_harvest(plot)
        elif action == "plant":
            self._show_plot_seed_dropdown(plot)
        elif action == "upgrade":
            self._execute_plot_upgrade(plot)

    def _execute_single_harvest(self, plot) -> None:
        """执行单个地块收获"""
        if not plot.crop or plot.crop.current_stage != CropStage.HARVESTABLE:
            return
        crop = plot.crop
        rewards = plot.harvest()
        if rewards:
            # 应用种植等级加成
            gold_bonus = self.player.get_gold_bonus()
            exp_bonus = self.player.get_exp_bonus()
            final_gold = int(rewards["gold"] * gold_bonus)
            final_exp = int(rewards["exp"] * exp_bonus)
            self.player.add_gold(final_gold)
            self.player.add_farming_exp(final_exp)
            self.player.add_mastery_exp(crop.crop_id, rewards["mastery_exp"])
            # 解锁作物图鉴（首次解锁时提示）
            was_unlocked = self.player.is_crop_unlocked(crop.crop_id)
            self.player.unlock_crop(crop.crop_id)
            if not was_unlocked:
                self._show_toast(f"解锁新作物: {crop.name}")
            # 计算收获果实数量并添加到仓库
            fruit_qty = self.player.get_harvest_quantity(crop.crop_id)
            self.player.inventory.add_item(crop.crop_id, crop.name, "crop", fruit_qty)
            # 更新对应的网格单元显示
            for i, p in enumerate(self.player.plots):
                if p.plot_id == plot.plot_id and i < len(self.grid_cells):
                    self.grid_cells[i].set_text("")
                    break
            logger.info(f"收获作物，获得: {rewards}")
            self._show_toast(f"收获 {crop.name}: 果实+{fruit_qty} +{final_gold}金 +{final_exp}经 +{rewards['mastery_exp']}精")

    def _show_plot_seed_dropdown(self, plot) -> None:
        """为指定地块显示种子选择菜单"""
        seed_items = self.player.inventory.get_items_by_type("seed")
        if not seed_items:
            self._show_toast("仓库中暂无种子")
            return

        if len(seed_items) == 1:
            self._execute_single_plant(plot, seed_items[0])
        else:
            # 复用种子下拉菜单，但绑定到指定地块
            self.seed_dropdown_items = seed_items
            self.seed_dropdown_visible = True
            # 记录目标地块
            self.seed_dropdown_target_plot = plot.plot_id
            # 菜单位置：地块下方
            cell_size = self.plots_config.get("cell_size", 80)
            x = self.grid_start_x + plot.x * (cell_size + 5)
            y = self.grid_start_y + plot.y * (cell_size + 5) + cell_size + 2
            self.seed_dropdown_rect = pygame.Rect(x, y, 200, len(seed_items) * 30 + 10)

    def _execute_single_plant(self, plot, seed_item) -> None:
        """在指定地块上播种"""
        crop_id = seed_item.item_id.replace("seed_", "")
        crop_config = self.crops_config.get(crop_id)
        if not crop_config:
            return
        crop_level = crop_config["level"]
        if plot.level < crop_level:
            self._show_toast(f"地块等级不足，需要等级 {crop_level}")
            return
        if self.player.inventory.get_item_quantity(seed_item.item_id) <= 0:
            self._show_toast("种子数量不足")
            return
        crop = Crop(crop_id, crop_config)
        if plot.plant(crop):
            self.player.inventory.remove_item(seed_item.item_id, 1)
            # 解锁作物图鉴（首次解锁时提示）
            was_unlocked = self.player.is_crop_unlocked(crop_id)
            self.player.unlock_crop(crop_id)
            if not was_unlocked:
                self._show_toast(f"解锁新作物: {crop.name}")
            # 更新对应的网格单元显示
            for i, p in enumerate(self.player.plots):
                if p.plot_id == plot.plot_id and i < len(self.grid_cells):
                    self.grid_cells[i].set_text(crop.display_name)
                    break
            self._show_toast(f"已播种: {crop.name}")
        self.seed_dropdown_visible = False

    def _execute_plot_upgrade(self, plot) -> None:
        """执行地块升级"""
        cost = plot.get_upgrade_cost()
        if cost <= 0:
            self._show_toast("地块已满级")
            return
        if self.player.gold < cost:
            self._show_toast(f"金币不足，需要 {cost}")
            return
        success, message = plot.upgrade(self.player.gold)
        if success:
            self.player.spend_gold(cost)
            self._show_toast(f"地块升级至 {plot.level} 级")
            game_logger.add_game_log(f"地块 {plot.plot_id + 1} 升级至 {plot.level} 级", "success")
        else:
            self._show_toast(message)

    # ========== 游戏说明 ==========

    def _on_help(self) -> None:
        """显示游戏说明"""
        self.help_visible = True

    # ========== 保存/退出 ==========

    def _on_save(self) -> None:
        """保存游戏"""
        if self.current_save_slot:
            # 已有存档栏位，直接保存到该栏位
            save_manager = self.ui_manager.game.save_manager
            success = save_manager.save_game(self.player, self.current_save_slot)
            if success:
                game_logger.add_game_log("游戏已保存", "success")
                self._show_toast("游戏已保存")
            else:
                game_logger.add_game_log("保存失败", "error")
                self._show_toast("保存失败")
        else:
            # 无存档栏位，弹出栏位选择界面
            self._show_save_slot_screen(after_save="none")

    def _on_quit(self) -> None:
        """退出游戏（弹出确认弹窗）"""
        self.quit_confirm_visible = True
        self._layout_quit_dialog()

    def _on_quit_save(self) -> None:
        """退出确认：保存并退出"""
        self.quit_confirm_visible = False
        if self.current_save_slot:
            # 已有存档栏位，直接保存后退出
            save_manager = self.ui_manager.game.save_manager
            save_manager.save_game(self.player, self.current_save_slot)
            game_logger.add_game_log("游戏已保存，退出中...", "info")
            self.ui_manager.game.running = False
        else:
            # 无存档栏位，弹出栏位选择界面，保存后再退出
            self._show_save_slot_screen(after_save="quit")

    def _on_quit_nosave(self) -> None:
        """退出确认：直接退出"""
        self.quit_confirm_visible = False
        self.ui_manager.game.running = False

    def _on_quit_cancel(self) -> None:
        """退出确认：取消"""
        self.quit_confirm_visible = False

    # ========== 导航 ==========

    def _show_save_slot_screen(self, after_save: str = "none") -> None:
        """弹出存档栏位选择界面

        Args:
            after_save: 保存后行为，"none" = 仅保存, "quit" = 保存后退出
        """
        save_slot_screen = self.ui_manager.screens.get("save_slot")
        save_slot_screen.set_mode("save", after_save=after_save)
        self.ui_manager.switch_screen("save_slot")

    def _on_shop(self) -> None:
        self.ui_manager.switch_screen("shop")

    def _on_inventory(self) -> None:
        self.ui_manager.switch_screen("inventory")

    def _on_codex(self) -> None:
        self.ui_manager.switch_screen("codex")

    def _on_log(self) -> None:
        self.log_panel.toggle()

    # ========== 浮动提示 ==========

    def _show_toast(self, message: str, duration: float = 3.0) -> None:
        """显示浮动提示

        Args:
            message: 提示内容
            duration: 显示时长（秒）
        """
        self.toast.show(message, duration)

    # ========== 属性卡片 ==========

    def _on_plot_hover(self, cell: GridCell) -> None:
        """地块悬停回调"""
        self.hovered_cell = cell
        self._update_tooltip_content()

    def _show_level_tooltip(self, mouse_pos: tuple) -> None:
        """显示种植等级加成提示框

        Args:
            mouse_pos: 鼠标位置
        """
        level = self.player.farming_level
        gold_bonus = self.player.get_gold_bonus()
        exp_bonus = self.player.get_exp_bonus()
        speed_bonus = self.player.get_growth_speed_bonus()

        title = f"种植等级 {level}"
        lines = [
            f"金币获取: +{int((gold_bonus - 1) * 100)}%",
            f"经验获取: +{int((exp_bonus - 1) * 100)}%",
            f"生长速度: +{int((speed_bonus - 1) * 100)}%",
        ]
        self.tooltip.clear_progress()
        self.tooltip.show(mouse_pos[0] + 20, mouse_pos[1], title, lines)

    def _update_tooltip_content(self) -> None:
        """更新提示框内容（供悬停回调和update复用）"""
        if self.hovered_cell is None:
            self.tooltip.hide()
            return

        plot = self.player.get_plot(self.hovered_cell.cell_id)
        if not plot:
            self.tooltip.hide()
            return

        title = f"地块 {plot.plot_id + 1}"
        lines = []

        if not plot.is_unlocked:
            req = self.plots_config.get("unlock_requirements", {})
            plot_req = req.get(str(plot.plot_id), {})
            lines.append("状态: 未解锁")
            lines.append(f"需要等级: {plot_req.get('level', '?')}")
            lines.append(f"需要金币: {plot_req.get('cost', '?')}")
            self.tooltip.clear_progress()
        else:
            lines.append(f"等级: {plot.level}")
            lines.append(f"状态: {'已种植' if plot.crop else '空闲'}")
            if plot.crop:
                crop = plot.crop
                lines.append(f"作物: {crop.name}")
                lines.append(f"阶段: {crop.current_stage_name}")

                # 计算总时长和剩余时间
                total_duration = sum(
                    stage["duration"] for stage in crop.growth_stages.values()
                )
                remaining = max(0, total_duration - crop.total_grown_time)

                # 计算阶段刻度（每个阶段结束位置作为刻度）
                ticks = []
                cumulative = 0.0
                for stage_key in ["sprout", "growing", "mature"]:
                    if stage_key in crop.growth_stages:
                        cumulative += crop.growth_stages[stage_key]["duration"]
                        pos = cumulative / total_duration if total_duration > 0 else 1.0
                        label = crop.growth_stages[stage_key].get("name", stage_key)
                        ticks.append((pos, label))

                if crop.current_stage == CropStage.HARVESTABLE:
                    # 可收获：金色进度条，底部显示"可以收获！"
                    lines.append(f"总生长时间: {int(total_duration)}秒")
                    self.tooltip.set_progress(
                        1.0, ticks,
                        bar_color=Tooltip.COLOR_BAR_HARVESTABLE,
                        bottom_text="可以收获！"
                    )
                else:
                    lines.append(f"进度: {int(crop.total_progress * 100)}%")
                    lines.append(f"剩余时间: {int(remaining)}秒")
                    self.tooltip.set_progress(crop.total_progress, ticks)
            else:
                self.tooltip.clear_progress()

        # 跟随鼠标更新位置
        mouse_pos = pygame.mouse.get_pos()
        self.tooltip.show(mouse_pos[0] + 20, mouse_pos[1], title, lines)

    # ========== 生命周期 ==========

    def on_enter(self) -> None:
        logger.info("进入主游戏界面")

    def on_exit(self) -> None:
        logger.info("退出主游戏界面")

    def handle_event(self, event: pygame.event.Event) -> None:
        """处理事件"""
        # 游戏说明弹窗事件优先处理
        if self.help_visible:
            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                self.help_visible = False
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if hasattr(self, 'help_close_btn_rect') and self.help_close_btn_rect.collidepoint(event.pos):
                    self.help_visible = False
            return

        # 退出确认弹窗事件优先处理
        if self.quit_confirm_visible:
            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                self.quit_confirm_visible = False
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                # 检查X按钮点击
                if hasattr(self, 'quit_close_btn_rect') and self.quit_close_btn_rect.collidepoint(event.pos):
                    self.quit_confirm_visible = False
            # 处理所有鼠标事件（包括MOUSEBUTTONDOWN和MOUSEBUTTONUP）
            if event.type in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP, pygame.MOUSEMOTION):
                self.quit_save_btn.handle_event(event)
                self.quit_nosave_btn.handle_event(event)
                self.quit_cancel_btn.handle_event(event)
            return

        # 地块操作下拉菜单事件优先处理
        if self.plot_dropdown_visible:
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if self.plot_dropdown_rect.collidepoint(event.pos):
                    rel_y = event.pos[1] - self.plot_dropdown_rect.y - 5
                    idx = rel_y // 30
                    if 0 <= idx < len(self.plot_dropdown_items):
                        self._execute_plot_action(self.plot_dropdown_items[idx]["action"])
                    return
                else:
                    self.plot_dropdown_visible = False
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                self.plot_dropdown_visible = False
            return

        # 种子下拉菜单事件优先处理
        if self.seed_dropdown_visible:
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if self.seed_dropdown_rect.collidepoint(event.pos):
                    # 点击了下拉菜单项
                    rel_y = event.pos[1] - self.seed_dropdown_rect.y - 5
                    idx = rel_y // 30
                    if 0 <= idx < len(self.seed_dropdown_items):
                        self._execute_plant(self.seed_dropdown_items[idx])
                    return
                else:
                    # 点击外部关闭
                    self.seed_dropdown_visible = False
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                self.seed_dropdown_visible = False
            return

        # 处理日志面板事件
        if self.log_panel.handle_event(event):
            return

        # 处理按钮事件
        for button in self.buttons:
            button.handle_event(event)

        # 处理地块事件
        for cell in self.grid_cells:
            cell.handle_event(event)

        # 鼠标移出地块时清除悬停
        if event.type == pygame.MOUSEMOTION:
            # 检查是否悬停在种植等级区域
            level_rect = pygame.Rect(50, 84, self.grid_right_edge - 50, 44)
            if level_rect.collidepoint(event.pos):
                self.hovered_cell = None
                self._show_level_tooltip(event.pos)
            else:
                hovered = False
                for cell in self.grid_cells:
                    if cell.rect.collidepoint(event.pos):
                        hovered = True
                        break
                if not hovered:
                    self.hovered_cell = None
                    self.tooltip.hide()

    def update(self, delta_time: float) -> None:
        """更新界面"""
        # 更新地块状态（应用种植等级生长速度加成）
        growth_speed_bonus = self.player.get_growth_speed_bonus()
        for plot in self.player.plots:
            plot.update(delta_time, growth_speed_bonus)

        # 更新网格显示
        for i, plot in enumerate(self.player.plots):
            if i < len(self.grid_cells):
                cell = self.grid_cells[i]
                cell.set_locked(not plot.is_unlocked)
                cell.set_level(plot.level if plot.is_unlocked else 0)
                if plot.crop:
                    cell.set_text(plot.crop.display_name)
                    cell.set_crop_stage(plot.crop.current_stage.value)
                else:
                    cell.set_text("")
                    cell.set_crop_stage(None)

        # 更新经验进度条
        self.exp_bar.set_max_value(self.player.get_exp_for_next_level())
        self.exp_bar.set_value(self.player.farming_exp)

        # 实时更新悬停地块的属性卡片
        if self.hovered_cell is not None:
            self._update_tooltip_content()

        # 更新浮动提示
        self.toast.update(delta_time)

    def render(self, surface: pygame.Surface) -> None:
        """渲染界面"""
        surface.fill((40, 30, 20))

        # 绘制标题
        title_text = self.title_font.render("放置农场", True, (255, 220, 100))
        surface.blit(title_text, (50, 30))

        # 绘制金币信息（进度条上方）
        gold_text = f"金币: {self.player.gold}"
        gold_surface = self.font.render(gold_text, True, (255, 220, 100))
        surface.blit(gold_surface, (50, 58))

        # 绘制种植等级和经验（金币下方，左对齐）
        level_exp_text = f"种植等级: {self.player.farming_level}  经验: {self.player.farming_exp}/{self.player.get_exp_for_next_level()}"
        text_surface = self.font.render(level_exp_text, True, (255, 255, 255))
        surface.blit(text_surface, (50, 84))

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

        # 绘制退出确认弹窗
        if self.quit_confirm_visible:
            self._render_quit_dialog(surface)

        # 绘制游戏说明弹窗
        if self.help_visible:
            self._render_help_dialog(surface)

        # 绘制地块操作下拉菜单
        if self.plot_dropdown_visible:
            self._render_plot_dropdown(surface)

        # 绘制种子下拉菜单
        if self.seed_dropdown_visible:
            self._render_seed_dropdown(surface)

        # 绘制日志面板
        self.log_panel.render(surface)

        # 绘制浮动提示
        self.toast.render(surface)

    def _render_plot_dropdown(self, surface: pygame.Surface) -> None:
        """渲染地块操作下拉菜单"""
        dropdown_surface = pygame.Surface(
            (self.plot_dropdown_rect.width, self.plot_dropdown_rect.height),
            pygame.SRCALPHA
        )
        dropdown_surface.fill((50, 50, 50, 230))

        mouse_pos = pygame.mouse.get_pos()
        for i, item in enumerate(self.plot_dropdown_items):
            y = 5 + i * 30
            item_rect = pygame.Rect(
                self.plot_dropdown_rect.x,
                self.plot_dropdown_rect.y + y,
                self.plot_dropdown_rect.width, 30
            )
            if item_rect.collidepoint(mouse_pos):
                pygame.draw.rect(dropdown_surface, (80, 80, 80, 200), (0, y, self.plot_dropdown_rect.width, 30))
            text = self.font.render(item["label"], True, (255, 255, 255))
            dropdown_surface.blit(text, (10, y + 6))

        pygame.draw.rect(dropdown_surface, (150, 150, 150), dropdown_surface.get_rect(), 1)
        surface.blit(dropdown_surface, self.plot_dropdown_rect)

    def _render_seed_dropdown(self, surface: pygame.Surface) -> None:
        """渲染种子选择下拉菜单"""
        # 半透明背景
        dropdown_surface = pygame.Surface(
            (self.seed_dropdown_rect.width, self.seed_dropdown_rect.height),
            pygame.SRCALPHA
        )
        dropdown_surface.fill((50, 50, 50, 230))

        for i, item in enumerate(self.seed_dropdown_items):
            y = 5 + i * 30
            # 悬停高亮
            mouse_pos = pygame.mouse.get_pos()
            item_rect = pygame.Rect(
                self.seed_dropdown_rect.x,
                self.seed_dropdown_rect.y + y,
                self.seed_dropdown_rect.width, 30
            )
            if item_rect.collidepoint(mouse_pos):
                pygame.draw.rect(dropdown_surface, (80, 80, 80, 200), (0, y, self.seed_dropdown_rect.width, 30))

            # 文字（显示完整种子名称）
            text = self.font.render(f"{item.name} × {item.quantity}", True, (255, 255, 255))
            dropdown_surface.blit(text, (10, y + 6))

        # 边框
        pygame.draw.rect(
            dropdown_surface, (150, 150, 150),
            dropdown_surface.get_rect(), 1
        )

        surface.blit(dropdown_surface, self.seed_dropdown_rect)

    def _layout_quit_dialog(self) -> None:
        """计算退出确认弹窗的按钮位置"""
        screen_w, screen_h = 1024, 952
        dialog_w, dialog_h = 480, 180
        dialog_x = (screen_w - dialog_w) // 2
        dialog_y = (screen_h - dialog_h) // 2

        btn_y = 110
        self.quit_save_btn.rect.centerx = dialog_x + dialog_w // 2 - 160
        self.quit_save_btn.rect.y = dialog_y + btn_y
        self.quit_nosave_btn.rect.centerx = dialog_x + dialog_w // 2
        self.quit_nosave_btn.rect.y = dialog_y + btn_y
        self.quit_cancel_btn.rect.centerx = dialog_x + dialog_w // 2 + 160
        self.quit_cancel_btn.rect.y = dialog_y + btn_y

    def _render_quit_dialog(self, surface: pygame.Surface) -> None:
        """渲染退出确认弹窗"""
        screen_w, screen_h = surface.get_size()

        # 半透明遮罩
        overlay = pygame.Surface((screen_w, screen_h), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 150))
        surface.blit(overlay, (0, 0))

        # 对话框
        dialog_w, dialog_h = 480, 180
        dialog_x = (screen_w - dialog_w) // 2
        dialog_y = (screen_h - dialog_h) // 2

        dialog = pygame.Surface((dialog_w, dialog_h), pygame.SRCALPHA)
        dialog.fill((50, 50, 50, 240))

        # 提示文字
        msg_text = self.font.render("是否保存游戏？", True, (255, 255, 255))
        msg_rect = msg_text.get_rect(centerx=dialog_w // 2, y=40)
        dialog.blit(msg_text, msg_rect)

        # 右上角X按钮
        close_btn_size = 30
        close_btn_x = dialog_w - close_btn_size - 10
        close_btn_y = 10
        close_btn_rect = pygame.Rect(close_btn_x, close_btn_y, close_btn_size, close_btn_size)
        pygame.draw.rect(dialog, (200, 50, 50), close_btn_rect)
        pygame.draw.rect(dialog, (255, 255, 255), close_btn_rect, 1)
        x_text = self.font.render("X", True, (255, 255, 255))
        x_rect = x_text.get_rect(center=close_btn_rect.center)
        dialog.blit(x_text, x_rect)

        # 保存X按钮的屏幕坐标用于点击检测
        self.quit_close_btn_rect = pygame.Rect(
            dialog_x + close_btn_x,
            dialog_y + close_btn_y,
            close_btn_size,
            close_btn_size
        )

        # 边框
        pygame.draw.rect(dialog, (200, 200, 200), dialog.get_rect(), 1)
        surface.blit(dialog, (dialog_x, dialog_y))

        # 绘制按钮
        self.quit_save_btn.render(surface)
        self.quit_nosave_btn.render(surface)
        self.quit_cancel_btn.render(surface)

    def _render_help_dialog(self, surface: pygame.Surface) -> None:
        """渲染游戏说明弹窗"""
        screen_w, screen_h = surface.get_size()

        # 半透明遮罩
        overlay = pygame.Surface((screen_w, screen_h), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 150))
        surface.blit(overlay, (0, 0))

        # 对话框
        dialog_w, dialog_h = 600, 500
        dialog_x = (screen_w - dialog_w) // 2
        dialog_y = (screen_h - dialog_h) // 2

        dialog = pygame.Surface((dialog_w, dialog_h), pygame.SRCALPHA)
        dialog.fill((50, 50, 50, 240))

        # 标题
        title_text = self.title_font.render("游戏说明", True, (255, 220, 100))
        title_rect = title_text.get_rect(centerx=dialog_w // 2, y=20)
        dialog.blit(title_text, title_rect)

        # 右上角X按钮
        close_btn_size = 30
        close_btn_x = dialog_w - close_btn_size - 10
        close_btn_y = 10
        close_btn_rect = pygame.Rect(close_btn_x, close_btn_y, close_btn_size, close_btn_size)
        pygame.draw.rect(dialog, (200, 50, 50), close_btn_rect)
        pygame.draw.rect(dialog, (255, 255, 255), close_btn_rect, 1)
        x_text = self.font.render("X", True, (255, 255, 255))
        x_rect = x_text.get_rect(center=close_btn_rect.center)
        dialog.blit(x_text, x_rect)

        # 保存X按钮的屏幕坐标用于点击检测
        self.help_close_btn_rect = pygame.Rect(
            dialog_x + close_btn_x,
            dialog_y + close_btn_y,
            close_btn_size,
            close_btn_size
        )

        # 说明内容
        help_lines = [
            "欢迎来到放置农场！",
            "",
            "基本操作：",
            "> 点击已解锁地块：打开操作菜单（种植/收获）",
            "> 点击未解锁地块：解锁新地块",
            "> 一键播种：自动为所有空地种植",
            "> 一键收获：自动收获所有成熟作物",
            "",
            "游戏系统：",
            "> 种植系统：种植作物获得金币和经验",
            "> 作物精通：重复种植提升精通等级，增加产量",
            "> 地块升级：提升地块等级，加速作物生长",
            "> 商店：购买新作物种子",
            "> 仓库：存储和出售收获的果实",
            "> 图鉴：查看已解锁的作物信息",
            "",
            "小提示：",
            "> 游戏每60秒自动保存",
            "> 种植等级越高，金币和经验加成越多",
        ]

        y_offset = 60
        for line in help_lines:
            if line == "":
                y_offset += 10
                continue
            text_surface = self.font.render(line, True, (255, 255, 255))
            dialog.blit(text_surface, (30, y_offset))
            y_offset += 25

        # 边框
        pygame.draw.rect(dialog, (200, 200, 200), dialog.get_rect(), 1)
        surface.blit(dialog, (dialog_x, dialog_y))
