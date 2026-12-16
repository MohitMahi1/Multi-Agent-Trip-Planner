# import os
# import uuid
# import asyncio
# import operator
# from typing import TypedDict, Annotated

# import certifi
# import psycopg
# from dotenv import load_dotenv
# from psycopg.rows import dict_row

# from langchain_groq import ChatGroq
# from langchain_core.messages import (
#     AnyMessage,
#     HumanMessage,
#     AIMessage,
#     SystemMessage,
# )

# from langgraph.graph import StateGraph, START, END

# # from langgraph.checkpoint.postgres import PostgresSaver
# from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver

# from mcp_client import (
#     tavily_mcp_search,
#     aviation_mcp_call,
#     openmeteo_weather_search,
# )

# # =========================================================
# # ENVIRONMENT
# # =========================================================

# load_dotenv()

# os.environ.setdefault("SSL_CERT_FILE", certifi.where())
# os.environ.setdefault("REQUESTS_CA_BUNDLE", certifi.where())


# def get_database_url():

#     database_url = os.getenv("DATABASE_URL")

#     if not database_url:
#         raise ValueError(
#             "DATABASE_URL is missing. " "Add your PostgreSQL connection URL to .env."
#         )

#     if "sslmode=" not in database_url:

#         separator = "&" if "?" in database_url else "?"

#         database_url = f"{database_url}{separator}sslmode=require"

#     return database_url


# GROQ_API_KEY = os.getenv("GROQ_API_KEY")

# if not GROQ_API_KEY:
#     raise ValueError("GROQ_API_KEY is missing from .env.")


# # =========================================================
# # LLM
# # =========================================================

# llm = ChatGroq(
#     model=os.getenv(
#         "GROQ_MODEL",
#         "openai/gpt-oss-20b",
#     ),
#     api_key=GROQ_API_KEY,
# )


# # =========================================================
# # LANGGRAPH STATE
# # =========================================================


# class TravelState(TypedDict):

#     messages: Annotated[
#         list[AnyMessage],
#         operator.add,
#     ]

#     user_query: str
#     flight_results: str
#     hotel_results: str
#     weather_results: str
#     itinerary: str
#     llm_calls: int


# # =========================================================
# # FLIGHT AGENT
# # =========================================================

# FLIGHT_AGENT_PROMPT = """
# You are an expert travel flight planner.

# User request:
# {query}

# Airport information from AviationStack:
# {airport_data}

# Airline information from AviationStack:
# {airline_data}

# Generate the following:

# 1. Likely departure airport.
# 2. Likely arrival airport.
# 3. Airlines serving the relevant route, if supported by
#    the supplied information.
# 4. Typical flight duration, only if supported.
# 5. Estimated airfare range, clearly marked as an estimate
#    and only if there is a reliable basis.
# 6. Peak-season pricing warning.
# 7. Practical booking advice.

# Important:
# - Do not invent flight schedules.
# - Do not claim that a flight is currently available.
# - Do not present estimates as live ticket prices.
# - Clearly explain if the supplied MCP data is insufficient.

# Return concise travel guidance.
# """


# async def flight_agent(state: TravelState):

#     print("\nINSIDE FLIGHT AGENT\n")

#     query = state["user_query"]

#     try:

#         # Fetch airport and airline reference data
#         # from AviationStack MCP concurrently.

#         airports, airlines = await asyncio.gather(
#             aviation_mcp_call("list_airports"),
#             aviation_mcp_call("list_airlines"),
#         )

#         prompt = FLIGHT_AGENT_PROMPT.format(
#             query=query,
#             airport_data=str(airports)[:3000],
#             airline_data=str(airlines)[:3000],
#         )

#         response = await llm.ainvoke(
#             [
#                 SystemMessage(content=("You are an expert travel flight planner.")),
#                 HumanMessage(content=prompt),
#             ]
#         )

#         flight_data = response.content

#         llm_calls = state.get("llm_calls", 0) + 1

#     except Exception as exc:

#         flight_data = "Flight information is currently unavailable: " f"{str(exc)}"

#         llm_calls = state.get("llm_calls", 0)

#     return {
#         "flight_results": flight_data,
#         "messages": [AIMessage(content="Flight information processed.")],
#         "llm_calls": llm_calls,
#     }


# # =========================================================
# # HOTEL AGENT
# # =========================================================


# async def hotel_agent(state: TravelState):

#     print("\nINSIDE HOTEL AGENT\n")

#     query = "Recommended hotels and accommodation options for " + state["user_query"]

#     try:

#         hotel_results = await tavily_mcp_search(query)

#         hotel_results = str(hotel_results)

#     except Exception as exc:

#         hotel_results = "Hotel research is currently unavailable: " f"{str(exc)}"

#     return {
#         "hotel_results": hotel_results,
#         "messages": [AIMessage(content="Hotel research completed.")],
#         "llm_calls": state.get("llm_calls", 0),
#     }


# # =========================================================
# # DESTINATION EXTRACTION
# # =========================================================


# async def extract_destination(query: str) -> str:

#     prompt = f"""
# Extract the main destination city or town
# from this travel request.

# Return only the place name.
# Do not add an explanation.

# Travel request:
# {query}
# """

#     response = await llm.ainvoke(prompt)

#     return response.content.strip().strip('"')


# # =========================================================
# # WEATHER AGENT
# # =========================================================


# async def weather_agent(state: TravelState):

#     print("\nINSIDE WEATHER AGENT\n")

#     try:

#         city = await extract_destination(state["user_query"])

#         weather_data = await openmeteo_weather_search(
#             city=city,
#             forecast_days=7,
#         )

#         weather_results = str(weather_data)

#         llm_calls = state.get("llm_calls", 0) + 1

#     except Exception as exc:

#         city = "Unknown destination"

#         weather_results = "Weather information is currently unavailable: " f"{str(exc)}"

#         # Count the extraction call only if it succeeded.
#         llm_calls = state.get("llm_calls", 0)

#     return {
#         "weather_results": weather_results,
#         "messages": [AIMessage(content=f"Weather lookup completed for {city}.")],
#         "llm_calls": llm_calls,
#     }


# # =========================================================
# # ITINERARY AGENT
# # =========================================================


# async def itinerary_agent(state: TravelState):

#     print("\nINSIDE ITINERARY AGENT\n")

#     prompt = f"""
# Create a practical travel itinerary based on
# the information below.

# User request:
# {state['user_query']}

# Flight information:
# {state['flight_results']}

# Hotel research:
# {state['hotel_results']}

# Weather information:
# {state['weather_results']}

# Instructions:

# - Make the itinerary realistic and budget-aware.
# - Organize it day by day.
# - Consider weather conditions.
# - Do not invent live prices or availability.
# - Clearly label estimates and missing information.
# """

#     response = await llm.ainvoke(
#         [
#             SystemMessage(content="You are an experienced travel planner."),
#             HumanMessage(content=prompt),
#         ]
#     )

#     return {
#         "itinerary": response.content,
#         "messages": [response],
#         "llm_calls": (state.get("llm_calls", 0) + 1),
#     }


# # =========================================================
# # FINAL RESPONSE AGENT
# # =========================================================


# async def final_agent(state: TravelState):

#     print("\nINSIDE FINAL RESPONSE AGENT\n")

#     final_prompt = f"""
# Prepare the final travel plan using the supplied research.

# User request:
# {state['user_query']}

# Flight information:
# {state['flight_results']}

# Hotel suggestions:
# {state['hotel_results']}

# Weather information:
# {state['weather_results']}

# Day-by-day itinerary:
# {state['itinerary']}

# Use these sections:

# 1. Trip Summary
# 2. Flight Information
# 3. Hotel Suggestions
# 4. Weather Information
# 5. Day-by-Day Itinerary
# 6. Estimated Budget
# 7. Final Recommendations

# Important:

# - Be clear and practical.
# - Distinguish live data from estimates.
# - Do not invent hotel availability or flight schedules.
# - Mention that AviationStack reference information
#   does not necessarily provide ticket prices.
# - Include weather-based travel advice.
# - Explain when information is unavailable.
# """

#     response = await llm.ainvoke(
#         [
#             SystemMessage(
#                 content=(
#                     "You are a careful and practical " "AI travel planning assistant."
#                 )
#             ),
#             HumanMessage(content=final_prompt),
#         ]
#     )

#     return {
#         "messages": [response],
#         "llm_calls": (state.get("llm_calls", 0) + 1),
#     }


# # =========================================================
# # BUILD LANGGRAPH
# # =========================================================

# graph = StateGraph(TravelState)

# graph.add_node("flight_agent", flight_agent)
# graph.add_node("hotel_agent", hotel_agent)
# graph.add_node("weather_agent", weather_agent)
# graph.add_node("itinerary_agent", itinerary_agent)
# graph.add_node("final_agent", final_agent)

# # Sequential workflow

# graph.add_edge(START, "flight_agent")
# graph.add_edge("flight_agent", "hotel_agent")
# graph.add_edge("hotel_agent", "weather_agent")
# graph.add_edge("weather_agent", "itinerary_agent")
# graph.add_edge("itinerary_agent", "final_agent")
# graph.add_edge("final_agent", END)


# # =========================================================
# # ASYNC POSTGRESQL CHECKPOINTER
# # =========================================================

# _conn = None
# checkpointer = None
# travel_graph = None


# async def initialize_backend():

#     global _conn
#     global checkpointer
#     global travel_graph

#     if travel_graph is not None:
#         return

#     # Create an asynchronous PostgreSQL connection.
#     _conn = await psycopg.AsyncConnection.connect(
#         get_database_url(),
#         autocommit=True,
#         row_factory=dict_row,
#     )

#     # Create the asynchronous checkpointer.
#     checkpointer = AsyncPostgresSaver(_conn)

#     # Create or migrate checkpoint tables.
#     await checkpointer.setup()

#     # Compile the graph with the async checkpointer.
#     travel_graph = graph.compile(checkpointer=checkpointer)

#     print("LangGraph backend initialized successfully.")


# async def close_backend():

#     global _conn
#     global checkpointer
#     global travel_graph

#     travel_graph = None
#     checkpointer = None

#     if _conn is not None:
#         await _conn.close()
#         _conn = None

#     print("LangGraph backend connection closed.")


# async def run_travel_agent(
#     user_input: str,
#     thread_id: str | None = None,
# ):

#     if travel_graph is None:
#         raise RuntimeError(
#             "Backend is not initialized. " "Initialize it during FastAPI startup."
#         )

#     if not thread_id:
#         thread_id = f"user_{uuid.uuid4().hex}"

#     config = {"configurable": {"thread_id": thread_id}}

#     result = await travel_graph.ainvoke(
#         {
#             "messages": [HumanMessage(content=user_input)],
#             "user_query": user_input,
#             "flight_results": "",
#             "hotel_results": "",
#             "weather_results": "",
#             "itinerary": "",
#             "llm_calls": 0,
#         },
#         config=config,
#     )

#     return {
#         "thread_id": thread_id,
#         "answer": result["messages"][-1].content,
#         "flight_results": result.get("flight_results", ""),
#         "hotel_results": result.get("hotel_results", ""),
#         "weather_results": result.get("weather_results", ""),
#         "itinerary": result.get("itinerary", ""),
#         "llm_calls": result.get("llm_calls", 0),
#     }



import os
import uuid
import asyncio
import operator
from typing import TypedDict, Annotated

import certifi
import psycopg
from dotenv import load_dotenv
from psycopg.rows import dict_row
from pydantic import BaseModel

from langchain_groq import ChatGroq
from langchain_core.messages import (
    AnyMessage,
    HumanMessage,
    AIMessage,
    SystemMessage,
)

from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver

from mcp_client import (
    init_mcp,
    close_mcp,
    tavily_mcp_search,
    aviation_mcp_call,
    openmeteo_weather_search,
    match_records,
    compact_weather,
)

# =========================================================
# ENVIRONMENT
# =========================================================

load_dotenv()

os.environ.setdefault("SSL_CERT_FILE", certifi.where())
os.environ.setdefault("REQUESTS_CA_BUNDLE", certifi.where())

TOOL_TIMEOUT = float(os.getenv("TOOL_TIMEOUT", "20"))


def get_database_url():
    database_url = os.getenv("DATABASE_URL")
    if not database_url:
        raise ValueError("DATABASE_URL is missing. Add it to .env.")
    if "sslmode=" not in database_url:
        sep = "&" if "?" in database_url else "?"
        database_url = f"{database_url}{sep}sslmode=require"
    return database_url


GROQ_API_KEY = os.getenv("GROQ_API_KEY")
if not GROQ_API_KEY:
    raise ValueError("GROQ_API_KEY is missing from .env.")

# =========================================================
# LLMs
# =========================================================

MAIN_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-20b")
FAST_MODEL = os.getenv("GROQ_FAST_MODEL", "llama-3.1-8b-instant")

# Reasoning models spend many hidden tokens "thinking". Low effort = faster.
_main_kwargs = {"reasoning_effort": "low"} if "gpt-oss" in MAIN_MODEL else {}

llm = ChatGroq(
    model=MAIN_MODEL,
    api_key=GROQ_API_KEY,
    temperature=0.4,
    max_tokens=int(os.getenv("GROQ_MAX_TOKENS", "1800")),
    **_main_kwargs,
)

# Tiny, fast model just for pulling destination/origin/days out of the query.
fast_llm = ChatGroq(
    model=FAST_MODEL,
    api_key=GROQ_API_KEY,
    temperature=0,
    max_tokens=120,
)


class TripInfo(BaseModel):
    destination: str
    origin: str | None = None
    days: int | None = None


extractor = fast_llm.with_structured_output(TripInfo)

# =========================================================
# STATE
# =========================================================


class TravelState(TypedDict):
    messages: Annotated[list[AnyMessage], operator.add]
    user_query: str
    trip: dict
    flight_results: str
    hotel_results: str
    weather_results: str
    itinerary: str
    llm_calls: int


async def _safe(coro, label: str) -> str:
    """Run a tool coroutine with a timeout; never raise."""
    try:
        return await asyncio.wait_for(coro, TOOL_TIMEOUT)
    except asyncio.TimeoutError:
        return f"{label} unavailable (timed out)."
    except Exception as exc:
        return f"{label} unavailable: {exc}"


# =========================================================
# 1. EXTRACT (one small LLM call replaces the old weather
#    extraction and gives every agent the same facts)
# =========================================================

EXTRACT_PROMPT = (
    "Extract trip details from the request. "
    "destination = main city/town only. origin = departure city if stated. "
    "days = trip length in days if stated.\n\nRequest: {query}"
)


async def extract_node(state: TravelState):
    print("\nEXTRACT\n")

    trip = {"destination": "", "origin": "", "days": 5}

    try:
        info = await asyncio.wait_for(
            extractor.ainvoke(EXTRACT_PROMPT.format(query=state["user_query"])),
            15,
        )
        trip["destination"] = (info.destination or "").strip()
        trip["origin"] = (info.origin or "").strip()
        if info.days:
            trip["days"] = max(1, min(int(info.days), 14))
    except Exception as exc:
        print("Extraction failed:", exc)

    return {"trip": trip, "llm_calls": state.get("llm_calls", 0) + 1}


# =========================================================
# 2. PARALLEL DATA NODES (no LLM calls, each writes only
#    its own key so LangGraph can merge them safely)
# =========================================================


async def flight_node(state: TravelState):
    print("\nFLIGHT\n")
    trip = state["trip"]
    terms = [t for t in (trip["origin"], trip["destination"]) if t]

    async def work() -> str:
        if not terms:
            return "No origin/destination detected; no airport lookup done."
        airports = await aviation_mcp_call("list_airports")  # cached 24h
        matches = match_records(airports, terms)
        lines = []
        for term, hits in matches.items():
            if hits:
                lines.append(f"{term}: {str(hits)[:400]}")
            else:
                lines.append(f"{term}: no airport match in reference data")
        return "\n".join(lines)

    return {"flight_results": await _safe(work(), "Airport lookup")}


async def hotel_node(state: TravelState):
    print("\nHOTEL\n")
    dest = state["trip"]["destination"] or state["user_query"]

    async def work() -> str:
        result = await tavily_mcp_search(
            f"best hotels in {dest} budget mid-range luxury price per night",
            max_results=5,
        )
        return str(result)[:2500]

    return {"hotel_results": await _safe(work(), "Hotel search")}


async def weather_node(state: TravelState):
    print("\nWEATHER\n")
    trip = state["trip"]

    async def work() -> str:
        if not trip["destination"]:
            return "Destination not detected; no weather lookup done."
        data = await openmeteo_weather_search(
            trip["destination"], forecast_days=min(trip["days"], 7)
        )
        return compact_weather(data)

    return {"weather_results": await _safe(work(), "Weather lookup")}


# =========================================================
# 3. FINAL (single generation: replaces itinerary + final)
# =========================================================

SYSTEM_PROMPT = (
    "You are a concise, practical travel planner. "
    "Never invent live prices, availability or flight schedules; "
    "label any estimate with 'est.'. "
    "If data is missing, say so in one short line."
)

FINAL_PROMPT = """Request: {query}
Trip: destination={dest}; origin={origin}; days={days}

FLIGHT DATA (airport reference only, no live fares):
{flight}

HOTEL SEARCH RESULTS:
{hotel}

WEATHER:
{weather}

Write the plan in Markdown with exactly these sections, in this order:
## Trip Summary
2 lines.
## Flights
Likely airports, est. duration, est. fare range (mark "est."), one booking tip.
## Hotels
3 options (budget / mid / premium) with area and est. price per night. Base them on the search results only.
## Weather
2 lines plus what to pack.
## Itinerary
One bullet per day: morning / afternoon / evening, max 25 words per day. Adapt to the weather.
## Budget
Small table of est. totals: flights, stay, food, transport, activities.
## Tips
3 bullets.

Rules: about 500 words max. No preamble or closing remarks. \
Use the currency the user mentions, otherwise the origin country's currency."""


async def final_node(state: TravelState):
    print("\nFINAL\n")
    trip = state["trip"]

    prompt = FINAL_PROMPT.format(
        query=state["user_query"],
        dest=trip["destination"] or "unknown",
        origin=trip["origin"] or "not given",
        days=trip["days"],
        flight=state["flight_results"],
        hotel=state["hotel_results"],
        weather=state["weather_results"],
    )

    response = await llm.ainvoke(
        [SystemMessage(content=SYSTEM_PROMPT), HumanMessage(content=prompt)]
    )

    return {
        "itinerary": response.content,  # kept so app.py's response shape is unchanged
        "messages": [response],
        "llm_calls": state.get("llm_calls", 0) + 1,
    }


# =========================================================
# GRAPH
# =========================================================

graph = StateGraph(TravelState)

graph.add_node("extract", extract_node)
graph.add_node("flight_agent", flight_node)
graph.add_node("hotel_agent", hotel_node)
graph.add_node("weather_agent", weather_node)
graph.add_node("final_agent", final_node)

graph.add_edge(START, "extract")

# Fan-out: these three run in the same step, in parallel.
graph.add_edge("extract", "flight_agent")
graph.add_edge("extract", "hotel_agent")
graph.add_edge("extract", "weather_agent")

# Fan-in: final waits until all three are finished.
graph.add_edge(["flight_agent", "hotel_agent", "weather_agent"], "final_agent")

graph.add_edge("final_agent", END)

# =========================================================
# LIFECYCLE
# =========================================================

_conn = None
checkpointer = None
travel_graph = None


async def _prewarm():
    """Fill the airport cache in the background so the first request is fast."""
    try:
        await aviation_mcp_call("list_airports")
    except Exception as exc:
        print("Prewarm skipped:", exc)


async def initialize_backend():
    global _conn, checkpointer, travel_graph

    if travel_graph is not None:
        return

    await init_mcp()  # open MCP sessions once

    _conn = await psycopg.AsyncConnection.connect(
        get_database_url(),
        autocommit=True,
        row_factory=dict_row,
    )

    checkpointer = AsyncPostgresSaver(_conn)
    await checkpointer.setup()

    travel_graph = graph.compile(checkpointer=checkpointer)

    asyncio.create_task(_prewarm())

    print("LangGraph backend initialized successfully.")


async def close_backend():
    global _conn, checkpointer, travel_graph

    travel_graph = None
    checkpointer = None

    if _conn is not None:
        await _conn.close()
        _conn = None

    await close_mcp()

    print("LangGraph backend connection closed.")


async def run_travel_agent(user_input: str, thread_id: str | None = None):
    if travel_graph is None:
        raise RuntimeError("Backend is not initialized.")

    if not thread_id:
        thread_id = f"user_{uuid.uuid4().hex}"

    config = {"configurable": {"thread_id": thread_id}}

    result = await travel_graph.ainvoke(
        {
            "messages": [HumanMessage(content=user_input)],
            "user_query": user_input,
            "trip": {},
            "flight_results": "",
            "hotel_results": "",
            "weather_results": "",
            "itinerary": "",
            "llm_calls": 0,
        },
        config=config,
    )

    return {
        "thread_id": thread_id,
        "answer": result["messages"][-1].content,
        "flight_results": result.get("flight_results", ""),
        "hotel_results": result.get("hotel_results", ""),
        "weather_results": result.get("weather_results", ""),
        "itinerary": result.get("itinerary", ""),
        "llm_calls": result.get("llm_calls", 0),
    }