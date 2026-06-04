"""字体管理器 - 统一管理游戏字体加载和渲染"""

import logging
import os
import platform
import pygame
from typing import Dict, Tuple, Optional

logger = logging.getLogger(__name__)

# ============================================================
# 自定义字体配置（优先级最高，留空则使用系统字体）
# 将字体文件放到 assets/fonts/ 目录，然后填写文件名即可
# ============================================================
CUSTOM_FONT_PATH = "assets/fonts/VonwaonBitmap-16px.ttf"           # 常规字体，如 "assets/fonts/MyFont.ttf"
CUSTOM_BOLD_FONT_PATH = "assets/fonts/VonwaonBitmap-16px.ttf"      # 粗体字体，如 "assets/fonts/MyFont-Bold.ttf"

# 尝试加载 freetype（渲染质量更高）
try:
    import pygame.freetype
    pygame.freetype.init()
    USE_FREETYPE = True
    logger.info("使用 pygame.freetype 渲染引擎")
except Exception:
    USE_FREETYPE = False
    logger.info("pygame.freetype 不可用，使用 pygame.font 回退")

# 最小字号
MIN_FONT_SIZE = 14

# 字体缓存
_font_cache: Dict[Tuple[str, int, bool], object] = {}

# 系统字体路径（按平台）
_SYSTEM_FONT_PATHS = {
    "Windows": [
        "C:/Windows/Fonts/msyh.ttc",
        "C:/Windows/Fonts/msyhbd.ttc",
        "C:/Windows/Fonts/simhei.ttf",
        "C:/Windows/Fonts/simsun.ttc",
    ],
    "Linux": [
        "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc",
        "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
        "/usr/share/fonts/noto-cjk/NotoSansCJK-Regular.ttc",
    ],
    "Darwin": [
        "/System/Library/Fonts/PingFang.ttc",
        "/System/Library/Fonts/STHeiti Medium.ttc",
    ],
}

_SYSTEM_BOLD_FONT_PATHS = {
    "Windows": [
        "C:/Windows/Fonts/msyhbd.ttc",
        "C:/Windows/Fonts/msyh.ttc",
    ],
    "Linux": [
        "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc",
        "/usr/share/fonts/noto-cjk/NotoSansCJK-Bold.ttc",
    ],
    "Darwin": [
        "/System/Library/Fonts/PingFang.ttc",
    ],
}

_regular_font_path: Optional[str] = None
_bold_font_path: Optional[str] = None
_fonts_checked = False


class _FreetypeFontWrapper:
    """包装 freetype.Font 使其兼容 pygame.font.Font.render() 接口"""

    def __init__(self, freetype_font: 'pygame.freetype.Font'):
        self._font = freetype_font

    def render(self, text: str, antialias: bool, color: Tuple[int, int, int],
               bgcolor: Optional[Tuple[int, int, int]] = None) -> pygame.Surface:
        surface, _ = self._font.render(text, fgcolor=color, bgcolor=bgcolor)
        return surface

    def size(self, text: str) -> Tuple[int, int]:
        return self._font.get_rect(text).size


def _find_font_file() -> None:
    """查找字体文件，优先级：自定义字体 > 系统字体"""
    global _regular_font_path, _bold_font_path, _fonts_checked
    if _fonts_checked:
        return
    _fonts_checked = True

    # 1. 尝试自定义字体
    if CUSTOM_FONT_PATH and os.path.exists(CUSTOM_FONT_PATH):
        _regular_font_path = CUSTOM_FONT_PATH
        logger.info(f"使用自定义常规字体: {CUSTOM_FONT_PATH}")
    if CUSTOM_BOLD_FONT_PATH and os.path.exists(CUSTOM_BOLD_FONT_PATH):
        _bold_font_path = CUSTOM_BOLD_FONT_PATH
        logger.info(f"使用自定义粗体字体: {CUSTOM_BOLD_FONT_PATH}")

    # 2. 回退到系统字体
    if _regular_font_path is None:
        system = platform.system()
        for path in _SYSTEM_FONT_PATHS.get(system, []):
            if os.path.exists(path):
                _regular_font_path = path
                logger.info(f"使用系统常规字体: {path}")
                break

    if _bold_font_path is None:
        system = platform.system()
        for path in _SYSTEM_BOLD_FONT_PATHS.get(system, []):
            if os.path.exists(path):
                _bold_font_path = path
                logger.info(f"使用系统粗体字体: {path}")
                break

    # 粗体未找到时回退到常规字体
    if _bold_font_path is None:
        _bold_font_path = _regular_font_path


def get_font(size: int, bold: bool = False) -> pygame.font.Font:
    """获取指定大小和样式的字体

    Args:
        size: 字体大小（像素）
        bold: 是否粗体

    Returns:
        兼容 pygame.font.Font 接口的字体对象
    """
    _find_font_file()

    size = max(size, MIN_FONT_SIZE)

    cache_key = ("custom", size, bold)
    if cache_key in _font_cache:
        return _font_cache[cache_key]

    font = None
    font_path = _bold_font_path if bold and _bold_font_path else _regular_font_path

    if font_path:
        try:
            if USE_FREETYPE:
                ft_font = pygame.freetype.Font(font_path, size)
                ft_font.antialiased = True
                font = _FreetypeFontWrapper(ft_font)
            else:
                font = pygame.font.Font(font_path, size)
        except Exception as e:
            logger.warning(f"加载字体文件失败 {font_path}: {e}")

    if font is None:
        font = pygame.font.SysFont("microsoftyahei", size, bold=bold)
        logger.debug(f"使用SysFont回退: size={size}, bold={bold}")

    _font_cache[cache_key] = font
    return font


def render_text(text: str, size: int, color: Tuple[int, int, int],
                bold: bool = False, bg_color: Optional[Tuple[int, int, int]] = None) -> pygame.Surface:
    """渲染文本为Surface

    Args:
        text: 文本内容
        size: 字体大小
        color: 文本颜色
        bold: 是否粗体
        bg_color: 背景颜色（None表示透明）

    Returns:
        渲染后的Surface
    """
    font = get_font(size, bold)
    return font.render(text, True, color, bg_color)
