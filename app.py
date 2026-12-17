
import traceback
from contextlib import asynccontextmanager

import uvicorn

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from backend import (
    run_travel_agent,
    initialize_backend,
    close_backend,
)


# =========================================================
# APPLICATION LIFECYCLE
# =========================================================

@asynccontextmanager
async def lifespan(app: FastAPI):

    # Runs when FastAPI starts.
    await initialize_backend()

    yield

    # Runs when FastAPI shuts down.
    await close_backend()


# =========================================================
# FASTAPI APPLICATION
# =========================================================

app = FastAPI(
    title="TripMate AI",
    description="LangGraph Multi-Agent AI Travel Planner API",
    version="2.1.0",
    lifespan=lifespan,
)

# Allow the local frontend dev server to call the API from the browser.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type", "Accept"],
)


# =========================================================
# REQUEST MODEL
# =========================================================

class TravelRequest(BaseModel):
    message: str
    thread_id: str | None = None


# =========================================================
# ROOT
# =========================================================

@app.get("/")
async def home():

    return {
        "success": True,
        "message": "Welcome to TripMate AI API",
        "docs": "/docs",
        "health": "/health",
    }


# =========================================================
# TRAVEL PLANNER
# =========================================================

@app.post("/api/travel")
async def travel_planner(
    request_data: TravelRequest,
):

    try:

        user_message = request_data.message.strip()

        if not user_message:

            return JSONResponse(
                status_code=400,
                content={
                    "success": False,
                    "error": "Message cannot be empty.",
                },
            )

        result = await run_travel_agent(
            user_input=user_message,
            thread_id=request_data.thread_id,
        )

        return {
            "success": True,
            "thread_id": result["thread_id"],
            "answer": result["answer"],
            "flight_results": result["flight_results"],
            "hotel_results": result["hotel_results"],
            "weather_results": result["weather_results"],
            "itinerary": result["itinerary"],
            "llm_calls": result["llm_calls"],
        }

    except Exception as exc:

        print("TRAVEL PLANNER ERROR:", exc)
        traceback.print_exc()

        return JSONResponse(
            status_code=500,
            content={
                "success": False,
                "error": (
                    "An error occurred while "
                    "generating your travel plan."
                ),
            },
        )


# =========================================================
# HEALTH CHECK
# =========================================================

@app.get("/health")
async def health_check():

    return {
        "status": "ok",
        "message": "TripMate AI API is running",
    }


# =========================================================
# RUN
# =========================================================

if __name__ == "__main__":

    uvicorn.run(
        "app:app",
        host="127.0.0.1",
        port=8000,
        reload=True,
    )
