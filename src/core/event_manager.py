"""事件管理器 - 使用观察者模式实现游戏事件的发布与订阅"""

import logging
from typing import Callable, Dict, List, Any

logger = logging.getLogger(__name__)


class EventManager:
    """游戏事件管理器，用于解耦各系统之间的通信"""

    def __init__(self):
        """初始化事件管理器"""
        # 事件监听器字典：{event_type: [callback1, callback2, ...]}
        self._listeners: Dict[str, List[Callable]] = {}
        logger.info("事件管理器初始化完成")

    def subscribe(self, event_type: str, callback: Callable) -> None:
        """订阅事件

        Args:
            event_type: 事件类型
            callback: 回调函数
        """
        if event_type not in self._listeners:
            self._listeners[event_type] = []
        self._listeners[event_type].append(callback)
        logger.debug(f"订阅事件: {event_type}")

    def unsubscribe(self, event_type: str, callback: Callable) -> None:
        """取消订阅事件

        Args:
            event_type: 事件类型
            callback: 回调函数
        """
        if event_type in self._listeners:
            self._listeners[event_type].remove(callback)
            logger.debug(f"取消订阅事件: {event_type}")

    def emit(self, event_type: str, data: Any = None) -> None:
        """触发事件

        Args:
            event_type: 事件类型
            data: 事件数据
        """
        if event_type in self._listeners:
            for callback in self._listeners[event_type]:
                try:
                    callback(data)
                except Exception as e:
                    logger.error(f"事件处理异常: {event_type}, 错误: {e}")
            logger.debug(f"触发事件: {event_type}")

    def clear(self) -> None:
        """清除所有事件监听器"""
        self._listeners.clear()
        logger.info("清除所有事件监听器")
