"""放置农场 - 游戏入口"""

import sys
import os

# 添加项目根目录到Python路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.core.game import Game


def main():
    """游戏主入口"""
    # 创建并运行游戏
    game = Game()
    game.run()


if __name__ == "__main__":
    main()
