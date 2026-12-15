
import asyncio
import json
import os
import sys
from urllib.parse import urlencode

import certifi
from dotenv import load_dotenv
from langchain_mcp_adapters.client import MultiServerMCPClient


load_dotenv()

# SSL configuration for Windows HTTPS connections.
os.environ.setdefault("SSL_CERT_FILE", certifi.where())
os.environ.setdefault("REQUESTS_CA_BUNDLE", certifi.where())


# =========================================================
# ENVIRONMENT VARIABLES
# =========================================================

TAVILY_API_KEY = os.getenv("TAVILY_API_KEY")

AVIATION_STACK_API_KEY = (
    os.getenv("AVIATIONSTACK_API_KEY")
    or os.getenv("AVIATION_STACK_API_KEY")
)

TAVILY_MCP_URL = (
    "https://mcp.tavily.com/mcp/?"
    + urlencode({"tavilyApiKey": TAVILY_API_KEY or ""})
)

OPEN_METEO_MCP_URL = "https://open-meteo.caseyjhand.com/mcp"


# =========================================================
# AVIATIONSTACK ENVIRONMENT
# =========================================================

AVIATION_ENV = os.environ.copy()

AVIATION_ENV["AVIATION_STACK_API_KEY"] = (
    AVIATION_STACK_API_KEY or ""
)


# =========================================================
# MCP CLIENT CONFIGURATION
# =========================================================

client = MultiServerMCPClient(
    {
        # Remote Tavily MCP
        "tavily": {
            "transport": "streamable_http",
            "url": TAVILY_MCP_URL,
        },

        # AviationStack MCP from the YouTube tutorial
        "aviationstack": {
            "transport": "stdio",
            "command": "uvx",
            "args": ["aviationstack-mcp"],
            "env": AVIATION_ENV,
        },

        # Remote Open-Meteo MCP
        "open_meteo": {
            "transport": "streamable_http",
            "url": OPEN_METEO_MCP_URL,
        },
    }
)


# =========================================================
# TOOL CACHES
# =========================================================

_tavily_tools = None
_aviation_tools = None
_weather_tools = None


# =========================================================
# DISCOVER ALL MCP TOOLS
# =========================================================

async def get_all_tools():
    all_tools = []

    for server_name in (
        "tavily",
        "aviationstack",
        "open_meteo",
    ):
        try:
            tools = await client.get_tools(
                server_name=server_name
            )

            all_tools.extend(tools)

            print(f"\nAvailable tools from {server_name}:")

            for tool in tools:
                print(f"- {tool.name}: {tool.description}")

        except Exception as exc:
            print(
                f"\nCould not connect to "
                f"{server_name}: {exc}"
            )

    return all_tools


# =========================================================
# TAVILY MCP
# =========================================================

async def _get_tavily_tools():
    global _tavily_tools

    if _tavily_tools is None:

        if not TAVILY_API_KEY:
            raise ValueError(
                "TAVILY_API_KEY is missing from .env."
            )

        tools = await client.get_tools(
            server_name="tavily"
        )

        _tavily_tools = {
            tool.name: tool
            for tool in tools
        }

    return _tavily_tools


async def tavily_mcp_search(query: str):

    tools = await _get_tavily_tools()

    search_tool = tools.get("tavily_search")

    if search_tool is None:
        raise RuntimeError(
            "Tavily MCP did not expose tavily_search. "
            f"Available tools: {list(tools)}"
        )

    return await search_tool.ainvoke(
        {"query": query}
    )


# =========================================================
# AVIATIONSTACK MCP
# =========================================================

async def _get_aviation_tools():
    global _aviation_tools

    if _aviation_tools is None:

        if not AVIATION_STACK_API_KEY:
            raise ValueError(
                "AVIATIONSTACK_API_KEY is missing from .env."
            )

        tools = await client.get_tools(
            server_name="aviationstack"
        )

        _aviation_tools = {
            tool.name: tool
            for tool in tools
        }

        if not _aviation_tools:
            raise RuntimeError(
                "AviationStack MCP connected "
                "but returned no tools."
            )

    return _aviation_tools


async def aviation_mcp_call(
    tool_name: str,
    tool_args: dict | None = None,
):
    """
    Call an AviationStack MCP tool by its name.

    Example:
        await aviation_mcp_call("list_airports")
        await aviation_mcp_call("list_airlines")
    """

    tools = await _get_aviation_tools()

    tool = tools.get(tool_name)

    if tool is None:
        raise ValueError(
            f"AviationStack tool '{tool_name}' "
            f"was not found. Available tools: "
            f"{sorted(tools.keys())}"
        )

    return await tool.ainvoke(
        tool_args or {}
    )


# =========================================================
# OPEN-METEO MCP
# =========================================================

async def _get_weather_tools():
    global _weather_tools

    if _weather_tools is None:

        tools = await client.get_tools(
            server_name="open_meteo"
        )

        _weather_tools = {
            tool.name: tool
            for tool in tools
        }

    required = (
        "openmeteo_search_locations",
        "openmeteo_get_forecast",
    )

    missing = [
        name
        for name in required
        if name not in _weather_tools
    ]

    if missing:
        raise RuntimeError(
            "Open-Meteo MCP is missing expected tools "
            f"{missing}. Available tools: "
            f"{list(_weather_tools)}"
        )

    return _weather_tools


def _decode_tool_result(value):

    if isinstance(value, dict):

        if "structuredContent" in value:
            return _decode_tool_result(
                value["structuredContent"]
            )

        content = value.get("content")

        if isinstance(content, list):

            decoded_items = []

            for item in content:

                if (
                    isinstance(item, dict)
                    and isinstance(item.get("text"), str)
                ):
                    decoded_items.append(
                        _decode_tool_result(item["text"])
                    )
                else:
                    decoded_items.append(item)

            if len(decoded_items) == 1:
                return decoded_items[0]

            if decoded_items:
                return decoded_items

        return value

    if isinstance(value, str):

        try:
            return json.loads(value)

        except json.JSONDecodeError:
            return value

    if isinstance(value, list):
        return [
            _decode_tool_result(item)
            for item in value
        ]

    return value


def _find_coordinates(value):

    if isinstance(value, dict):

        latitude = value.get(
            "latitude",
            value.get("lat"),
        )

        longitude = value.get(
            "longitude",
            value.get("lon", value.get("lng")),
        )

        if latitude is not None and longitude is not None:

            return {
                "latitude": float(latitude),
                "longitude": float(longitude),
                "name": (
                    value.get("name")
                    or value.get("display_name")
                ),
                "country": value.get("country"),
                "timezone": value.get("timezone", "auto"),
            }

        for nested in value.values():

            found = _find_coordinates(nested)

            if found:
                return found

    elif isinstance(value, list):

        for item in value:

            found = _find_coordinates(item)

            if found:
                return found

    return None


async def openmeteo_weather_search(
    city: str,
    forecast_days: int = 7,
):
    """
    1. Search for the destination.
    2. Extract latitude and longitude.
    3. Fetch current weather and daily forecast.
    """

    if not city or not city.strip():
        raise ValueError(
            "A destination city is required."
        )

    tools = await _get_weather_tools()

    location_result = await tools[
        "openmeteo_search_locations"
    ].ainvoke(
        {
            "name": city.strip(),
            "count": 1,
        }
    )

    location_data = _decode_tool_result(
        location_result
    )

    location = _find_coordinates(
        location_data
    )

    if location is None:
        raise RuntimeError(
            f"Could not resolve coordinates for '{city}'. "
            f"Response: {str(location_data)[:1000]}"
        )

    forecast_result = await tools[
        "openmeteo_get_forecast"
    ].ainvoke(
        {
            "latitude": location["latitude"],
            "longitude": location["longitude"],
            "timezone": location["timezone"] or "auto",
            "current_variables": [
                "temperature_2m",
                "relative_humidity_2m",
                "apparent_temperature",
                "precipitation",
                "weather_code",
                "wind_speed_10m",
            ],
            "daily_variables": [
                "weather_code",
                "temperature_2m_max",
                "temperature_2m_min",
                "precipitation_probability_max",
            ],
            "forecast_days": max(
                1,
                min(int(forecast_days), 16),
            ),
        }
    )

    return {
        "location": location,
        "forecast": _decode_tool_result(
            forecast_result
        ),
    }


# =========================================================
# TEST MCP CONNECTIONS
# =========================================================

if __name__ == "__main__":
    asyncio.run(get_all_tools())
