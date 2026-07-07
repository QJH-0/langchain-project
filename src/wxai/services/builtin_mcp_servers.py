"""内置 MCP Server 示例 - 天气查询、股票数据"""

import asyncio
from typing import Dict, Any, List, Optional
import structlog
from datetime import datetime, timezone

logger = structlog.get_logger(__name__)


class WeatherMCPServer:
    """天气查询 MCP Server 示例"""

    def __init__(self):
        self._initialized = False

    async def initialize(self):
        """初始化"""
        if self._initialized:
            return
        # TODO: 初始化 OpenWeatherMap API 客户端
        self._initialized = True
        logger.info("Weather MCP Server initialized")

    async def get_tools(self) -> List[Dict[str, Any]]:
        """获取工具列表"""
        return [
            {
                "name": "get_current_weather",
                "description": "获取当前天气信息",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "city": {
                            "type": "string",
                            "description": "城市名称，例如：北京、上海、New York"
                        },
                        "units": {
                            "type": "string",
                            "description": "温度单位：metric（摄氏度）、imperial（华氏度）",
                            "default": "metric"
                        }
                    },
                    "required": ["city"]
                }
            },
            {
                "name": "get_weather_forecast",
                "description": "获取未来几天的天气预报",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "city": {
                            "type": "string",
                            "description": "城市名称"
                        },
                        "days": {
                            "type": "integer",
                            "description": "预报天数（1-5）",
                            "default": 3
                        }
                    },
                    "required": ["city"]
                }
            }
        ]

    async def call_tool(self, tool_name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """调用工具"""
        await self.initialize()

        if tool_name == "get_current_weather":
            return await self._get_current_weather(arguments)
        elif tool_name == "get_weather_forecast":
            return await self._get_weather_forecast(arguments)
        else:
            return {
                "error": f"Unknown tool: {tool_name}"
            }

    async def _get_current_weather(self, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """获取当前天气"""
        city = arguments.get("city")
        units = arguments.get("units", "metric")

        # TODO: 调用 OpenWeatherMap API
        # 这里返回模拟数据
        logger.info("Getting current weather", city=city, units=units)

        return {
            "city": city,
            "temperature": 25 if units == "metric" else 77,
            "units": units,
            "description": "晴朗",
            "humidity": 60,
            "wind_speed": 5,
            "timestamp": datetime.now(timezone.utc).isoformat()
        }

    async def _get_weather_forecast(self, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """获取天气预报"""
        city = arguments.get("city")
        days = arguments.get("days", 3)

        # TODO: 调用 OpenWeatherMap API
        # 这里返回模拟数据
        logger.info("Getting weather forecast", city=city, days=days)

        forecast = []
        for i in range(days):
            forecast.append({
                "date": (datetime.now(timezone.utc).date()).isoformat(),
                "temperature": 25 + i,
                "description": "晴朗" if i % 2 == 0 else "多云",
                "humidity": 60 - i * 5
            })

        return {
            "city": city,
            "forecast": forecast
        }


class StockMCPServer:
    """股票数据 MCP Server 示例"""

    def __init__(self):
        self._initialized = False

    async def initialize(self):
        """初始化"""
        if self._initialized:
            return
        # TODO: 初始化 Yahoo Finance API 客户端
        self._initialized = True
        logger.info("Stock MCP Server initialized")

    async def get_tools(self) -> List[Dict[str, Any]]:
        """获取工具列表"""
        return [
            {
                "name": "get_stock_price",
                "description": "获取股票当前价格",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "symbol": {
                            "type": "string",
                            "description": "股票代码，例如：AAPL、GOOGL、MSFT"
                        }
                    },
                    "required": ["symbol"]
                }
            },
            {
                "name": "get_stock_info",
                "description": "获取股票基本信息",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "symbol": {
                            "type": "string",
                            "description": "股票代码"
                        }
                    },
                    "required": ["symbol"]
                }
            },
            {
                "name": "get_stock_history",
                "description": "获取股票历史价格",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "symbol": {
                            "type": "string",
                            "description": "股票代码"
                        },
                        "period": {
                            "type": "string",
                            "description": "时间周期：1d、5d、1mo、3mo、6mo、1y、2y、5y、10y、ytd、max",
                            "default": "1mo"
                        }
                    },
                    "required": ["symbol"]
                }
            }
        ]

    async def call_tool(self, tool_name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """调用工具"""
        await self.initialize()

        if tool_name == "get_stock_price":
            return await self._get_stock_price(arguments)
        elif tool_name == "get_stock_info":
            return await self._get_stock_info(arguments)
        elif tool_name == "get_stock_history":
            return await self._get_stock_history(arguments)
        else:
            return {
                "error": f"Unknown tool: {tool_name}"
            }

    async def _get_stock_price(self, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """获取股票价格"""
        symbol = arguments.get("symbol")

        # TODO: 调用 Yahoo Finance API
        # 这里返回模拟数据
        logger.info("Getting stock price", symbol=symbol)

        return {
            "symbol": symbol,
            "price": 150.25,
            "change": 2.5,
            "change_percent": 1.69,
            "high": 152.0,
            "low": 148.5,
            "volume": 1000000,
            "timestamp": datetime.now(timezone.utc).isoformat()
        }

    async def _get_stock_info(self, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """获取股票信息"""
        symbol = arguments.get("symbol")

        # TODO: 调用 Yahoo Finance API
        # 这里返回模拟数据
        logger.info("Getting stock info", symbol=symbol)

        return {
            "symbol": symbol,
            "company_name": "Example Company",
            "sector": "Technology",
            "industry": "Software",
            "market_cap": 2000000000,
            "pe_ratio": 25.5,
            "dividend_yield": 1.2
        }

    async def _get_stock_history(self, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """获取股票历史"""
        symbol = arguments.get("symbol")
        period = arguments.get("period", "1mo")

        # TODO: 调用 Yahoo Finance API
        # 这里返回模拟数据
        logger.info("Getting stock history", symbol=symbol, period=period)

        history = []
        for i in range(10):
            history.append({
                "date": datetime.now(timezone.utc).isoformat(),
                "open": 148.0 + i,
                "high": 152.0 + i,
                "low": 147.0 + i,
                "close": 150.0 + i,
                "volume": 1000000
            })

        return {
            "symbol": symbol,
            "period": period,
            "history": history
        }


class BuiltinMCPServerRegistry:
    """内置 MCP Server 注册表"""

    def __init__(self):
        self._servers: Dict[str, Any] = {
            "weather": WeatherMCPServer(),
            "stock": StockMCPServer()
        }

    def get_server(self, server_name: str) -> Optional[Any]:
        """获取内置 Server"""
        return self._servers.get(server_name)

    def list_servers(self) -> List[str]:
        """列出所有内置 Server"""
        return list(self._servers.keys())


# 全局内置 Server 注册表
_builtin_server_registry = BuiltinMCPServerRegistry()


def get_builtin_server_registry() -> BuiltinMCPServerRegistry:
    """获取全局内置 Server 注册表"""
    return _builtin_server_registry
