"""存档选择界面 - 选择存档栏位进行保存或加载"""

import logging
import pygame
from typing import TYPE_CHECKING, Optional, List, Dict, Any

from src.ui.widgets.button import Button
from src.ui.widgets.toast import Toast
from src.utils.config_loader import config_loader
from src.utils.logger import game_logger

if TYPE_CHECKING:
    from src.ui.ui_manager import UIManager

logger = logging.getLogger(__name__)


class SaveSlotScreen:
    """存档选择界面，支持加载和保存两种模式"""

    # 颜色配置
    COLOR_BG = (40, 30, 20)
    COLOR_SLOT_HAS_SAVE = (60, 80, 60)
    COLOR_SLOT_HAS_SAVE_HOVER = (80, 100, 80)
    COLOR_SLOT_EMPTY = (50, 50, 50)
    COLOR_SLOT_EMPTY_HOVER = (70, 70, 70)
    COLOR_SLOT_BORDER = (150, 150, 150)
    COLOR_CONFIRM_BG = (50, 50, 50, 240)
    COLOR_CONFIRM_BORDER = (200, 200, 200)

    NUM_SLOTS = 3

    def __init__(self, ui_manager: 'UIManager'):
        self.ui_manager = ui_manager

        # 字体
        from src.utils.font_manager import get_font
        self.title_font = get_font(30, bold=True)
        self.font = get_font(18)
        self.small_font = get_font(16)

        # 模式："load" 或 "save"
        self.mode = "load"
        self.after_save = "none"  # "none" 或 "quit"

        # 存档栏位数据
        self.slot_infos: List[Optional[Dict[str, Any]]] = [None] * self.NUM_SLOTS

        # 栏位卡片布局（垂直排列）
        self.slot_width = 860
        self.slot_height = 200
        self.slot_gap = 40
        self.slot_start_x = (1024 - self.slot_width) // 2
        # 3个栏位 + 2个间距，整体垂直居中
        total_slots_height = self.NUM_SLOTS * self.slot_height + (self.NUM_SLOTS - 1) * self.slot_gap
        self.slot_start_y = (952 - total_slots_height) // 2

        # 悬停栏位
        self.hovered_slot = -1

        # 选中栏位（仅 load 模式使用）
        self.selected_slot = -1

        # 操作按钮（覆盖在栏位卡片内部右侧，竖排居中）
        btn_w, btn_h = 150, 40
        self.load_btn = Button(0, 0, btn_w, btn_h, "载入存档", self._on_load_click)
        self.delete_btn = Button(0, 0, btn_w, btn_h, "删除存档", self._on_delete_click)
        # 删除按钮文字设为红色
        self.delete_btn.COLOR_TEXT = (220, 60, 60)

        # 确认覆盖弹窗（保存模式）
        self.confirm_visible = False
        self.confirm_slot = -1

        # 删除确认弹窗
        self.delete_confirm_visible = False
        self.delete_confirm_slot = -1

        # 返回按钮
        self.back_btn = Button(874, 20, 100, 40, "返回", self._on_back)

        # 确认弹窗按钮
        self.confirm_yes_btn = Button(0, 0, 120, 40, "确认", self._on_confirm_yes)
        self.confirm_no_btn = Button(0, 0, 120, 40, "取消", self._on_confirm_no)

        # 删除确认弹窗按钮
        self.delete_yes_btn = Button(0, 0, 130, 40, "确认删除", self._on_delete_confirm_yes)
        self.delete_yes_btn.COLOR_TEXT = (220, 60, 60)
        self.delete_no_btn = Button(0, 0, 130, 40, "取消", self._on_delete_confirm_no)

        # 浮动提示
        self.toast = Toast()

        logger.info("存档选择界面初始化完成")

    def set_mode(self, mode: str, after_save: str = "none") -> None:
        """设置界面模式

        Args:
            mode: "load" 或 "save"
            after_save: 保存后行为，"none" 或 "quit"
        """
        self.mode = mode
        self.after_save = after_save
        self.confirm_visible = False
        self.delete_confirm_visible = False
        self.selected_slot = -1
        self._refresh_slot_infos()

    def _refresh_slot_infos(self) -> None:
        """刷新存档栏位信息"""
        save_manager = self.ui_manager.game.save_manager
        for i in range(self.NUM_SLOTS):
            self.slot_infos[i] = save_manager.get_save_info(i + 1)

    def _get_slot_rect(self, slot_index: int) -> pygame.Rect:
        """获取栏位卡片矩形"""
        y = self.slot_start_y + slot_index * (self.slot_height + self.slot_gap)
        return pygame.Rect(self.slot_start_x, y, self.slot_width, self.slot_height)

    def _on_back(self) -> None:
        """返回按钮回调"""
        if self.mode == "load":
            self.ui_manager.switch_screen("welcome")
        else:
            # 保存模式下返回，回到游戏界面
            self.ui_manager.switch_screen("game")

    def _on_confirm_yes(self) -> None:
        """确认覆盖"""
        if self.confirm_slot >= 0:
            self._execute_save(self.confirm_slot + 1)
        self.confirm_visible = False

    def _on_confirm_no(self) -> None:
        """取消覆盖"""
        self.confirm_visible = False

    def _on_load_click(self) -> None:
        """载入存档按钮回调"""
        if self.selected_slot >= 0:
            self._execute_load(self.selected_slot + 1)

    def _on_delete_click(self) -> None:
        """删除存档按钮回调 — 弹出确认弹窗"""
        if self.selected_slot >= 0:
            self.delete_confirm_visible = True
            self.delete_confirm_slot = self.selected_slot

    def _on_delete_confirm_yes(self) -> None:
        """确认删除"""
        if self.delete_confirm_slot >= 0:
            self._execute_delete(self.delete_confirm_slot + 1)
        self.delete_confirm_visible = False
        self._reset_action_btns()

    def _on_delete_confirm_no(self) -> None:
        """取消删除"""
        self.delete_confirm_visible = False
        self._reset_action_btns()

    def _reset_action_btns(self) -> None:
        """重置操作按钮的交互状态，防止状态残留"""
        for btn in (self.load_btn, self.delete_btn):
            btn.pressed = False
            btn.hovered = False

    def _is_click_on_action_btns(self, pos: tuple) -> bool:
        """判断点击位置是否在操作按钮区域内"""
        return self.load_btn.rect.collidepoint(pos) or self.delete_btn.rect.collidepoint(pos)

    def _execute_save(self, slot: int) -> None:
        """执行保存到指定栏位

        Args:
            slot: 栏位编号（1-based）
        """
        game_screen = self.ui_manager.screens.get("game")
        if not game_screen:
            return

        save_manager = self.ui_manager.game.save_manager
        success = save_manager.save_game(game_screen.player, slot)

        if success:
            game_screen.current_save_slot = slot
            game_logger.add_game_log(f"游戏已保存到栏位 {slot}", "success")
            self.toast.show(f"已保存到栏位 {slot}")

            # 刷新栏位信息
            self._refresh_slot_infos()

            # 保存后退出
            if self.after_save == "quit":
                self.ui_manager.game.running = False
        else:
            game_logger.add_game_log("保存失败", "error")
            self.toast.show("保存失败")

    def _execute_load(self, slot: int) -> None:
        """从指定栏位加载存档

        Args:
            slot: 栏位编号（1-based）
        """
        save_manager = self.ui_manager.game.save_manager
        player = save_manager.load_game(slot)

        if player:
            game_screen = self.ui_manager.screens.get("game")
            if game_screen:
                game_screen.player = player
                game_screen.current_save_slot = slot
            self.ui_manager.switch_screen("game")
            game_logger.add_game_log(f"已加载栏位 {slot} 的存档", "info")
        else:
            self.toast.show("加载存档失败")

    def _execute_delete(self, slot: int) -> None:
        """删除指定栏位的存档

        Args:
            slot: 栏位编号（1-based）
        """
        save_manager = self.ui_manager.game.save_manager
        success = save_manager.delete_save(slot)

        if success:
            self.toast.show(f"栏位 {slot} 的存档已删除")
            game_logger.add_game_log(f"已删除栏位 {slot} 的存档", "info")
            self._refresh_slot_infos()
            self.selected_slot = -1
        else:
            self.toast.show("删除存档失败")

    def on_enter(self) -> None:
        self._refresh_slot_infos()
        self.selected_slot = -1
        logger.info(f"进入存档选择界面 (模式: {self.mode})")

    def on_exit(self) -> None:
        logger.info("退出存档选择界面")

    def handle_event(self, event: pygame.event.Event) -> None:
        # 删除确认弹窗事件优先
        if self.delete_confirm_visible:
            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                self.delete_confirm_visible = False
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if hasattr(self, 'delete_close_btn_rect') and self.delete_close_btn_rect.collidepoint(event.pos):
                    self.delete_confirm_visible = False
            # 强制更新按钮悬停状态，再传递所有鼠标事件
            if event.type in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP, pygame.MOUSEMOTION):
                self.delete_yes_btn.hovered = self.delete_yes_btn.rect.collidepoint(event.pos)
                self.delete_no_btn.hovered = self.delete_no_btn.rect.collidepoint(event.pos)
            self.delete_yes_btn.handle_event(event)
            self.delete_no_btn.handle_event(event)
            return

        # 覆盖确认弹窗事件
        if self.confirm_visible:
            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                self.confirm_visible = False
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if hasattr(self, 'confirm_close_btn_rect') and self.confirm_close_btn_rect.collidepoint(event.pos):
                    self.confirm_visible = False
            if event.type in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP, pygame.MOUSEMOTION):
                self.confirm_yes_btn.hovered = self.confirm_yes_btn.rect.collidepoint(event.pos)
                self.confirm_no_btn.hovered = self.confirm_no_btn.rect.collidepoint(event.pos)
            self.confirm_yes_btn.handle_event(event)
            self.confirm_no_btn.handle_event(event)
            return

        self.back_btn.handle_event(event)

        # load 模式下操作按钮事件
        if self.mode == "load" and self.selected_slot >= 0:
            # 先强制更新按钮悬停状态，防止因缺少 MOUSEMOTION 而状态过期
            if event.type in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP, pygame.MOUSEMOTION):
                self.load_btn.hovered = self.load_btn.rect.collidepoint(event.pos)
                self.delete_btn.hovered = self.delete_btn.rect.collidepoint(event.pos)
            if self.load_btn.handle_event(event) or self.delete_btn.handle_event(event):
                return

        # 栏位点击（如果点击位置在操作按钮区域内则跳过，交给按钮处理）
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.mode == "load" and self.selected_slot >= 0:
                if self._is_click_on_action_btns(event.pos):
                    return
            for i in range(self.NUM_SLOTS):
                rect = self._get_slot_rect(i)
                if rect.collidepoint(event.pos):
                    self._on_slot_click(i)
                    return
            # 点击非栏位区域，取消选中
            if self.mode == "load":
                self.selected_slot = -1
                self._reset_action_btns()
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for i in range(self.NUM_SLOTS):
                rect = self._get_slot_rect(i)
                if rect.collidepoint(event.pos):
                    self._on_slot_click(i)
                    return
            # 点击非栏位区域，取消选中
            if self.mode == "load":
                self.selected_slot = -1
                self._reset_action_btns()

        # 悬停检测
        if event.type == pygame.MOUSEMOTION:
            self.hovered_slot = -1
            for i in range(self.NUM_SLOTS):
                if self._get_slot_rect(i).collidepoint(event.pos):
                    self.hovered_slot = i
                    break

    def _on_slot_click(self, slot_index: int) -> None:
        """栏位点击处理

        Args:
            slot_index: 栏位索引（0-based）
        """
        slot_num = slot_index + 1
        has_save = self.slot_infos[slot_index] is not None

        if self.mode == "load":
            if has_save:
                # 切换选中状态
                self.selected_slot = slot_index if self.selected_slot != slot_index else -1
            else:
                self.toast.show("该栏位无存档")
                self.selected_slot = -1
            self._reset_action_btns()
        else:
            # 保存模式
            if has_save:
                # 弹出确认覆盖弹窗
                self.confirm_visible = True
                self.confirm_slot = slot_index
            else:
                self._execute_save(slot_num)

    def update(self, delta_time: float) -> None:
        self.toast.update(delta_time)

    def render(self, surface: pygame.Surface) -> None:
        surface.fill(self.COLOR_BG)

        # 标题
        title = "载入游戏" if self.mode == "load" else "选择保存位置"
        title_text = self.title_font.render(title, True, (255, 220, 100))
        title_rect = title_text.get_rect(centerx=surface.get_width() // 2, y=30)
        surface.blit(title_text, title_rect)

        # 绘制栏位卡片
        for i in range(self.NUM_SLOTS):
            self._render_slot_card(surface, i)

        # load 模式下绘制选中栏位的操作按钮
        if self.mode == "load" and self.selected_slot >= 0:
            self._render_action_buttons(surface)

        # 返回按钮
        self.back_btn.render(surface)

        # 确认覆盖弹窗
        if self.confirm_visible:
            self._render_confirm_dialog(surface)

        # 删除确认弹窗
        if self.delete_confirm_visible:
            self._render_delete_confirm_dialog(surface)

        # 浮动提示
        self.toast.render(surface)

    def _render_slot_card(self, surface: pygame.Surface, index: int) -> None:
        """渲染栏位卡片"""
        rect = self._get_slot_rect(index)
        info = self.slot_infos[index]
        is_hovered = self.hovered_slot == index
        has_save = info is not None

        # 选择颜色
        is_selected = self.selected_slot == index
        if is_selected:
            bg_color = (80, 120, 80)
        elif has_save:
            bg_color = self.COLOR_SLOT_HAS_SAVE_HOVER if is_hovered else self.COLOR_SLOT_HAS_SAVE
        else:
            bg_color = self.COLOR_SLOT_EMPTY_HOVER if is_hovered else self.COLOR_SLOT_EMPTY

        # 绘制背景
        pygame.draw.rect(surface, bg_color, rect)
        border_color = (100, 200, 100) if is_selected else self.COLOR_SLOT_BORDER
        border_width = 2 if is_selected else 1
        pygame.draw.rect(surface, border_color, rect, border_width)

        # 栏位标题
        slot_title = self.font.render(f"栏位 {index + 1}", True, (255, 255, 255))
        title_rect = slot_title.get_rect(centerx=rect.centerx, y=rect.y + 15)
        surface.blit(slot_title, title_rect)

        if has_save:
            # 时间戳
            timestamp = info.get("timestamp", "")
            if timestamp:
                # 只取日期和时间部分
                try:
                    ts = timestamp[:19].replace("T", " ")
                except Exception:
                    ts = timestamp
                ts_text = self.small_font.render(ts, True, (200, 200, 200))
                ts_rect = ts_text.get_rect(centerx=rect.centerx, y=rect.y + 55)
                surface.blit(ts_text, ts_rect)

            # 金币
            gold = info.get("player_gold", 0)
            gold_text = self.small_font.render(f"金币: {gold}", True, (255, 220, 100))
            gold_rect = gold_text.get_rect(centerx=rect.centerx, y=rect.y + 85)
            surface.blit(gold_text, gold_rect)

            # 等级
            level = info.get("player_level", 1)
            level_text = self.small_font.render(f"种植等级: {level}", True, (200, 200, 200))
            level_rect = level_text.get_rect(centerx=rect.centerx, y=rect.y + 115)
            surface.blit(level_text, level_rect)
        else:
            # 无存档提示
            empty_text = self.font.render("无存档", True, (150, 150, 150))
            empty_rect = empty_text.get_rect(center=rect.center)
            surface.blit(empty_text, empty_rect)

    def _render_action_buttons(self, surface: pygame.Surface) -> None:
        """渲染选中栏位的操作按钮（覆盖在卡片内部右侧）"""
        rect = self._get_slot_rect(self.selected_slot)
        btn_w, btn_h = 150, 40
        btn_x = rect.right - btn_w - 15
        total_btn_height = btn_h * 2 + 10
        btn_start_y = rect.centery - total_btn_height // 2

        # 按钮区域半透明背景
        area_rect = pygame.Rect(btn_x - 5, btn_start_y - 5, btn_w + 10, total_btn_height + 10)
        area_bg = pygame.Surface((area_rect.w, area_rect.h), pygame.SRCALPHA)
        area_bg.fill((0, 0, 0, 100))
        surface.blit(area_bg, area_rect.topleft)

        # 更新按钮位置
        self.load_btn.rect.x = btn_x
        self.load_btn.rect.y = btn_start_y
        self.delete_btn.rect.x = btn_x
        self.delete_btn.rect.y = btn_start_y + btn_h + 10

        self.load_btn.render(surface)
        self.delete_btn.render(surface)

    def _render_delete_confirm_dialog(self, surface: pygame.Surface) -> None:
        """渲染删除确认弹窗"""
        screen_w, screen_h = surface.get_size()

        # 半透明遮罩
        overlay = pygame.Surface((screen_w, screen_h), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 180))
        surface.blit(overlay, (0, 0))

        # 对话框
        dialog_w, dialog_h = 500, 220
        dialog_x = (screen_w - dialog_w) // 2
        dialog_y = (screen_h - dialog_h) // 2

        dialog = pygame.Surface((dialog_w, dialog_h), pygame.SRCALPHA)
        dialog.fill(self.COLOR_CONFIRM_BG)

        # 警示标题（大字体红色）
        warn_text = self.title_font.render("此操作不可逆！", True, (220, 60, 60))
        warn_rect = warn_text.get_rect(centerx=dialog_w // 2, y=30)
        dialog.blit(warn_text, warn_rect)

        # 说明文字
        desc_text = self.font.render("删除后将无法恢复该存档，确定要删除吗？", True, (255, 255, 255))
        desc_rect = desc_text.get_rect(centerx=dialog_w // 2, y=75)
        dialog.blit(desc_text, desc_rect)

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

        self.delete_close_btn_rect = pygame.Rect(
            dialog_x + close_btn_x,
            dialog_y + close_btn_y,
            close_btn_size,
            close_btn_size
        )

        # 按钮位置
        btn_y = 140
        self.delete_yes_btn.rect.centerx = dialog_x + dialog_w // 2 - 85
        self.delete_yes_btn.rect.y = dialog_y + btn_y
        self.delete_no_btn.rect.centerx = dialog_x + dialog_w // 2 + 85
        self.delete_no_btn.rect.y = dialog_y + btn_y

        # 绘制对话框边框
        pygame.draw.rect(dialog, self.COLOR_CONFIRM_BORDER, dialog.get_rect(), 1)
        surface.blit(dialog, (dialog_x, dialog_y))

        # 绘制按钮
        self.delete_yes_btn.render(surface)
        self.delete_no_btn.render(surface)

    def _render_confirm_dialog(self, surface: pygame.Surface) -> None:
        """渲染确认覆盖弹窗"""
        screen_w, screen_h = surface.get_size()

        # 半透明遮罩
        overlay = pygame.Surface((screen_w, screen_h), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 150))
        surface.blit(overlay, (0, 0))

        # 对话框
        dialog_w, dialog_h = 420, 180
        dialog_x = (screen_w - dialog_w) // 2
        dialog_y = (screen_h - dialog_h) // 2

        dialog = pygame.Surface((dialog_w, dialog_h), pygame.SRCALPHA)
        dialog.fill(self.COLOR_CONFIRM_BG)

        # 提示文字
        msg_text = self.font.render("该栏位已有存档，是否覆盖？", True, (255, 255, 255))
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
        self.confirm_close_btn_rect = pygame.Rect(
            dialog_x + close_btn_x,
            dialog_y + close_btn_y,
            close_btn_size,
            close_btn_size
        )

        # 按钮位置
        btn_y = 110
        self.confirm_yes_btn.rect.centerx = dialog_x + dialog_w // 2 - 80
        self.confirm_yes_btn.rect.y = dialog_y + btn_y
        self.confirm_no_btn.rect.centerx = dialog_x + dialog_w // 2 + 80
        self.confirm_no_btn.rect.y = dialog_y + btn_y

        # 绘制对话框边框
        pygame.draw.rect(dialog, self.COLOR_CONFIRM_BORDER, dialog.get_rect(), 1)
        surface.blit(dialog, (dialog_x, dialog_y))

        # 绘制按钮
        self.confirm_yes_btn.render(surface)
        self.confirm_no_btn.render(surface)
