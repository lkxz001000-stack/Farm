# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

放置农场 - 一款基于Python的放置挂机种田类游戏。玩家通过种植作物、自动化管理来获取资源，解锁更高级的农作物和功能。

## Tech Stack

- **Language**: Python 3.12+
- **GUI Framework**: Pygame
- **Data Storage**: JSON配置文件 + JSON存档

## Project Structure

```
Farm/
├── main.py                 # 游戏入口
├── config/                 # 游戏配置
│   ├── crops.json          # 作物配置
│   ├── plots.json          # 地块配置
│   └── game.json           # 全局配置
├── save/                   # 存档目录
├── src/
│   ├── core/               # 核心系统
│   │   ├── game.py         # 游戏主循环
│   │   ├── event_manager.py # 事件管理器
│   │   └── save_manager.py # 存档管理
│   ├── models/             # 数据模型
│   │   ├── crop.py         # 作物类
│   │   ├── plot.py         # 地块类
│   │   ├── inventory.py    # 仓库类
│   │   └── player.py       # 玩家类
│   ├── systems/            # 游戏系统
│   │   ├── farming_system.py   # 种植系统
│   │   ├── shop_system.py      # 商店系统
│   │   ├── skill_system.py     # 技能系统
│   │   ├── inventory_system.py # 仓库系统
│   │   └── codex_system.py     # 图鉴系统
│   ├── ui/                 # UI组件
│   │   ├── ui_manager.py   # UI管理器
│   │   ├── widgets/        # 基础组件
│   │   ├── screens/        # 游戏界面
│   │   └── components/     # UI组件
│   └── utils/              # 工具类
│       ├── logger.py       # 日志工具
│       └── config_loader.py # 配置加载器
└── assets/                 # 资源目录
```

## Key Architecture

### Game Loop
`Game` class in `src/core/game.py` manages the main game loop, Pygame initialization, and screen transitions.

### Screen System
Screens are managed by `UIManager`. Current screens:
- `WelcomeScreen` - 欢迎界面（新游戏/载入/退出）
- `GameScreen` - 主游戏界面（地块网格、技能进度）
- `ShopScreen` - 商店界面
- `InventoryScreen` - 仓库界面
- `CodexScreen` - 图鉴界面

### Data Models
- `Player` - 玩家状态（金币、经验、地块、仓库）
- `Plot` - 地块（等级、解锁状态、种植的作物）
- `Crop` - 作物（生长阶段、精通经验）
- `Inventory` - 仓库（物品存储）

### Event System
`EventManager` implements observer pattern for decoupled communication between systems.

### Save System
`SaveManager` handles JSON-based save/load to `save/` directory. Auto-saves on quit.

## Common Commands

```bash
# 安装依赖
pip install -e .

# 运行游戏
python main.py

# 运行测试（如果有）
pytest
```

## Development Guidelines

- 使用中文注释和日志
- 遵循OOP设计原则
- 游戏配置从JSON文件加载
- 日志使用`game_logger`记录玩家操作
