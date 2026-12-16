
# import asyncio
# import json
# import os
# import sys
# from urllib.parse import urlencode

# import certifi
# from dotenv import load_dotenv
# from langchain_mcp_adapters.client import MultiServerMCPClient


# load_dotenv()

# # SSL configuration for Windows HTTPS connections.
# os.environ.setdefault("SSL_CERT_FILE", certifi.where())
# os.environ.setdefault("REQUESTS_CA_BUNDLE", certifi.where())


# # =========================================================
# # ENVIRONMENT VARIABLES
# # =========================================================

# TAVILY_API_KEY = os.getenv("TAVILY_API_KEY")

# AVIATION_STACK_API_KEY = (
#     os.getenv("AVIATIONSTACK_API_KEY")
#     or os.getenv("AVIATION_STACK_API_KEY")
# )

# TAVILY_MCP_URL = (
#     "https://mcp.tavily.com/mcp/?"
#     + urlencode({"tavilyApiKey": TAVILY_API_KEY or ""})
# )

# OPEN_METEO_MCP_URL = "https://open-meteo.caseyjhand.com/mcp"


# # =========================================================
# # AVIATIONSTACK ENVIRONMENT
# # =========================================================

# AVIATION_ENV = os.environ.copy()

# AVIATION_ENV["AVIATION_STACK_API_KEY"] = (
#     AVIATION_STACK_API_KEY or ""
# )


# # =========================================================
# # MCP CLIENT CONFIGURATION
# # =========================================================

# client = MultiServerMCPClient(
#     {
#         # Remote Tavily MCP
#         "tavily": {
#             "transport": "streamable_http",
#             "url": TAVILY_MCP_URL,
#         },

#         # AviationStack MCP from the YouTube tutorial
#         "aviationstack": {
#             "transport": "stdio",
#             "command": "uvx",
#             "args": ["aviationstack-mcp"],
#             "env": AVIATION_ENV,
#         },

#         # Remote Open-Meteo MCP
#         "open_meteo": {
#             "transport": "streamable_http",
#             "url": OPEN_METEO_MCP_URL,
#         },
#     }
# )


# # =========================================================
# # TOOL CACHES
# # =========================================================

# _tavily_tools = None
# _aviation_tools = None
# _weather_tools = None


# # =========================================================
# # DISCOVER ALL MCP TOOLS
# # =========================================================

# async def get_all_tools():
#     all_tools = []

#     for server_name in (
#         "tavily",
#         "aviationstack",
#         "open_meteo",
#     ):
#         try:
#             tools = await client.get_tools(
#                 server_name=server_name
#             )

#             all_tools.extend(tools)

#             print(f"\nAvailable tools from {server_name}:")

#             for tool in tools:
#                 print(f"- {tool.name}: {tool.description}")

#         except Exception as exc:
#             print(
#                 f"\nCould not connect to "
#                 f"{server_name}: {exc}"
#             )

#     return all_tools


# # =========================================================
# # TAVILY MCP
# # =========================================================

# async def _get_tavily_tools():
#     global _tavily_tools

#     if _tavily_tools is None:

#         if not TAVILY_API_KEY:
#             raise ValueError(
#                 "TAVILY_API_KEY is missing from .env."
#             )

#         tools = await client.get_tools(
#             server_name="tavily"
#         )

#         _tavily_tools = {
#             tool.name: tool
#             for tool in tools
#         }

#     return _tavily_tools


# async def tavily_mcp_search(query: str):

#     tools = await _get_tavily_tools()

#     search_tool = tools.get("tavily_search")

#     if search_tool is None:
#         raise RuntimeError(
#             "Tavily MCP did not expose tavily_search. "
#             f"Available tools: {list(tools)}"
#         )

#     return await search_tool.ainvoke(
#         {"query": query}
#     )


# # =========================================================
# # AVIATIONSTACK MCP
# # =========================================================

# async def _get_aviation_tools():
#     global _aviation_tools

#     if _aviation_tools is None:

#         if not AVIATION_STACK_API_KEY:
#             raise ValueError(
#                 "AVIATIONSTACK_API_KEY is missing from .env."
#             )

#         tools = await client.get_tools(
#             server_name="aviationstack"
#         )

#         _aviation_tools = {
#             tool.name: tool
#             for tool in tools
#         }

#         if not _aviation_tools:
#             raise RuntimeError(
#                 "AviationStack MCP connected "
#                 "but returned no tools."
#             )

#     return _aviation_tools


# async def aviation_mcp_call(
#     tool_name: str,
#     tool_args: dict | None = None,
# ):
#     """
#     Call an AviationStack MCP tool by its name.

#     Example:
#         await aviation_mcp_call("list_airports")
#         await aviation_mcp_call("list_airlines")
#     """

#     tools = await _get_aviation_tools()

#     tool = tools.get(tool_name)

#     if tool is None:
#         raise ValueError(
#             f"AviationStack tool '{tool_name}' "
#             f"was not found. Available tools: "
#             f"{sorted(tools.keys())}"
#         )

#     return await tool.ainvoke(
#         tool_args or {}
#     )


# # =========================================================
# # OPEN-METEO MCP
# # =========================================================

# async def _get_weather_tools():
#     global _weather_tools

#     if _weather_tools is None:

#         tools = await client.get_tools(
#             server_name="open_meteo"
#         )

#         _weather_tools = {
#             tool.name: tool
#             for tool in tools
#         }

#     required = (
#         "openmeteo_search_locations",
#         "openmeteo_get_forecast",
#     )

#     missing = [
#         name
#         for name in required
#         if name not in _weather_tools
#     ]

#     if missing:
#         raise RuntimeError(
#             "Open-Meteo MCP is missing expected tools "
#             f"{missing}. Available tools: "
#             f"{list(_weather_tools)}"
#         )

#     return _weather_tools


# def _decode_tool_result(value):

#     if isinstance(value, dict):

#         if "structuredContent" in value:
#             return _decode_tool_result(
#                 value["structuredContent"]
#             )

#         content = value.get("content")

#         if isinstance(content, list):

#             decoded_items = []

#             for item in content:

#                 if (
#                     isinstance(item, dict)
#                     and isinstance(item.get("text"), str)
#                 ):
#                     decoded_items.append(
#                         _decode_tool_result(item["text"])
#                     )
#                 else:
#                     decoded_items.append(item)

#             if len(decoded_items) == 1:
#                 return decoded_items[0]

#             if decoded_items:
#                 return decoded_items

#         return value

#     if isinstance(value, str):

#         try:
#             return json.loads(value)

#         except json.JSONDecodeError:
#             return value

#     if isinstance(value, list):
#         return [
#             _decode_tool_result(item)
#             for item in value
#         ]

#     return value


# def _find_coordinates(value):

#     if isinstance(value, dict):

#         latitude = value.get(
#             "latitude",
#             value.get("lat"),
#         )

#         longitude = value.get(
#             "longitude",
#             value.get("lon", value.get("lng")),
#         )

#         if latitude is not None and longitude is not None:

#             return {
#                 "latitude": float(latitude),
#                 "longitude": float(longitude),
#                 "name": (
#                     value.get("name")
#                     or value.get("display_name")
#                 ),
#                 "country": value.get("country"),
#                 "timezone": value.get("timezone", "auto"),
#             }

#         for nested in value.values():

#             found = _find_coordinates(nested)

#             if found:
#                 return found

#     elif isinstance(value, list):

#         for item in value:

#             found = _find_coordinates(item)

#             if found:
#                 return found

#     return None


# async def openmeteo_weather_search(
#     city: str,
#     forecast_days: int = 7,
# ):
#     """
#     1. Search for the destination.
#     2. Extract latitude and longitude.
#     3. Fetch current weather and daily forecast.
#     """

#     if not city or not city.strip():
#         raise ValueError(
#             "A destination city is required."
#         )

#     tools = await _get_weather_tools()

#     location_result = await tools[
#         "openmeteo_search_locations"
#     ].ainvoke(
#         {
#             "name": city.strip(),
#             "count": 1,
#         }
#     )

#     location_data = _decode_tool_result(
#         location_result
#     )

#     location = _find_coordinates(
#         location_data
#     )

#     if location is None:
#         raise RuntimeError(
#             f"Could not resolve coordinates for '{city}'. "
#             f"Response: {str(location_data)[:1000]}"
#         )

#     forecast_result = await tools[
#         "openmeteo_get_forecast"
#     ].ainvoke(
#         {
#             "latitude": location["latitude"],
#             "longitude": location["longitude"],
#             "timezone": location["timezone"] or "auto",
#             "current_variables": [
#                 "temperature_2m",
#                 "relative_humidity_2m",
#                 "apparent_temperature",
#                 "precipitation",
#                 "weather_code",
#                 "wind_speed_10m",
#             ],
#             "daily_variables": [
#                 "weather_code",
#                 "temperature_2m_max",
#                 "temperature_2m_min",
#                 "precipitation_probability_max",
#             ],
#             "forecast_days": max(
#                 1,
#                 min(int(forecast_days), 16),
#             ),
#         }
#     )

#     return {
#         "location": location,
#         "forecast": _decode_tool_result(
#             forecast_result
#         ),
#     }


# # =========================================================
# # TEST MCP CONNECTIONS
# # =========================================================

# if __name__ == "__main__":
#     asyncio.run(get_all_tools())


import asyncio
import json
import os
import time
from contextlib import AsyncExitStack
from urllib.parse import urlencode

import certifi
from dotenv import load_dotenv
from langchain_mcp_adapters.client import MultiServerMCPClient
from langchain_mcp_adapters.tools import load_mcp_tools

load_dotenv()

os.environ.setdefault("SSL_CERT_FILE", certifi.where())
os.environ.setdefault("REQUESTS_CA_BUNDLE", certifi.where())

# =========================================================
# ENVIRONMENT
# =========================================================

TAVILY_API_KEY = os.getenv("TAVILY_API_KEY")
AVIATION_STACK_API_KEY = os.getenv("AVIATIONSTACK_API_KEY") or os.getenv("AVIATION_STACK_API_KEY")

TAVILY_MCP_URL = "https://mcp.tavily.com/mcp/?" + urlencode(
    {"tavilyApiKey": TAVILY_API_KEY or ""}
)
OPEN_METEO_MCP_URL = "https://open-meteo.caseyjhand.com/mcp"

AVIATION_ENV = os.environ.copy()
AVIATION_ENV["AVIATION_STACK_API_KEY"] = AVIATION_STACK_API_KEY or ""

client = MultiServerMCPClient(
    {
        "tavily": {"transport": "streamable_http", "url": TAVILY_MCP_URL},
        "aviationstack": {
            "transport": "stdio",
            "command": "uvx",
            "args": ["aviationstack-mcp"],
            "env": AVIATION_ENV,
        },
        "open_meteo": {"transport": "streamable_http", "url": OPEN_METEO_MCP_URL},
    }
)

SERVERS = ("tavily", "aviationstack", "open_meteo")

# =========================================================
# TTL CACHE (in-memory)
# =========================================================

AIRPORT_TTL = 24 * 3600   # reference data rarely changes
GEO_TTL = 7 * 24 * 3600   # city -> coordinates
WEATHER_TTL = 30 * 60     # forecast
SEARCH_TTL = 60 * 60      # hotel search

_cache: dict[str, tuple[float, object]] = {}


def _cache_get(key: str):
    item = _cache.get(key)
    if item and item[0] > time.monotonic():
        return item[1]
    _cache.pop(key, None)
    return None


def _cache_set(key: str, value, ttl: int):
    _cache[key] = (time.monotonic() + ttl, value)


# =========================================================
# PERSISTENT MCP SESSIONS (opened once at startup)
# =========================================================

_stack: AsyncExitStack | None = None
_tools: dict[str, dict[str, object]] = {}


async def init_mcp():
    """
    Open one long-lived session per MCP server and load its tools once.

    Sessions are opened sequentially on purpose: they must be opened and
    closed in the same task (FastAPI lifespan), otherwise anyio raises
    cancel-scope errors.
    """
    global _stack

    if _stack is not None:
        return

    _stack = AsyncExitStack()

    for server in SERVERS:
        if server == "tavily" and not TAVILY_API_KEY:
            print("Tavily skipped: TAVILY_API_KEY missing.")
            continue
        if server == "aviationstack" and not AVIATION_STACK_API_KEY:
            print("AviationStack skipped: API key missing.")
            continue

        try:
            session = await _stack.enter_async_context(client.session(server))
            tools = await load_mcp_tools(session)
            _tools[server] = {t.name: t for t in tools}
            print(f"MCP '{server}' ready: {sorted(_tools[server])}")
        except Exception as exc:
            print(f"MCP '{server}' failed to start: {exc}")


async def close_mcp():
    global _stack
    _tools.clear()
    if _stack is not None:
        await _stack.aclose()
        _stack = None


async def _get_tool(server: str, name: str):
    tools = _tools.get(server)

    if not tools:
        # Fallback: per-call sessions (slower, but keeps the app working).
        loaded = await client.get_tools(server_name=server)
        tools = _tools[server] = {t.name: t for t in loaded}

    tool = tools.get(name)
    if tool is None:
        raise RuntimeError(
            f"Tool '{name}' not found on '{server}'. Available: {sorted(tools)}"
        )
    return tool


# =========================================================
# RESULT HELPERS
# =========================================================

def _decode_tool_result(value):
    if isinstance(value, dict):
        if "structuredContent" in value:
            return _decode_tool_result(value["structuredContent"])

        content = value.get("content")
        if isinstance(content, list):
            decoded = [
                _decode_tool_result(i["text"])
                if isinstance(i, dict) and isinstance(i.get("text"), str)
                else i
                for i in content
            ]
            if len(decoded) == 1:
                return decoded[0]
            if decoded:
                return decoded
        return value

    if isinstance(value, str):
        try:
            return json.loads(value)
        except json.JSONDecodeError:
            return value

    if isinstance(value, list):
        return [_decode_tool_result(i) for i in value]

    return value


def _find_coordinates(value):
    if isinstance(value, dict):
        lat = value.get("latitude", value.get("lat"))
        lon = value.get("longitude", value.get("lon", value.get("lng")))
        if lat is not None and lon is not None:
            return {
                "latitude": float(lat),
                "longitude": float(lon),
                "name": value.get("name") or value.get("display_name"),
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


def _find_key(value, key):
    if isinstance(value, dict):
        if key in value:
            return value[key]
        for v in value.values():
            found = _find_key(v, key)
            if found is not None:
                return found
    elif isinstance(value, list):
        for v in value:
            found = _find_key(v, key)
            if found is not None:
                return found
    return None


def _first_record_list(value):
    """Find the first list of dicts inside a nested response."""
    if isinstance(value, list):
        if value and all(isinstance(i, dict) for i in value):
            return value
        for item in value:
            found = _first_record_list(item)
            if found:
                return found
    elif isinstance(value, dict):
        for v in value.values():
            found = _first_record_list(v)
            if found:
                return found
    return None


def match_records(data, terms: list[str], per_term: int = 3) -> dict:
    """Return only the records that mention each search term."""
    data = _decode_tool_result(data)
    out: dict[str, list] = {}

    if isinstance(data, str):
        lines = data.splitlines()
        for term in terms:
            t = term.lower()
            out[term] = [l[:200] for l in lines if t in l.lower()][:per_term]
        return out

    records = _first_record_list(data) or []
    for term in terms:
        t = term.lower()
        out[term] = [
            r
            for r in records
            if t in json.dumps(r, ensure_ascii=False).lower()
        ][:per_term]
    return out


def compact_weather(data: dict) -> str:
    """Turn the raw forecast into a few short lines for the LLM."""
    loc = data["location"]
    forecast = data["forecast"]
    lines = [f"{loc.get('name')}, {loc.get('country') or ''}".strip(", ")]

    current = _find_key(forecast, "current")
    if isinstance(current, dict):
        lines.append(
            "Now: "
            + ", ".join(f"{k}={v}" for k, v in current.items() if k != "interval")
        )

    daily = _find_key(forecast, "daily")
    if isinstance(daily, dict) and isinstance(daily.get("time"), list):

        def g(key, i):
            arr = daily.get(key)
            return arr[i] if isinstance(arr, list) and i < len(arr) else "?"

        for i, day in enumerate(daily["time"]):
            lines.append(
                f"{day}: {g('temperature_2m_min', i)}-{g('temperature_2m_max', i)}C, "
                f"rain {g('precipitation_probability_max', i)}%, "
                f"wmo {g('weather_code', i)}"
            )

    if len(lines) <= 1:  # unknown shape -> safe fallback
        return str(forecast)[:1500]
    return "\n".join(lines)


# =========================================================
# TAVILY
# =========================================================

async def tavily_mcp_search(query: str, max_results: int = 5):
    key = f"tavily:{query.lower()}:{max_results}"
    cached = _cache_get(key)
    if cached is not None:
        return cached

    tool = await _get_tool("tavily", "tavily_search")

    try:
        result = await tool.ainvoke(
            {
                "query": query,
                "max_results": max_results,
                "search_depth": "basic",
                "include_raw_content": False,
            }
        )
    except Exception:
        # Argument names differ between Tavily MCP versions -> plain query.
        result = await tool.ainvoke({"query": query})

    _cache_set(key, result, SEARCH_TTL)
    return result


# =========================================================
# AVIATIONSTACK
# =========================================================

async def aviation_mcp_call(
    tool_name: str,
    tool_args: dict | None = None,
    ttl: int = AIRPORT_TTL,
):
    key = f"aviation:{tool_name}:{json.dumps(tool_args or {}, sort_keys=True)}"
    cached = _cache_get(key)
    if cached is not None:
        return cached

    tool = await _get_tool("aviationstack", tool_name)
    result = await tool.ainvoke(tool_args or {})

    _cache_set(key, result, ttl)
    return result


# =========================================================
# OPEN-METEO
# =========================================================

async def openmeteo_weather_search(city: str, forecast_days: int = 5):
    city = (city or "").strip()
    if not city:
        raise ValueError("A destination city is required.")

    days = max(1, min(int(forecast_days), 16))

    wkey = f"wx:{city.lower()}:{days}"
    cached = _cache_get(wkey)
    if cached is not None:
        return cached

    search_tool = await _get_tool("open_meteo", "openmeteo_search_locations")
    forecast_tool = await _get_tool("open_meteo", "openmeteo_get_forecast")

    gkey = f"geo:{city.lower()}"
    location = _cache_get(gkey)

    if location is None:
        raw = await search_tool.ainvoke({"name": city, "count": 1})
        location = _find_coordinates(_decode_tool_result(raw))
        if location is None:
            raise RuntimeError(f"Could not resolve coordinates for '{city}'.")
        _cache_set(gkey, location, GEO_TTL)

    raw = await forecast_tool.ainvoke(
        {
            "latitude": location["latitude"],
            "longitude": location["longitude"],
            "timezone": location["timezone"] or "auto",
            "current_variables": ["temperature_2m", "precipitation", "weather_code"],
            "daily_variables": [
                "weather_code",
                "temperature_2m_max",
                "temperature_2m_min",
                "precipitation_probability_max",
            ],
            "forecast_days": days,
        }
    )

    result = {"location": location, "forecast": _decode_tool_result(raw)}
    _cache_set(wkey, result, WEATHER_TTL)
    return result


# =========================================================
# TEST
# =========================================================

async def get_all_tools():
    await init_mcp()
    for server, tools in _tools.items():
        print(f"\n{server}:")
        for name, tool in tools.items():
            print(f"- {name}: {tool.description}")
            print(f"  args: {getattr(tool, 'args', None)}")
    await close_mcp()


if __name__ == "__main__":
    asyncio.run(get_all_tools())